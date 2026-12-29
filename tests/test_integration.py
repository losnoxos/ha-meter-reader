import asyncio
import pathlib
import shutil
import tempfile
import unittest
from io import BytesIO
from math import cos, pi, sin
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant import bootstrap, config_entries, core, loader
from homeassistant.components import camera
from homeassistant.helpers import entity_registry as er
from PIL import Image, ImageDraw, ImageFont


def example(litre=2.48, *, tenth=5.21, quality=95, digits="00333"):
    """Synthetic M100-style fixture. No photographs are needed in the public repo."""
    im = Image.new("RGB", (920, 1080), "white")
    pen = ImageDraw.Draw(im)
    for x, y, a in (
        (710, 718, 3.54),
        (642, 879, 6.23),
        (475, 941, litre),
        (300, 862, tenth),
    ):
        pen.ellipse((x - 75, y - 75, x + 75, y + 75), outline="black", width=8)
        pen.ellipse((x - 27, y - 27, x + 27, y + 27), fill="#bc2036")
        pen.line(
            (x, y, x + 60 * sin(a * pi / 5), y - 60 * cos(a * pi / 5)),
            fill="#bc2036",
            width=13,
        )
    for (x, y), d in zip(
        ((304, 552), (363, 556), (421, 560), (479, 564), (537, 568)), digits
    ):
        pen.text(
            (x, y), d, font=ImageFont.load_default(size=54), fill="black", anchor="mm"
        )
    photo = Image.new("RGB", (640, 480), "white")
    photo.paste(im.resize((644, 756)), (-2, -280))
    out = BytesIO()
    photo.save(out, format="JPEG", quality=quality)
    return out.getvalue()


async def remove_during_save(hass, entry):
    import threading

    options = hass.config_entries.options
    meter = entry.runtime_data
    form = await options.async_init(entry.entry_id)
    form = await options.async_configure(form["flow_id"], {"next_step_id": "correct"})
    stale = {}
    for step in ("correct", "schedule", "calibrate"):
        menu = await options.async_init(entry.entry_id)
        stale[step] = menu["flow_id"]
        if step != "calibrate":
            await options.async_configure(menu["flow_id"], {"next_step_id": step})
    store = meter.water.store
    path = pathlib.Path(store.path)
    started, done = threading.Event(), threading.Event()
    orig = store._io._write

    def waiting(*args, **kwargs):
        started.set()
        if not done.wait(timeout=10):
            raise TimeoutError()
        return orig(*args, **kwargs)

    with patch.object(store._io, "_write", waiting):
        task = asyncio.create_task(
            options.async_configure(
                form["flow_id"], {"reading": "333.362", "confirm": True}
            )
        )
        try:
            assert await asyncio.to_thread(started.wait, 4)
            removal = asyncio.create_task(
                hass.config_entries.async_remove(entry.entry_id)
            )
            for _ in range(200):
                if meter.closed:
                    break
                await asyncio.sleep(0.01)
            assert meter.closed and not removal.done()
        finally:
            done.set()
        res = await task
        assert res["reason"] == "closed"
        await removal
        await hass.async_block_till_done()
        assert not path.exists()
        for step, data in (
            ("correct", {"reading": "333.362", "confirm": True}),
            ("schedule", {"automatic": False, "minutes": 10}),
            ("calibrate", {"next_step_id": "calibrate"}),
        ):
            answer = await options.async_configure(stale[step], data)
            assert answer["reason"] == "closed"


def check_sections(hass, entry):
    from homeassistant.const import EntityCategory

    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    main = {
        "total",
        "status",
        "last_success",
        "delta",
        "hour",
        "day",
        "yesterday",
        "week",
        "month",
        "year",
    }
    assert len(entities) == 31
    assert {
        item.unique_id.removeprefix(entry.entry_id + "_")
        for item in entities
        if item.domain == "sensor" and item.entity_category is None
    } == main
    assert all(
        item.entity_category == EntityCategory.DIAGNOSTIC
        for item in entities
        if item.domain == "image" or item.unique_id == f"{entry.entry_id}_cycles"
    )
    assert len({item.device_id for item in entities}) == 1


