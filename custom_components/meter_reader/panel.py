"""Serve the bundled editor and authorize commands in Home Assistant."""

from dataclasses import dataclass
from pathlib import Path

import probatio as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback
from homeassistant.data_entry_flow import UnknownFlow
from homeassistant.helpers.event import async_call_later

from .calibration import DRAFTS, Refused
from .const import DOMAIN, TTL

ACTIVE = f"{DOMAIN}_active_editors"
PATH = "meter-reader"
DEVICES = "meter_reader_devices"

URL = "/meter_reader_static/wizard.js"


async def register(hass):
    websocket_api.async_register_command(hass, command)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                URL, str(Path(__file__).with_name("wizard.js")), cache_headers=False
            )
        ]
    )


@dataclass
class Editor:
    """One bounded lease per meter. A stale browser must not control a new flow."""

    hass: object
    entry_id: str
    flow_id: str
    cancel: object = None
    source: dict | None = None

    @property
    def key(self):
        return (
            self.entry_id
            if self.entry_id.startswith("setup_")
            else "edit_" + self.flow_id
        )

    @callback
    def touch(self):
        if self.cancel:
            self.cancel()
        self.cancel = async_call_later(self.hass, TTL, self.expire)

    @callback
    def expire(self, now=None):
        if self.hass.data.get(ACTIVE, {}).get(self.entry_id) is not self:
            return
        manager = (
            self.hass.config_entries.flow
            if self.entry_id.startswith("setup_")
            else self.hass.config_entries.options
        )
        try:
            manager.async_abort(self.flow_id)
        except UnknownFlow:
            close_editor(self.hass, self.entry_id)
            if draft := self.hass.data.get(DRAFTS, {}).pop(self.entry_id, None):
                draft.runtime_data.close()


async def attach(hass, entry):
    if not frontend.async_panel_exists(hass, PATH):
        await _register_editor(hass)
    elif not hass.data.get(DEVICES) and not hass.data.get(ACTIVE):
        return False
    hass.data.setdefault(DEVICES, set()).add(entry.entry_id)

    @callback
    def detach():
        hass.data[DEVICES].discard(entry.entry_id)
        if not hass.data[DEVICES] and not hass.data.get(ACTIVE):
            frontend.async_remove_panel(hass, PATH)

    entry.async_on_unload(detach)
    return True


async def open_editor(hass, entry_id, flow_id):
    active = hass.data.get(ACTIVE)
    if active and entry_id in active:
        return active[entry_id].flow_id == flow_id
    if not active and not hass.data.get(DEVICES):
        if frontend.async_panel_exists(hass, PATH):
            return False
        await _register_editor(hass)
    active = hass.data.setdefault(ACTIVE, {})
    editor = active[entry_id] = Editor(hass, entry_id, flow_id)
    editor.touch()
    return True


def close_editor(hass, entry_id):
    active = hass.data.get(ACTIVE)
    if active and (editor := active.pop(entry_id, None)):
        editor.cancel()
        if not active:
            if not hass.data.get(DEVICES):
                frontend.async_remove_panel(hass, PATH)
            hass.data.pop(ACTIVE)


async def _register_editor(hass):
    await panel_custom.async_register_panel(
        hass=hass,
        frontend_url_path=PATH,
        webcomponent_name="meter-reader-wizard",
        module_url=URL,
        embed_iframe=False,
        require_admin=True,
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "meter_reader/calibration",
        vol.Required("action"): vol.In(
            ["list", "reference", "preview", "verify", "save", "cancel"]
        ),
        vol.Optional("entry_id"): str,
        vol.Optional("session"): str,
        vol.Optional("revision"): str,
        vol.Optional("proof"): str,
        vol.Optional("confirmed"): bool,
        vol.Optional("points"): vol.All(
            vol.Length(min=9, max=9), [vol.All(vol.Length(min=2, max=2), [int])]
        ),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def command(hass, connection, msg):
    requested = msg.get("entry_id", "")
    entry = None
    editor = next(
        (e for e in hass.data.get(ACTIVE, {}).values() if e.key == requested), None
    )
    direct = requested.removeprefix("direct_")
    if requested.startswith("direct_") and direct in hass.data.get(DEVICES, set()):
        if direct in hass.data.get(ACTIVE, {}):
            connection.send_error(msg["id"], "editor_active", "Editor active")
            return
        entry = hass.config_entries.async_get_entry(direct)
        if not hasattr(entry, "runtime_data") or entry.runtime_data.closed:
            entry = None
    if editor:
        if requested.startswith("setup_"):
            entry = hass.data.get(DRAFTS, {}).get(requested)
        else:
            entry = hass.config_entries.async_get_entry(editor.entry_id)
        if not hasattr(entry, "runtime_data") or entry.runtime_data.closed:
            entry = None
    if msg["action"] == "list":
        connection.send_result(
            msg["id"],
            [
                dict(
                    id=requested,
                    title=entry.title,
                    calibrated="calibration" in entry.data,
                )
            ]
            if entry
            else [],
        )
        return
    if entry is None:
        connection.send_error(msg["id"], "entry", "Meter unavailable")
        return
    try:
        if requested.startswith("setup_") and "calibration" in entry.data:
            raise Refused("expired")
        result = await entry.runtime_data.wizard.run(
            connection.user.id, msg, connection, editor.source if editor else None
        )
        if editor and hass.data.get(ACTIVE, {}).get(editor.entry_id) is not editor:
            raise Refused("expired")
        if editor:
            editor.touch()
        if msg["action"] == "save" and requested.startswith("setup_"):
            # Only a verified server-side save may advance the waiting HA dialog.
            await hass.config_entries.flow.async_configure(
                requested.removeprefix("setup_")
            )
    except UnknownFlow:
        connection.send_error(msg["id"], "expired", "Setup closed")
    except Refused as exc:
        connection.send_error(msg["id"], str(exc), "Calibration could not proceed")
    else:
        connection.send_result(msg["id"], result)
