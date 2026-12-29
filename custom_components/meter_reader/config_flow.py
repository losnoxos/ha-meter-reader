"""Set up a meter by selecting an existing registered camera."""

import probatio as vol
from homeassistant import config_entries
from homeassistant.components.http import current_request
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector as sel
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from .calibration import DRAFTS, Draft
from .const import AUTO, CAMERA, DOMAIN, MINUTES, PROFILE
from .panel import ACTIVE, close_editor, open_editor
from .periods import apply_periods, selected
from .profiles import PROFILES
from .runtime import Meter
from .water import SELECTABLE, parse_total


def reserved(hass, camera_id):
    return any(
        d.data[CAMERA] == camera_id for d in hass.data.get(DRAFTS, {}).values()
    ) or any(
        editor.source and editor.source[CAMERA] == camera_id
        for editor in hass.data.get(ACTIVE, {}).values()
    )


def selection(default):
    return {
        vol.Optional("periods", default=list(default)): sel.SelectSelector(
            sel.SelectSelectorConfig(
                options=list(SELECTABLE),
                multiple=True,
                translation_key="periods",
                mode=sel.SelectSelectorMode.LIST,
            )
        )
    }


def schedule_schema(values, setup=False):
    return vol.Schema(
        {
            **(selection(values.get("periods", SELECTABLE)) if setup else {}),
            vol.Required(AUTO, default=values.get(AUTO, False)): sel.BooleanSelector(),
            vol.Required(MINUTES, default=values.get(MINUTES, 5)): sel.NumberSelector(
                sel.NumberSelectorConfig(
                    min=1,
                    max=1440,
                    step=1,
                    mode=sel.NumberSelectorMode.BOX,
                    unit_of_measurement="min",
                )
            ),
        }
    )


def schedule_errors(values):
    if values is not None:
        minutes = values[MINUTES]
        if not (1 <= minutes <= 1440 and float(minutes).is_integer()):
            return {MINUTES: "whole_minutes"}
    return {}


def setup_origin(hass):
    """Keep the editor on the same HA instance, including its nonstandard port."""
    request = current_request.get()
    if request is not None:
        origin = str(request.url.origin())
        if request.headers.get("Origin") == origin and request.scheme in (
            "http",
            "https",
        ):
            return origin
    try:
        return get_url(hass, require_current_request=True, allow_cloud=False)
    except NoURLAvailableError:
        return get_url(hass, allow_external=False, allow_cloud=False)


def editor_link(entry_id):
    """Build the internal link from a server-generated flow or entry ID."""
    return {
        "link_start": f'<a href="/meter-reader?entry={entry_id}" target="_blank" rel="noopener">',
        "link_end": "</a>",
    }


class MeterFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            entity_id = user_input[CAMERA]
            camera = er.async_get(self.hass).async_get(entity_id)
            title = user_input["name"].strip()
            if not camera or camera.disabled or camera.domain != "camera":
                errors[CAMERA] = "missing_camera"
            elif not title:
                errors["name"] = "empty_name"
            else:
                await self.async_set_unique_id(camera.id)
                self._abort_if_unique_id_configured()
                if not await async_setup_component(self.hass, DOMAIN, {}):
                    return self.async_abort(reason="setup_failed")
                if self.removed:
                    return self.async_abort(reason="setup_failed")
                try:
                    self.origin = setup_origin(self.hass)
                except NoURLAvailableError:
                    return self.async_abort(reason="missing_url")
                if reserved(self.hass, camera.id):
                    return self.async_abort(reason="camera_busy")
                draft = Draft(
                    "setup_" + self.flow_id,
                    title,
                    {CAMERA: camera.id, PROFILE: user_input[PROFILE]},
                )
                if not await open_editor(self.hass, draft.entry_id, self.flow_id):
                    return self.async_abort(reason="editor_conflict")
                if self.removed:
                    close_editor(self.hass, draft.entry_id)
                    return self.async_abort(reason="setup_failed")
                self.draft = draft
                draft.runtime_data = Meter(self.hass, draft)
                self.hass.data.setdefault(DRAFTS, {})[draft.entry_id] = draft
                return await self.async_step_calibration()
        schema = vol.Schema(
            {
                vol.Required("name", default="Heitland M100"): sel.TextSelector(),
                vol.Required(CAMERA): sel.EntitySelector(
                    sel.EntitySelectorConfig(filter={"domain": "camera"})
                ),
                vol.Required(PROFILE, default="heitland_m100"): sel.SelectSelector(
                    sel.SelectSelectorConfig(
                        options=list(PROFILES),
                        translation_key="profile",
                        mode=sel.SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    removed = False
    draft: Draft | None = None

    @callback
    def async_remove(self):
        self.removed = True
        if self.draft:
            close_editor(self.hass, self.draft.entry_id)
            self.hass.data[DRAFTS].pop(self.draft.entry_id, None)
            self.draft.runtime_data.close()
        super().async_remove()

    async def async_step_calibration(self, user_input=None):
        draft = self.draft
        if "calibration" in draft.data:
            return self.async_external_step_done(next_step_id="finish")
        return self.async_external_step(
            step_id="calibration",
            url=f"{self.origin}/meter-reader?entry={draft.entry_id}",
        )

    async def async_step_finish(self, user_input=None):
        draft = self.draft
        if (
            not draft
            or "calibration" not in draft.data
            or not draft.data.get("initial_reading")
        ):
            return self.async_abort(reason="setup_failed")
        errors = schedule_errors(user_input)
        if user_input is not None and not errors:
            self.settings = {
                AUTO: user_input[AUTO],
                MINUTES: int(user_input[MINUTES]),
                "periods": user_input.get("periods", []),
            }
            return await self.async_step_summary()
        litres = draft.data["initial_reading"]["litres"]
        return self.async_show_form(
            step_id="finish",
            data_schema=schedule_schema(user_input or {AUTO: True}, True),
            errors=errors,
            description_placeholders={
                "whole": str(litres // 1000),
                "fraction": f"{litres % 1000:03d}",
            },
        )

    async def async_step_summary(self, user_input=None):
        draft = self.draft
        self._abort_if_unique_id_configured()
        camera = er.async_get(self.hass).async_get(draft.data[CAMERA])
        if not camera or camera.disabled:
            return self.async_abort(reason="missing_camera")
        if user_input is not None:
            close_editor(self.hass, draft.entry_id)
            return self.async_create_entry(
                title=draft.title, data=draft.data, options=self.settings
            )
        litres = draft.data["initial_reading"]["litres"]
        return self.async_show_form(
            step_id="summary",
            data_schema=vol.Schema({}),
            last_step=True,
            description_placeholders={
                "name": draft.title,
                "camera": camera.entity_id,
                "whole": str(litres // 1000),
                "fraction": f"{litres % 1000:03d}",
                "minutes": str(self.settings[MINUTES]) if self.settings[AUTO] else "—",
                "count": str(len(self.settings["periods"])),
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MeterOptions()


class MeterOptions(config_entries.OptionsFlow):
    def _active_meter(self):
        entry = self.hass.config_entries.async_get_entry(self.handler)
        meter = getattr(entry, "runtime_data", None)
        return meter if meter and not meter.closed else None

    async def async_step_init(self, user_input=None):
        if not self._active_meter():
            return self.async_abort(reason="closed")
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "calibrate",
                "source",
                "schedule",
                "periods",
                "correct",
                "retention",
                "test",
            ],
        )

    editing: str | None = None

    @callback
    def async_remove(self):
        if self.editing:
            close_editor(self.hass, self.editing)
            entry = self.hass.config_entries.async_get_entry(self.editing)
            if entry and hasattr(entry, "runtime_data"):
                meter = entry.runtime_data
                meter.wizard.clear()
                meter.notify()
        super().async_remove()

    async def async_step_calibrate(self, user_input=None):
        if not self._active_meter():
            return self.async_abort(reason="closed")
        if user_input is not None:
            return self.async_create_entry(data=dict(self.config_entry.options))
        if self._active_meter().wizard.active:
            return self.async_abort(reason="editor_busy")
        if not await open_editor(self.hass, self.config_entry.entry_id, self.flow_id):
            reason = (
                "editor_busy"
                if self.config_entry.entry_id in self.hass.data.get(ACTIVE, {})
                else "editor_conflict"
            )
            return self.async_abort(reason=reason)
        self.editing = self.config_entry.entry_id
        self.hass.data[ACTIVE][self.editing].source = getattr(
            self, "pending_source", None
        )
        return self.async_show_form(
            step_id="calibrate",
            data_schema=vol.Schema({}),
            description_placeholders=editor_link("edit_" + self.flow_id),
        )

    async def async_step_correct(self, user_input=None):
        meter = self._active_meter()
        if not meter:
            return self.async_abort(reason="closed")
        water = meter.water
        if not water.current:
            return self.async_abort(
                reason="needs_calibration"
                if not meter.entry.data.get("calibration")
                else "no_reading"
            )
        errors = {}
        if user_input is None:
            self.snapshot = water.current
        elif (
            meter.task
            or meter.wizard.active
            or water.busy
            or meter.closed
            or water.current is not self.snapshot
        ):
            errors["base"] = "changed"
            self.snapshot = water.current
        elif not user_input["confirm"]:
            errors["confirm"] = "confirm"
        else:
            try:
                litres = parse_total(user_input["reading"])
            except ValueError:
                errors["reading"] = "invalid"
            else:
                previous = water.data.get("previous")
                if previous and litres < previous["litres"]:
                    errors["reading"] = "too_low"
                else:
                    try:
                        await water.update(litres, dt_util.utcnow(), correct=True)
                    except OSError:
                        return self.async_abort(reason="storage_error")
                    except RuntimeError:
                        return self.async_abort(reason="closed")
                    if (
                        meter.closed
                        or self.hass.config_entries.async_get_entry(
                            meter.entry.entry_id
                        )
                        is not meter.entry
                    ):
                        return self.async_abort(reason="closed")
                    meter.notify()
                    return self.async_create_entry(data=dict(self.config_entry.options))
        total = water.value("total")
        previous = water.data.get("previous")
        return self.async_show_form(
            step_id="correct",
            errors=errors,
            description_placeholders={
                "stamp": dt_util.as_local(water.stamp).strftime("%Y-%m-%d %H:%M:%S %Z"),
                "current": f"{total:.3f}" if total is not None else "—",
                "previous": f"{previous['litres'] / 1000:.3f}" if previous else "—",
            },
            data_schema=vol.Schema(
                {
                    vol.Required("reading"): sel.TextSelector(),
                    vol.Required("confirm", default=False): sel.BooleanSelector(),
                }
            ),
        )

    async def async_step_schedule(self, user_input=None):
        if not self._active_meter():
            return self.async_abort(reason="closed")
        errors = schedule_errors(user_input)
        if user_input is not None and not errors:
            if self.plan != self._plan():
                self.plan = self._plan()
                return self.async_show_form(
                    step_id="schedule",
                    errors={"base": "changed"},
                    data_schema=schedule_schema(self.config_entry.options),
                )
            self._active_meter().configure(
                automatic=user_input[AUTO], minutes=int(user_input[MINUTES])
            )
            return self.async_create_entry(data=dict(self.config_entry.options))
        if user_input is None:
            self.plan = self._plan()
        return self.async_show_form(
            step_id="schedule",
            errors=errors,
            data_schema=schedule_schema(
                {
                    **self.config_entry.options,
                    **({AUTO: user_input[AUTO]} if user_input else {}),
                }
            ),
        )

    def _plan(self):
        opts = self.config_entry.options
        return opts.get(AUTO, False), opts.get(MINUTES, 5)

    async def async_step_source(self, user_input=None):
        meter = self._active_meter()
        if not meter:
            return self.async_abort(reason="closed")
        registry = er.async_get(self.hass)
        old = registry.async_get(meter.entry.data[CAMERA])
        errors = {}
        if user_input is not None:
            cam = registry.async_get(user_input[CAMERA])
            if not cam or cam.disabled or cam.domain != "camera":
                errors[CAMERA] = "missing_camera"
            elif reserved(self.hass, cam.id):
                errors[CAMERA] = "camera_busy"
            elif any(
                e is not meter.entry and e.data.get(CAMERA) == cam.id
                for e in self.hass.config_entries.async_entries(DOMAIN)
            ):
                errors[CAMERA] = "in_use"
            else:
                self.pending_source = {CAMERA: cam.id, PROFILE: user_input[PROFILE]}
                return await self.async_step_calibrate()
        return self.async_show_form(
            step_id="source",
            errors=errors,
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CAMERA, default=old.entity_id if old else vol.UNDEFINED
                    ): sel.EntitySelector(
                        sel.EntitySelectorConfig(filter={"domain": "camera"})
                    ),
                    vol.Required(
                        PROFILE, default=meter.entry.data[PROFILE]
                    ): sel.SelectSelector(
                        sel.SelectSelectorConfig(
                            options=list(PROFILES), translation_key="profile"
                        )
                    ),
                }
            ),
        )

    async def async_step_periods(self, user_input=None):
        meter = self._active_meter()
        if not meter:
            return self.async_abort(reason="closed")
        choices = selected(self.hass, meter.entry)
        if user_input is not None and choices == self.shown:
            requested = user_input.get("periods", [])
            apply_periods(self.hass, meter.entry, requested)
            return self.async_create_entry(
                data={**meter.entry.options, "periods": requested}
            )
        self.shown = choices
        return self.async_show_form(
            step_id="periods",
            data_schema=vol.Schema(selection(choices)),
            errors={"base": "changed"} if user_input is not None else {},
        )

    async def async_step_retention(self, user_input=None):
        meter = self._active_meter()
        if not meter:
            return self.async_abort(reason="closed")
        errors = {}
        if user_input is not None:
            minutes = user_input["retention"]
            if meter.wizard.active or meter.retention != self.shown_retention:
                errors["base"] = "changed"
            elif not 1 <= minutes <= 15 or not float(minutes).is_integer():
                errors["retention"] = "retention"
            else:
                meter.configure(retention=int(minutes))
                return self.async_create_entry(data=dict(meter.entry.options))
        self.shown_retention = meter.retention
        return self.async_show_form(
            step_id="retention",
            errors=errors,
            data_schema=vol.Schema(
                {
                    vol.Required(
                        "retention", default=meter.entry.options.get("retention", 15)
                    ): sel.NumberSelector(
                        sel.NumberSelectorConfig(
                            min=1,
                            max=15,
                            step=1,
                            mode=sel.NumberSelectorMode.BOX,
                            unit_of_measurement="min",
                        )
                    )
                }
            ),
        )

    async def async_step_test(self, user_input=None):
        meter = self._active_meter()
        if not meter:
            return self.async_abort(reason="closed")
        if user_input is not None:
            if meter.wizard.active or meter.task or meter.water.busy:
                return self.async_abort(reason="meter_busy")
            if not meter.entry.data.get("calibration"):
                return self.async_abort(reason="needs_calibration")
            result = await meter.test_camera()
            return self.async_abort(reason=result)
        return self.async_show_form(
            step_id="test",
            data_schema=vol.Schema({}),
            description_placeholders={
                "attempts": str(meter.water.diagnostic("attempts") or 0),
                "size": str(round(meter.size / 1024, 1)),
            },
        )