async def check_lifecycle(hass, first):
    """Upgrade, two independent devices, options and in-flight work."""
    import threading

    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.helpers import device_registry as dr
    from homeassistant.util import dt

    from custom_components.meter_reader.calibration import Refused
    from custom_components.meter_reader.periods import period_entries
    from custom_components.meter_reader.water import PERIODS

    registry = er.async_get(hass)
    manager = hass.config_entries
    opts = manager.options

    async def option(entry, step):
        res = await opts.async_init(entry.entry_id)
        return await opts.async_configure(res["flow_id"], {"next_step_id": step})

    async def create(cam, title):
        entry = config_entries.ConfigEntry(
            data={**first.data, "camera": cam.id},
            domain="meter_reader",
            title=title,
            version=1,
            minor_version=1,
            unique_id=cam.id,
            source="user",
            options={"automatic": False, "minutes": 13},
            discovery_keys={},
            subentries_data=[],
        )
        await manager.async_add(entry)
        await hass.async_block_till_done()
        return entry

    cam = registry.async_get_or_create(
        "camera", "test", "cam2", suggested_object_id="m100second"
    )
    second = await create(cam, "Second")
    ids = {k: item.entity_id for k, item in period_entries(hass, second)}
    await manager.async_unload(second.entry_id)
    # Simulate the 0.2.0 text timestamp with a user-renamed entity ID.
    device_id = registry.async_get(ids["day"]).device_id
    legacy = registry.async_get_or_create(
        "sensor",
        "meter_reader",
        f"{second.entry_id}_success_local",
        config_entry=second,
        device_id=device_id,
        suggested_object_id="my_old_time",
    )
    for k in PERIODS:
        registry.async_update_entity(
            ids[k], disabled_by=er.RegistryEntryDisabler.INTEGRATION
        )
    registry.async_update_entity(
        ids["yesterday"], disabled_by=er.RegistryEntryDisabler.USER
    )
    await manager.async_setup(second.entry_id)
    await hass.async_block_till_done()
    for k, item in period_entries(hass, second):
        assert ids[k] == item.entity_id and item.disabled == (k == "yesterday")
    legacy = registry.async_get(legacy.entity_id)
    assert legacy.device_id is None and hass.states.get(legacy.entity_id) is not None
    m = second.runtime_data
    assert m.next_read is None and m.water.current is None
    own = er.async_entries_for_config_entry(registry, second.entry_id)

    async def service(domain, action, **kw):
        entity_id = next(x.entity_id for x in own if x.domain == domain)
        await hass.services.async_call(
            domain, action, {"entity_id": entity_id, **kw}, blocking=True
        )

    await service("switch", "turn_on")
    old = m.cancel_interval
    await service("number", "set_value", value=1440)
    assert (
        m.cancel_interval is not old
        and m.next_read
        and second.options["minutes"] == 1440
    )
    with unittest.TestCase().assertRaises(ServiceValidationError):
        await service("number", "set_value", value=2.5)
    plan = await option(second, "schedule")
    await service("switch", "turn_off")
    assert m.next_read is None and m.cancel_interval is None
    stale = await opts.async_configure(
        plan["flow_id"], {"automatic": True, "minutes": 1}
    )
    assert stale["errors"] and not second.options["automatic"]
    opts.async_abort(plan["flow_id"])
    source = await option(second, "source")
    fail = await opts.async_configure(
        source["flow_id"],
        {
            "camera": registry.async_get(first.data["camera"]).entity_id,
            "profile": "heitland_m100",
        },
    )
    assert fail["errors"]["camera"] == "in_use"
    opts.async_abort(source["flow_id"])
    spare = registry.async_get_or_create(
        "camera", "test", "cam3", suggested_object_id="m100third"
    )
    a = await option(first, "source")
    b = await option(second, "source")
    request = {"camera": spare.entity_id, "profile": "heitland_m100"}
    assert (await opts.async_configure(a["flow_id"], request))["step_id"] == "calibrate"
    assert (await opts.async_configure(b["flow_id"], request))["errors"][
        "camera"
    ] == "camera_busy"
    setup = await manager.flow.async_init("meter_reader", context={"source": "user"})
    assert (
        await manager.flow.async_configure(
            setup["flow_id"], dict(request, name="Third")
        )
    )["reason"] == "camera_busy"
    opts.async_abort(a["flow_id"])
    assert (await opts.async_configure(b["flow_id"], request))["step_id"] == "calibrate"
    opts.async_abort(b["flow_id"])
    with patch.object(
        camera,
        "async_get_image",
        AsyncMock(return_value=SimpleNamespace(content=example())),
    ):
        test = await option(second, "test")
        assert (await opts.async_configure(test["flow_id"], {}))[
            "reason"
        ] == "candidate"
        assert not m.water.data
        ref = await m.wizard.run("a", {"action": "reference"})
        with unittest.TestCase().assertRaises(Refused):
            await m.wizard.run("b", {"action": "reference"})
        await m.wizard.run("a", {"action": "cancel", "session": ref["session"]})
        assert not m.water.data
    m.raw = b"image"
    from datetime import timedelta

    m.image_time = dt.utcnow() - timedelta(seconds=61)
    stale_retention = await option(second, "retention")
    retain = await option(second, "retention")
    await opts.async_configure(retain["flow_id"], {"retention": 1})
    stale = await opts.async_configure(stale_retention["flow_id"], {"retention": 15})
    assert stale["errors"]["base"] == "changed"
    opts.async_abort(stale_retention["flow_id"])
    assert m.size == 0 and m.retention == 60
    from homeassistant.util.file import WriteError

    with (
        patch.object(m.water.store._io, "_write", side_effect=WriteError("disk full")),
        unittest.TestCase().assertLogs("homeassistant.helpers.storage", level="ERROR"),
        unittest.TestCase().assertRaises(OSError),
    ):
        await m.water.update(988, dt.utcnow())
    assert m.water.current is None
    from custom_components.meter_reader.diagnostics import (
        async_get_config_entry_diagnostics,
    )
    from custom_components.meter_reader.water import cycle_stats

    now = dt.utcnow()
    stats = cycle_stats({}, now, "candidate", 3, 212, True)
    await m.water.update(990, now, stats=stats)
    started = asyncio.Event()

    async def hanging():
        started.set()
        await asyncio.Event().wait()

    m.snapshot = hanging
    task = asyncio.create_task(m.measure())
    await asyncio.wait_for(started.wait(), 3)
    test = await option(second, "test")
    assert m.attempts == 1 and m.duration is None
    assert test["description_placeholders"]["attempts"] == "3"
    export = await async_get_config_entry_diagnostics(hass, second)
    assert export["attempts"] == 3 and export["analysis_ms"] == 212
    assert (await opts.async_configure(test["flow_id"], {}))["reason"] == "meter_busy"
    task.cancel()
    with unittest.TestCase().assertRaises(asyncio.CancelledError):
        await task
    assert m.task is not None and not m.task.cancelled()
    task = asyncio.create_task(m.measure())
    assert await manager.async_reload(second.entry_id)
    await task
    m = second.runtime_data
    assert hass.states.get(legacy.entity_id).state not in ("unknown", "unavailable")
    assert m.water.value("total") == 0.99 and m.last_success == m.water.observed
    assert m.retention == 60 and m.next_read is None
    filters = await option(second, "periods")
    await opts.async_configure(filters["flow_id"], {"periods": ["hour", "yesterday"]})
    assert registry.async_get(ids["day"]).disabled
    assert (
        registry.async_get(ids["yesterday"]).disabled_by
        == er.RegistryEntryDisabler.USER
    )
    ready, release = threading.Event(), threading.Event()

    def delayed(*args):
        ready.set()
        release.wait(5)
        return SimpleNamespace(reason="dark", litres=None, overlay=None), 1

    m.snapshot = AsyncMock(return_value=b"frame")
    with patch("custom_components.meter_reader.runtime.evaluate", delayed):
        task = asyncio.create_task(m.measure())
        try:
            assert await asyncio.to_thread(ready.wait, 4)
            await asyncio.wait_for(manager.async_remove(second.entry_id), 4)
        finally:
            release.set()
        await task
    await hass.async_block_till_done()
    assert m.closed and m.size == 0 and not pathlib.Path(m.water.store.path).exists()
    assert not er.async_entries_for_config_entry(registry, second.entry_id)
    assert not dr.async_entries_for_config_entry(dr.async_get(hass), second.entry_id)
    assert registry.async_get(cam.entity_id) and not first.runtime_data.closed
    again = await create(cam, "Second")
    assert not again.runtime_data.water.data and not again.runtime_data.size
    active = await option(again, "calibrate")
    assert active["step_id"] == "calibrate"
    await manager.async_remove(again.entry_id)
    assert again.entry_id not in hass.data.get("meter_reader_active_editors", {})
    assert registry.async_get(cam.entity_id)


async def run():
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree("custom_components", pathlib.Path(d) / "custom_components")
        hass = core.HomeAssistant(d)
        try:
            loader.async_setup(hass)
            hass.config.skip_pip = True
            hass.config_entries = config_entries.ConfigEntries(hass, {})
            await loader.async_get_custom_components(hass)
            await bootstrap.async_load_base_functionality(hass)
            from homeassistant.auth import auth_manager_from_config

            hass.auth = await auth_manager_from_config(hass, [], [])
            camera_id = (
                er.async_get(hass)
                .async_get_or_create(
                    "camera", "test", "cam", suggested_object_id="m100"
                )
                .entity_id
            )
            hass.config.internal_url = "http://127.0.0.1:8123"
            flow = hass.config_entries.flow
            form = await flow.async_init("meter_reader", context={"source": "user"})

            result = await flow.async_configure(
                form["flow_id"],
                {"camera": camera_id, "name": "Wasser", "profile": "heitland_m100"},
            )

            await hass.async_block_till_done()
            assert result["step_id"] == "calibration"
            assert not hass.config_entries.async_entries("meter_reader")
            blocked = await flow.async_configure(form["flow_id"], {})
            assert result["type"] == blocked["type"] == "external"
            assert (
                result["url"]
                == "http://127.0.0.1:8123/meter-reader?entry=setup_" + form["flow_id"]
            )
            draft_id = "setup_" + form["flow_id"]
            drafts = hass.data["meter_reader_setup_drafts"]
            await check_panel(hass, drafts[draft_id], example(), pending=True)
            assert not hass.states.async_entity_ids("button")
            assert flow.async_get(form["flow_id"])["step_id"] == "finish"
            finish = await flow.async_configure(form["flow_id"])
            assert finish["step_id"] == "finish" and finish["type"] == "form"
            assert not hass.config_entries.async_entries("meter_reader")
            assert finish["description_placeholders"] == {
                "whole": "333",
                "fraction": "363",
            }
            for minutes in (1.9, "nan"):
                invalid = await flow.async_configure(
                    form["flow_id"], {"automatic": True, "minutes": minutes}
                )
                assert (
                    invalid["errors"] == {"minutes": "whole_minutes"}
                    and draft_id in drafts
                )
            result = await flow.async_configure(
                form["flow_id"], {"automatic": True, "minutes": 17}
            )
            await hass.async_block_till_done()
            assert result["step_id"] == "summary"
            result = await flow.async_configure(form["flow_id"], {})
            await hass.async_block_till_done()
            assert draft_id not in drafts
            entry = result["result"]
            assert "calibration" in entry.data and "initial_reading" not in entry.data
            assert (
                entry.options["automatic"]
                and entry.options["minutes"] == 17
                and len(entry.options["periods"]) == 6
            )
            assert entry.runtime_data.cancel_interval
            assert entry.runtime_data.last_frame == hash(example(3.48))
            assert entry.runtime_data.water.value("total") == 333.363
            assert entry.runtime_data.water.value("delta") is None

            meter = entry.runtime_data
            raw = example()
            from homeassistant.components import frontend

            assert frontend.async_panel_exists(hass, "meter-reader")
            opts = hass.config_entries.options
            wizard = await opts.async_init(entry.entry_id)
            editor = await opts.async_configure(
                wizard["flow_id"], {"next_step_id": "calibrate"}
            )
            assert editor["step_id"] == "calibrate"
            editor_id = "edit_" + wizard["flow_id"]
            assert editor_id in editor["description_placeholders"]["link_start"]
            another = await opts.async_init(entry.entry_id)
            duplicate = await opts.async_configure(
                another["flow_id"], {"next_step_id": "calibrate"}
            )
            assert duplicate["reason"] == "editor_busy"
            await check_panel(hass, entry, raw, editor_id=editor_id)
            with patch.object(
                camera,
                "async_get_image",
                new_callable=AsyncMock,
                return_value=SimpleNamespace(content=raw),
            ):
                await entry.runtime_data.wizard.run("tester", {"action": "reference"})
            assert entry.runtime_data.wizard.active
            opts.async_abort(wizard["flow_id"])
            assert not entry.runtime_data.wizard.active and entry.runtime_data.size == 0
            assert frontend.async_panel_exists(hass, "meter-reader")
            meter = entry.runtime_data
            with patch.object(
                camera,
                "async_get_image",
                new_callable=AsyncMock,
                return_value=SimpleNamespace(content=raw),
            ) as fetch:
                raw = example(3.48, quality=91)
                frames = [SimpleNamespace(content=raw)]
                fetch.side_effect = frames
                await hass.services.async_call(
                    "button",
                    "press",
                    {"entity_id": hass.states.async_entity_ids("button")[0]},
                    blocking=True,
                )

                assert meter.value == 333.3635 and fetch.await_count == 1
                assert meter.water.value("delta") == 0
                assert len(hass.states.async_entity_ids("image")) == 2
                from homeassistant.components.image import async_get_image

                images = [
                    await async_get_image(hass, entity_id)
                    for entity_id in hass.states.async_entity_ids("image")
                ]
                assert {frame.content for frame in images} == {raw, meter.overlay}
                assert fetch.await_count == 1
                assert meter.size > len(raw)
                meter.cancel_expiry()
                meter.expire()
                assert meter.size == 0 and all(
                    s.state == "unavailable" for s in hass.states.async_all("image")
                )
                assert fetch.await_count == 1
                fetch.side_effect = TimeoutError
                await meter.measure()
                assert meter.status == "camera_error" and meter.value is None
                again = await flow.async_init(
                    "meter_reader", context={"source": "user"}
                )
                abort = await flow.async_configure(
                    again["flow_id"],
                    {
                        "camera": camera_id,
                        "name": "Duplicate",
                        "profile": "heitland_m100",
                    },
                )
                assert abort["reason"] == "already_configured"
                options = hass.config_entries.options
                form = await options.async_init(entry.entry_id)
                assert meter.water.value("total") == 333.363
                assert len(hass.states.async_entity_ids()) == 31
                check_sections(hass, entry)
                disabled = [
                    e
                    for e in er.async_entries_for_config_entry(
                        er.async_get(hass), entry.entry_id
                    )
                    if e.disabled
                ]
                assert not disabled
                day = next(
                    e
                    for e in er.async_entries_for_config_entry(
                        er.async_get(hass), entry.entry_id
                    )
                    if e.unique_id.endswith("_day")
                )
                form = await options.async_configure(
                    form["flow_id"], {"next_step_id": "correct"}
                )
                for text, confirm in [
                    ("333.362", False),
                    ("-1", True),
                    ("333.3625", True),
                ]:
                    form = await options.async_configure(
                        form["flow_id"], {"reading": text, "confirm": confirm}
                    )
                    assert form["errors"]
                await options.async_configure(
                    form["flow_id"], {"reading": "333,361", "confirm": True}
                )
                await hass.async_block_till_done()
                meter = entry.runtime_data
                assert meter.water.value("total") == 333.361
                total = next(
                    s
                    for s in hass.states.async_all("sensor")
                    if s.attributes.get("device_class") == "water"
                )
                assert (
                    total.attributes["state_class"] == "total"
                    and total.attributes["unit_of_measurement"] == "m³"
                )
                frames = [SimpleNamespace(content=example(quality=q)) for q in (93, 94)]
                fetch.side_effect = [frames[1]] * 3
                await meter.measure()
                assert (
                    meter.status == "unconfirmed"
                    and meter.water.value("total") == 333.361
                )
                fetch.side_effect = frames
                await meter.measure()
                fetch.side_effect = None
                fetch.return_value = frames[1]
                assert meter.water.value("delta") == 1 and meter.water.value("day") == 1
                success = meter.last_success
                await meter.measure()
                assert (
                    meter.status == "repeated_image" and meter.last_success == success
                )
                assert meter.value is None and meter.water.value("delta") == 1
                fetch.return_value = SimpleNamespace(content=example(quality=92))
                await meter.measure()
                assert (
                    meter.water.value("delta") == 0 and meter.water.value("year") == 1
                )
                form = await options.async_init(entry.entry_id)
                form = await options.async_configure(
                    form["flow_id"], {"next_step_id": "correct"}
                )
                form = await options.async_configure(
                    form["flow_id"], {"reading": "333.350", "confirm": True}
                )
                assert form["errors"]["reading"] == "too_low"
                await options.async_configure(
                    form["flow_id"], {"reading": "333.361", "confirm": True}
                )
                assert meter.water.value("day") == 0
                form = await options.async_init(entry.entry_id)
                form = await options.async_configure(
                    form["flow_id"], {"next_step_id": "schedule"}
                )
                invalid = await options.async_configure(
                    form["flow_id"], {"automatic": False, "minutes": 5.5}
                )
                assert invalid["errors"] == {"minutes": "whole_minutes"}
                await options.async_configure(
                    form["flow_id"], {"automatic": True, "minutes": 5}
                )
                await hass.async_block_till_done()
                assert not meter.closed and entry.runtime_data.cancel_interval
                assert entry.runtime_data.water.value("total") == 333.361
                assert hass.states.get(day.entity_id).state == "0"
                assert hass.states.get(total.entity_id).state == "333.361"
                await check_lifecycle(hass, entry)
                await remove_during_save(hass, entry)
                assert meter.size == 0
                assert await meter.water.store.async_load() is None
                assert not frontend.async_panel_exists(hass, "meter-reader")
                retry = await flow.async_init(
                    "meter_reader", context={"source": "user"}
                )
                await flow.async_configure(
                    retry["flow_id"],
                    {"camera": camera_id, "name": "Retry", "profile": "heitland_m100"},
                )
                assert frontend.async_panel_exists(hass, "meter-reader")
                from custom_components.meter_reader.panel import ACTIVE

                hass.data[ACTIVE]["setup_" + retry["flow_id"]].expire()
                assert ACTIVE not in hass.data
                assert not frontend.async_panel_exists(hass, "meter-reader")
                assert not drafts
                frontend.async_register_built_in_panel(
                    hass,
                    "custom",
                    frontend_url_path="meter-reader",
                    sidebar_title="Existing",
                )
                conflict = await flow.async_init(
                    "meter_reader", context={"source": "user"}
                )
                result = await flow.async_configure(
                    conflict["flow_id"],
                    {
                        "camera": camera_id,
                        "name": "Conflict",
                        "profile": "heitland_m100",
                    },
                )
                assert result["reason"] == "editor_conflict"
                assert (
                    not drafts
                    and hass.data[frontend.DATA_PANELS]["meter-reader"].sidebar_title
                    == "Existing"
                )
                frontend.async_remove_panel(hass, "meter-reader")
        finally:
            await hass.async_stop(force=True)


async def check_panel(hass, entry, raw, pending=False, editor_id=None):
    editor_id = editor_id or entry.entry_id
    import logging

    from homeassistant.components import frontend, websocket_api
    from homeassistant.exceptions import Unauthorized

    panel = hass.data[frontend.DATA_PANELS]["meter-reader"]
    assert not panel.sidebar_title
    assert panel.require_admin and panel.config_panel_domain is None
    replies = asyncio.Queue()
    user = SimpleNamespace(id="tester", is_admin=False)
    ws = websocket_api.ActiveConnection(
        logging.getLogger("test"), hass, replies.put_nowait, user, None, None
    )
    typ = "meter_reader/calibration"
    handler, _ = ws.handlers[typ]
    with unittest.TestCase().assertRaises(Unauthorized):
        handler(hass, ws, {"type": typ, "id": 1, "action": "list"})
    user.is_admin = True

    async def call(action, expected=None, **data):
        ws.async_handle(
            dict(
                id=ws.last_id + 1,
                type=typ,
                action=action,
                entry_id=editor_id,
                **data,
            )
        )
        response = await asyncio.wait_for(replies.get(), 4)
        if isinstance(response, (str, bytes)):
            import json

            response = json.loads(response)
        if expected:
            assert response["error"]["code"] == expected, response.get("error")
            return
        assert response["success"], response.get("error")
        return response["result"]

    assert (await call("list"))[0]["id"] == editor_id
    meter = entry.runtime_data
    with patch.object(
        camera,
        "async_get_image",
        new_callable=AsyncMock,
        return_value=SimpleNamespace(content=raw),
    ) as fetch:
        reference = await call("reference")
        session = reference["session"]
        assert meter.size == len(raw)
        await meter.measure()
        assert fetch.await_count == 1 and meter.value is None
        pts = [
            [211, 106],
            [252, 109],
            [293, 112],
            [333, 115],
            [374, 118],
            [495, 222],
            [447, 335],
            [330, 379],
            [208, 323],
        ]
        await call("preview", "bounds", session=session, points=pts[:5] + pts[5:][::-1])
        first = await call("preview", session=session, points=pts)
        assert first["exact"] == "00333.3625" and first["overlay"]
        args = dict(session=session, revision=first["revision"], confirmed=True)
        await call("save", "verify_first", **args)
        await call("verify", "same_image", **args)
        fetch.return_value = SimpleNamespace(content=example(2.51))
        assert (await call("verify", **args))["reason"] == "unchanged"
        fetch.return_value = SimpleNamespace(content=example(1.48))
        assert (await call("verify", **args))["reason"] == "decrease"
        fetch.return_value = SimpleNamespace(content=example(3.48))
        second = await call("verify", **args)
        assert second["proof"] and second["delta"] == 1
        assert ("calibration" not in entry.data) == pending
        updated = await call("preview", session=session, points=pts)
        await call("save", "confirm", proof=second["proof"], **args)
        args["revision"] = updated["revision"]
        second = await call("verify", **args)
        await call("save", proof=second["proof"], **args)
        assert meter.water.value("total") == (None if pending else 333.363)
        assert meter.value is None and meter.size == 0
        assert entry.data["calibration_points"] == pts
        assert "image" not in entry.data
        await call("save", "expired", proof=second["proof"], **args)
        if pending:
            return
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert entry.runtime_data.entry.data["calibration_points"] == pts
        assert (await call("list"))[0]["calibrated"]
        ref = await call("reference")
        assert ref["points"] == pts
        await call("cancel", session=ref["session"])
        assert not ws.subscriptions
        started, release = asyncio.Event(), asyncio.Event()

        async def delayed(*args, **kwargs):
            started.set()
            await release.wait()
            return SimpleNamespace(content=raw)

        fetch.side_effect = delayed
        ws.async_handle(
            dict(id=ws.last_id + 1, type=typ, action="reference", entry_id=editor_id)
        )
        await asyncio.wait_for(started.wait(), 4)
        assert ws.subscriptions
        ws.async_handle_close()
        release.set()
        await hass.async_block_till_done()
        assert not entry.runtime_data.wizard.active and not ws.subscriptions
        assert entry.runtime_data.size == 0


class IntegrationTest(unittest.TestCase):
    def test_editor_preview(self):
        from tools.preview import preview

        points = [
            [211, 106],
            [252, 109],
            [293, 112],
            [333, 115],
            [374, 118],
            [495, 222],
            [447, 335],
            [330, 379],
            [208, 323],
        ]
        from custom_components.meter_reader.profiles.layout import normalize

        moved = normalize([[x + 2, y + 20] for x, y in points])
        assert moved["dials"][0][0] == 742 and moved["dials"][2][1] == 972
        assert moved["dials"][0][0] - moved["dials"][1][0] == 72
        with self.assertRaisesRegex(ValueError, "span"):
            normalize(points[:-1] + [[100, 323]])
        image = example()
        with self.assertRaises(ValueError):
            preview(image, points[:5] + points[5:][::-1])
        result = preview(image, points)
        assert result["exact"] == "00333.3625" and result["overlay"]
        assert result["profile"]["dials"][0] == [742, 733]
        assert preview(b"invalid", points)["profile"] is None

    def test_meter(self):
        asyncio.run(run())

    def test_wheels(self):
        from custom_components.meter_reader.profiles import analyze

        for digits in (
            "00333",
            "00334",
            "00339",
            "00340",
            "00999",
            "01000",
            "12345",
            "67890",
            "99999",
        ):
            assert (
                analyze(example(digits=digits), "heitland_m100").litres
                == int(digits) * 1000 + 362
            )

    def test_validation(self):
        from custom_components.meter_reader.profiles import analyze
        from custom_components.meter_reader.runtime import check_change

        assert check_change(99, 100, 60, None) == "decrease"
        assert check_change(204, 100, 60, None) == "jump"
        assert check_change(101, 100, 60, None) == "unconfirmed"
        assert check_change(101, 100, 60, 101) == "candidate"
        assert analyze(example()[:-10], "heitland_m100").reason == "invalid_image"
        for size, reason in [((640, 480), "dark"), ((320, 240), "wrong_size")]:
            stream = BytesIO()
            Image.new("RGB", size).save(stream, format="JPEG")
            assert analyze(stream.getvalue(), "heitland_m100").reason == reason

    def test_boundaries(self):
        from custom_components.meter_reader.profiles import analyze

        result = analyze(example(2.001, tenth=0.01), "heitland_m100")
        assert result.reason == "litre_boundary" and result.litres is None
        result = analyze(example(2.1, tenth=1.02), "heitland_m100")
        assert result.reason == "fine_dial_boundary" and result.litres == 333362

    def test_observation(self):
        from datetime import UTC, datetime, timedelta

        from custom_components.meter_reader.water import Water

        async def exercise():
            hass = SimpleNamespace(state=core.CoreState.running)
            store = AsyncMock()
            store.async_save.side_effect = lambda data: setattr(
                store.async_load, "return_value", data
            )
            with patch(
                "custom_components.meter_reader.water.storage", return_value=store
            ):
                now = datetime.now(UTC)
                water = Water(hass, None)
                await water.update(1000, now - timedelta(hours=11))
                await water.update(1010, now - timedelta(hours=10))
                await water.update(1010, now)
                await water.update(1010, now, correct=True)
                assert water.value("delta") == 0 and store.async_save.await_count == 3
                store.async_load.return_value = water.data.copy()
                restored = Water(hass, None)
                await restored.load()
                assert restored.observed == now and restored.stamp == now - timedelta(
                    hours=10
                )
                restored.data.pop("observed")
                assert restored.observed == restored.stamp
                hass.state = core.CoreState.stopping
                with self.assertRaises(RuntimeError):
                    await restored.update(1020, now)
                await restored.drain()
                assert (
                    restored.current["litres"] == 1010
                    and store.async_save.await_count == 3
                )

        asyncio.run(exercise())

    def test_legacy_requires_calibration(self):
        from custom_components.meter_reader.runtime import Meter

        with patch("custom_components.meter_reader.water.storage"):
            meter = Meter(None, SimpleNamespace(data={"profile": "heitland_m100"}))
        meter.snapshot = AsyncMock()
        meter.water.data = {"current": {"litres": 333361}}
        asyncio.run(meter.measure())
        meter.snapshot.assert_not_awaited()
        assert (
            meter.status == "needs_calibration"
            and meter.water.value("total") == 333.361
        )

    def test_first_legacy_measurement(self):
        from custom_components.meter_reader.runtime import Meter, Reading

        async def run_first():
            with patch(
                "custom_components.meter_reader.water.storage", return_value=AsyncMock()
            ):
                meter = Meter(
                    SimpleNamespace(state=core.CoreState.running),
                    SimpleNamespace(data={"calibration": True}),
                )
            meter.water.store.async_save.side_effect = lambda data: setattr(
                meter.water.store.async_load, "return_value", data
            )
            frames = iter([b"first", b"confirmed"])

            async def capture():
                meter.raw = next(frames)
                return Reading(333362, "333.3625", "candidate")

            meter.capture = capture
            with patch(
                "custom_components.meter_reader.runtime.asyncio.sleep",
                new_callable=AsyncMock,
            ):
                await meter._read()
            assert (
                meter.water.value("total") == 333.362
                and meter.water.value("delta") is None
            )

        asyncio.run(run_first())

    def test_calendar(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        from custom_components.meter_reader.water import advance, keys, parse_total

        tz = ZoneInfo("Europe/Berlin")
        with patch(
            "custom_components.meter_reader.water.dt_util.as_local",
            side_effect=lambda t: t.astimezone(tz),
        ):
            a = datetime(2026, 10, 25, 2, 30, tzinfo=tz)
            b = a.replace(fold=1)
            assert keys(a)["hour"] != keys(b)["hour"]
            x = advance(None, 100, a)
            x = advance(x, 103, a)
            x = advance(x, 107, b)
            assert x["periods"]["hour"][1] == 4 and x["periods"]["day"][1] == 7
            x = advance(x, 109, datetime(2027, 1, 4, 0, 0, tzinfo=tz))
            assert all(amount == 2 for _, amount in x["periods"].values())
            assert parse_total("0,001") == 1
