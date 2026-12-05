"""Platform setup, actions, callbacks, and the HomeKit hide option."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_COLOR_TEMP_KELVIN, ATTR_HS_COLOR
from homeassistant.const import ATTR_TEMPERATURE
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.lightwave_smart.climate import CURRENT_HVAC_OFF
from custom_components.lightwave_smart.const import CONF_HOMEKIT, CONF_LW_AUTH_METHOD, DOMAIN
from custom_components.lightwave_smart import light as light_module
from custom_components.lightwave_smart.light import (
    _async_read_unknown_mappings,
    _off_led_name,
    _remove_light_entity,
    _remove_stale_led_entities,
)
from custom_components.lightwave_smart.select import (
    _COLOUR_SETUPS,
    _DEFAULT_OUTPUT_MAP,
    _map_matches_mode,
    _output_roles,
)
from custom_components.lightwave_smart.sensor import LWRF2Sensor
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import State
from pytest_homeassistant_custom_component.common import MockConfigEntry, mock_restore_cache
from tests.helpers.link import add_device, add_featureset


def _eid(hass, domain, unique_id):
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)


def _entities(hass, entry):
    return entry.runtime_data.entities


def _link(hass, entry):
    return entry.runtime_data.link


async def _setup(hass, options=None, before=None):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_LW_AUTH_METHOD: "password",
            CONF_USERNAME: "user@example.com",
            CONF_PASSWORD: "secret",
        },
        options=options or {},
        unique_id=DOMAIN,
        title="House",
    )
    entry.add_to_hass(hass)
    if before is not None:
        before(hass, entry)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _by_featureset(entities, featureset_id, cls_name):
    return next(
        entity
        for entity in entities
        if getattr(entity, "_featureset_id", None) == featureset_id and entity.__class__.__name__ == cls_name
    )


async def test_platforms_create_entities_and_actions(hass, mock_link):
    def before(hass, entry):
        registry = er.async_get(hass)
        registry.async_get_or_create(
            "light", DOMAIN, "s1-dimmer-b_offLed", config_entry=entry, suggested_object_id="old_off_led"
        )
        registry.async_get_or_create(
            "light", DOMAIN, "s1-dimmer-a_ledIndicator", config_entry=entry, suggested_object_id="old_indicator"
        )
        registry.async_get_or_create(
            "light", DOMAIN, "s1-mk4_offLed", config_entry=entry, suggested_object_id="mk4_off"
        )
        registry.async_get_or_create(
            "switch",
            DOMAIN,
            "s1-switch-fs_smartSwitch",
            config_entry=entry,
            hidden_by=er.RegistryEntryHider.INTEGRATION,
        )
        registry.async_get_or_create(
            "binary_sensor",
            DOMAIN,
            "s1-window-fs_windowPosition",
            config_entry=entry,
            hidden_by=er.RegistryEntryHider.INTEGRATION,
        )

    entry = await _setup(hass, before=before)
    registry = er.async_get(hass)
    link = _link(hass, entry)
    entities = _entities(hass, entry)

    assert _eid(hass, "light", "s1-dimmer_offLed") == "light.old_off_led"
    off_led = next(entity for entity in entities if entity.unique_id == "s1-dimmer_offLed")
    assert off_led.has_entity_name is True
    assert off_led.name == "Off LED"
    assert (DOMAIN, "s1-dimmer-a") in off_led.device_info["identifiers"]
    assert registry.async_get_entity_id("light", DOMAIN, "s1-dimmer-a_ledIndicator") is None
    assert registry.async_get_entity_id("light", DOMAIN, "s1-mk4_offLed") is None
    assert _eid(hass, "light", "s1-mk4-fs_uiLEDOnColour") is not None
    assert _eid(hass, "light", "s1-mk4-fs_uiLEDOffColour") is not None
    switch_entry = registry.async_get(_eid(hass, "switch", "s1-switch-fs_smartSwitch"))
    assert switch_entry.hidden_by is None
    window_entry = registry.async_get(_eid(hass, "binary_sensor", "s1-window-fs_windowPosition"))
    assert window_entry.hidden_by is None
    assert registry.async_get(_eid(hass, "switch", "s1-gen1-fs_smartSwitch")).hidden_by is None

    switch_id = _eid(hass, "switch", "s1-switch-fs_smartSwitch")
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch_id}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch_id}, blocking=True)
    socket_id = _eid(hass, "switch", "s1-socket-fs_smartSocket")
    await hass.services.async_call("switch", "turn_on", {"entity_id": socket_id}, blocking=True)

    light_id = _eid(hass, "light", "s1-dimmer-a_smartLightSwitch")
    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": light_id, ATTR_BRIGHTNESS: 128},
        blocking=True,
    )
    await hass.services.async_call(DOMAIN, "set_brightness", {"entity_id": light_id, "brightness": 200}, blocking=True)
    await hass.services.async_call("light", "turn_off", {"entity_id": light_id}, blocking=True)

    clicks = []
    hass.bus.async_listen("lightwave_smart.click", lambda event: clicks.append(event))
    button = link.featuresets["s1-switch-fs"].features["uiButton"]
    button.decoded_obj = {"eventType": "Short", "presses": 1}
    link.featuresets["s1-switch-fs"].call_event_callbacks(button, 0, 1)
    pair = link.featuresets["s1-dimmer-a"].features["uiButtonPair"]
    pair.decoded_obj = {"upDown": "Up", "eventType": "Long", "presses": 1}
    link.featuresets["s1-dimmer-a"].call_event_callbacks(pair, 0, 512)
    pair.decoded_obj = {"upDown": "Down", "eventType": "Short", "presses": 3}
    link.featuresets["s1-dimmer-a"].call_event_callbacks(pair, 0, 1)
    await hass.async_block_till_done()
    assert clicks

    event_entity = _by_featureset(entities, "s1-dimmer-a", "LWRF2UIButton")
    event_entity.async_update_callback()
    assert "lwrf_switch" in event_entity.extra_state_attributes

    cover = _by_featureset(entities, "s1-cover-fs", "LWRF2Cover")
    assert cover.current_cover_position is None
    assert cover.is_closed is None
    assert cover.is_opening is False
    link.featuresets["s1-cover-fs"].features["threeWayRelay"]._state = 1
    assert cover.is_opening is True
    link.featuresets["s1-cover-fs"].features["threeWayRelay"]._state = 2
    assert cover.is_closing is True
    link.featuresets["s1-cover-fs"].features["threeWayRelay"]._state = "nope"
    assert cover.is_opening is False
    link.featuresets["s1-cover-fs"].features["threeWayRelay"]._state = None
    assert cover._relay() is None
    await cover.async_open_cover()
    await cover.async_close_cover()
    await cover.async_stop_cover()
    cover.async_update_callback()

    climate = _by_featureset(entities, "s1-trv-fs", "LWRF2Climate")
    await climate.async_set_temperature(**{ATTR_TEMPERATURE: 21})
    await climate.async_set_humidity(40)
    await climate.async_set_hvac_mode("off")
    await climate.async_set_hvac_mode("heat")
    await climate.async_set_preset_mode("60%")
    await climate.async_set_preset_mode("Auto")
    assert climate.min_temp == 0
    assert climate.max_temp == 40
    assert climate.preset_modes
    link.featuresets["s1-trv-fs"].features["targetTemperature"]._state = 400
    link.featuresets["s1-trv-fs"].features["valveLevel"]._state = 50
    await climate.async_update()
    assert climate.preset_mode == "Auto"
    link.featuresets["s1-trv-fs"].features["heatState"]._state = 0
    await climate.async_update()
    assert climate.hvac_mode == "off"
    assert climate.hvac_action == CURRENT_HVAC_OFF
    climate.async_update_callback()
    stat = _by_featureset(entities, "s1-stat-fs", "LWRF2Climate")
    assert stat.hvac_modes == ["heat"]
    assert stat.current_humidity is False
    assert stat.target_humidity is False
    link.featuresets["s1-stat-fs"].features["callForHeat"]._state = None
    await stat.async_update()
    link.featuresets["s1-stat-fs"].features["temperature"]._state = None
    await stat.async_update()
    from custom_components.lightwave_smart.climate import LWRF2Climate

    link.featuresets["s1-stat-fs"].features["callForHeat"]._state = None
    fresh_stat = LWRF2Climate("Thermostat", "s1-stat-fs", link)
    assert fresh_stat is not None

    lock = _by_featureset(entities, "s1-socket-fs", "LWRF2Lock")
    assert lock.is_locked is True
    await lock.async_unlock()
    assert lock.is_locked is False
    await lock.async_lock()
    lock.async_update_callback()

    select = _by_featureset(entities, "s1-driver-fs", "LWRF2ColourSetup")
    assert select.current_option == "Warm White Cool White (CCT)"
    await select.async_select_option("RGB")
    link.featuresets["s1-driver-fs"].features["colourOutputMap"]._state = _DEFAULT_OUTPUT_MAP[0]
    await select.async_select_option("White")
    link.featuresets["s1-driver-fs"].features["colourOutputMap"]._state = None
    await select.async_select_option("RGB with White")
    link.featuresets["s1-driver-fs"].features["colourSetup"]._state = "bad"
    await select.async_update()
    assert select.current_option is None
    link.featuresets["s1-driver-fs"].features["colourSetup"]._state = 99
    await select.async_update()
    assert select.current_option is None
    select.async_update_callback()
    assert select.extra_state_attributes

    driver = _by_featureset(entities, "s1-driver-fs", "LWRF2LEDDriver")
    link.featuresets["s1-driver-fs"].features["colourSetup"]._state = 0
    await driver.async_update()
    assert driver.color_mode == "brightness"
    assert driver.supported_color_modes == {"brightness"}
    await driver.async_turn_on(**{ATTR_BRIGHTNESS: 0})
    link.featuresets["s1-driver-fs"].features["colourSetup"]._state = 1
    await driver.async_update()
    assert driver.color_mode == "hs"
    driver._featureset.features["colourSaturation"]._state = "bad"
    await driver.async_turn_on(**{ATTR_HS_COLOR: (10, 0), ATTR_BRIGHTNESS: 10})
    driver._featureset.features["colourSaturation"]._state = 80
    driver._featureset.features["colourHue"]._state = None
    await driver.async_turn_on(**{ATTR_HS_COLOR: (20, 0)})
    driver._featureset.features["colourHue"]._state = 30
    driver._featureset.features["colourSaturation"]._state = 90
    await driver.async_turn_on(**{ATTR_HS_COLOR: (40, 10)})
    await driver.async_turn_on(**{ATTR_HS_COLOR: (40, 100)})
    link.featuresets["s1-driver-fs"].features["colourSetup"]._state = 3
    await driver.async_update()
    assert driver.color_mode == "color_temp"
    await driver.async_turn_on(**{ATTR_COLOR_TEMP_KELVIN: 100, ATTR_BRIGHTNESS: 1})
    await driver.async_turn_on(**{ATTR_COLOR_TEMP_KELVIN: 20000})
    link.featuresets["s1-driver-fs"].features["colourSetup"]._state = None
    await driver.async_update()
    assert "color_temp" in driver.supported_color_modes
    assert driver.min_color_temp_kelvin == 2000
    assert driver.max_color_temp_kelvin == 9800
    link.featuresets["s1-driver-fs"].features["dimLevel"]._state = None
    link.featuresets["s1-driver-fs"].features["colourTemperature"]._state = 0
    link.featuresets["s1-driver-fs"].features["colourHue"]._state = None
    await driver.async_update()
    assert driver.is_on is False or driver.brightness is None
    driver._brightness = 0
    driver._state = 1
    assert driver.is_on is False
    driver.async_update_callback(feature="uiButtonPair", new_value=1)
    assert driver.extra_state_attributes

    dimmer = _by_featureset(entities, "s1-dimmer-a", "LWRF2Light")
    await dimmer.async_set_rgb(0x010203)
    dimmer.async_update_callback(feature="uiButtonPair", new_value=1)
    link.featuresets["s1-dimmer-a"].features["dimLevel"]._state = None
    await dimmer.async_update()
    assert dimmer.brightness is None

    led = next(entity for entity in entities if getattr(entity, "feature_type", None) == "rgbColor")
    await led.async_turn_on(rgb_color=(10, 20, 30), brightness=100)
    await led.async_turn_off()
    led.async_update_callback(feature="rgbColor", feature_id=led._featureset.features["rgbColor"].id, new_value=0)
    led.async_update_callback(feature="rgbColor", feature_id="missing", new_value=0x112233)
    led.async_update_callback(feature="switch")
    await led.async_update()
    assert led.rgb_color
    assert led.supported_color_modes == {"rgb"}
    gang = next(entity for entity in entities if getattr(entity, "feature_type", None) == "uiLEDOnColour")
    await gang.async_turn_on(brightness=255)
    await gang.async_turn_off()
    assert gang.extra_state_attributes

    sensors = [
        entity
        for entity in entities
        if entity.__class__.__name__ == "LWRF2Sensor"
        and getattr(entity, "_featureset_id", None) == "s1-dimmer-a"
    ]
    by_key = {sensor.entity_description.key: sensor for sensor in sensors}
    link.featuresets["s1-dimmer-a"].features["power"]._state = None
    await by_key["power"].async_update()
    assert by_key["power"].native_value == 12
    link.featuresets["s1-dimmer-a"].features["power"]._state = 15
    await by_key["power"].async_update()
    assert by_key["power"].native_value == 15
    link.featuresets["s1-dimmer-a"].features["lightLevel"]._state = 50
    await by_key["lightLevel"].async_update()
    assert by_key["lightLevel"].native_value == 150
    link.featuresets["s1-dimmer-a"].features["temperature"]._state = 215
    await by_key["temperature"].async_update()
    assert by_key["temperature"].native_value == 21.5
    dawn = next(
        entity
        for entity in entities
        if entity.__class__.__name__ == "LWRF2Sensor" and entity.entity_description.key == "dawnTime"
    )
    assert isinstance(dawn.native_value, datetime)
    link.featuresets["s1-hub"].features["dawnTime"]._state = None
    await dawn.async_update()
    kept = dawn._state
    link.featuresets["s1-hub"].features["year"]._state = None
    link.featuresets["s1-hub"].features["dawnTime"]._state = 100
    await dawn.async_update()
    assert dawn._state == kept
    dawn._state = None
    await dawn.async_update()
    assert dawn._state is None
    link.featuresets["s1-hub"].features["year"]._state = "bad"
    link.featuresets["s1-hub"].features["month"]._state = 11
    link.featuresets["s1-hub"].features["day"]._state = 16
    assert dawn._dawn_dusk_datetime(10) is None
    link.featuresets["s1-hub"].features["year"]._state = 2026
    assert dawn._dawn_dusk_datetime(-1) is None
    assert dawn._dawn_dusk_datetime(86400) == datetime(2026, 11, 17, tzinfo=timezone.utc)
    assert dawn._feature_state("missing") is None
    assert dawn._dawn_dusk_datetime(None) is None
    dawn.async_update_callback()

    event_sensor = next(entity for entity in entities if entity.__class__.__name__ == "LWRF2EventSensor")
    before_value = event_sensor.native_value
    await event_sensor.async_update()
    assert event_sensor.native_value >= before_value
    event_sensor.hass = hass
    await event_sensor.async_added_to_hass()
    event_sensor.async_update_callback()
    binary = _by_featureset(entities, "s1-window-fs", "LWRF2BinarySensor")
    link.featuresets["s1-window-fs"].features["windowPosition"]._state = 0
    await binary.async_update()
    assert binary.is_on == 0
    binary.async_update_callback()
    cloud = next(entity for entity in entities if entity.__class__.__name__ == "LWRF2LinkBinarySensor")
    assert cloud.is_on is True
    cloud.hass = None
    cloud._async_periodic_refresh(None)
    cloud.hass = hass

    updates = [entity for entity in entities if entity.__class__.__name__ == "LWRF2Update"]
    update = next(entity for entity in updates if entity._device.device_id == "s1-dimmer")
    assert await update.async_release_notes() == "Fixes"
    update.release_summary = None
    assert await update.async_release_notes() == "None"
    update._device.firmware_version = "9.9.9"
    update.async_update_callback()
    saved_id = link.config_entry_id
    link.config_entry_id = None
    update._update_device_sw_version()
    link.config_entry_id = saved_id
    async def _stay_offline():
        update._device.connection_status = None
        return None

    update._device.async_refresh_connection_status = _stay_offline
    update._device.connection_status = None
    with pytest.raises(HomeAssistantError):
        await update.async_install(None, False)

    async def _refresh():
        update._device.connection_status = "connected"
        return "connected"

    update._device.async_refresh_connection_status = _refresh
    link._ws._connected = True
    await update.async_install("1.2.0", False)
    assert link._ws.sent
    update._device.firmware_update_in_progress = True

    class _Boom:
        @property
        def firmware_version(self):
            raise RuntimeError("fw")

        latest_firmware_version = "1"
        latest_firmware_release_summary = None
        firmware_update_in_progress = False

    original = update._device
    update._device = _Boom()
    update.async_update_callback()
    update._device = original

    assert _off_led_name([type("F", (), {"name": ""})()]) == "Off LED"
    assert _off_led_name([type("F", (), {"name": "  "})(), type("F", (), {"name": "Gang (primary)"})()]) == "Gang (primary) Off LED"
    _remove_light_entity(registry, "does-not-exist")
    _remove_stale_led_entities(registry, [type("F", (), {"featureset_id": "none"})()], "none_offLed")

    # Exercise a sensor constructed with a missing feature key.
    orphan = LWRF2Sensor("Orphan", "s1-dimmer-a", link, by_key["power"].entity_description, hass)
    assert orphan._feature_state("not-a-feature") is None


async def test_demapped_gang_has_led_indicator(hass, mock_link, link_script, caplog):
    """A de-mapped gang gets an LED Indicator beside the shared Off LED."""

    def demap(link):
        device = add_device(link, "s1-demap", "L22", room="Hall")
        free = add_featureset(
            link,
            device,
            "s1-demap-a",
            "Hall free",
            {"switch": 1, "dimLevel": 100, "rgbColor": 0x0000FF, "uiIndicator": 0x00FF00, "uiIOMap": 1},
        )
        free.features["uiIOMap"].channel_input_mapped = False
        add_featureset(
            link,
            device,
            "s1-demap-b",
            "Hall mapped",
            {"switch": 0, "dimLevel": 0, "rgbColor": 0x0000FF, "uiIndicator": 0, "uiIOMap": 1},
        )
        restored = add_featureset(
            link,
            device,
            "s1-demap-c",
            "Hall restored",
            {"switch": 1, "dimLevel": 100, "rgbColor": 0x0000FF, "uiIndicator": None, "uiIOMap": 1},
        )
        restored.features["uiIOMap"].channel_input_mapped = False

    link_script.after_prepare = demap

    def before(hass, entry):
        registry = er.async_get(hass)
        registry.async_get_or_create(
            "light", DOMAIN, "s1-demap-a_ledIndicator", config_entry=entry, suggested_object_id="free_indicator"
        )
        registry.async_get_or_create(
            "light", DOMAIN, "s1-demap-b_ledIndicator", config_entry=entry, suggested_object_id="mapped_indicator"
        )
        registry.async_get_or_create(
            "light", DOMAIN, "s1-demap-c_ledIndicator", config_entry=entry, suggested_object_id="restored_indicator"
        )
        mock_restore_cache(
            hass,
            [State("light.restored_indicator", "on", {"rgb_color": [255, 0, 0], "brightness": 128})],
        )

    entry = await _setup(hass, before=before)
    link = _link(hass, entry)
    entities = _entities(hass, entry)
    sent = link._ws.sent

    assert _eid(hass, "light", "s1-demap-a_ledIndicator") == "light.free_indicator"
    assert _eid(hass, "light", "s1-demap-b_ledIndicator") is None
    assert _eid(hass, "light", "s1-demap_offLed") is not None
    free = next(entity for entity in entities if entity.unique_id == "s1-demap-a_ledIndicator")
    restored = next(entity for entity in entities if entity.unique_id == "s1-demap-c_ledIndicator")
    assert free.name == "LED Indicator"
    assert free.assumed_state is True
    assert free.is_on is True
    assert free.rgb_color == (0, 255, 0)
    assert restored.is_on is True
    assert restored.rgb_color == (255, 0, 0)
    assert restored.brightness == 128

    restored.async_update_callback(feature="switch")
    await hass.async_block_till_done()
    assert restored.is_on is True

    await hass.services.async_call(
        "light", "turn_on", {"entity_id": "light.free_indicator", "rgb_color": [255, 0, 0]}, blocking=True
    )
    item = sent[-1].get_items()[0]["payload"]
    assert item["featureId"] == "s1-demap-a-uiIndicator"
    assert item["value"] == 0xFF0000

    device = link.devices["s1-demap"]
    count = len(sent)
    device.set_connection_status("disconnected")
    device.set_connection_status("connected")
    await hass.async_block_till_done()
    written = {message.get_items()[0]["payload"]["featureId"] for message in sent[count:]}
    assert written == {"s1-demap-a-uiIndicator", "s1-demap-c-uiIndicator"}

    await hass.services.async_call("light", "turn_off", {"entity_id": "light.free_indicator"}, blocking=True)
    count = len(sent)
    device.set_connection_status("disconnected")
    device.set_connection_status("connected")
    await hass.async_block_till_done()
    written = {message.get_items()[0]["payload"]["featureId"] for message in sent[count:]}
    assert written == {"s1-demap-c-uiIndicator"}

    async def fail(*args, **kwargs):
        raise RuntimeError("offline")

    link.async_set_led_rgb_by_featureset_id = fail
    device.set_connection_status("disconnected")
    device.set_connection_status("connected")
    await hass.async_block_till_done()
    assert "Could not restore the LED Indicator on s1-demap-c" in caplog.text
    assert restored.is_on is True


async def test_gang_mapping_change_reloads(hass, mock_link, link_script, monkeypatch):
    """Mapping or de-mapping a gang reloads once so its LED Indicator follows."""

    def gangs(link):
        device = add_device(link, "s1-map", "L22", room="Hall")
        for featureset_id, name, io_map in (
            ("s1-map-a", "Hall free", 1),
            ("s1-map-b", "Hall mapped", 1),
            ("s1-map-c", "Hall unread", None),
            ("s1-map-d", "Hall unknown", None),
        ):
            add_featureset(
                link,
                device,
                featureset_id,
                name,
                {"switch": 1, "dimLevel": 100, "rgbColor": 0x0000FF, "uiIndicator": 0, "uiIOMap": io_map},
            )
        for featureset_id in ("s1-map-a", "s1-map-c", "s1-map-d"):
            link.featuresets[featureset_id].features["uiIOMap"].channel_input_mapped = False

        async def no_answer():
            return None

        link.featuresets["s1-map-d"].features["uiIOMap"].async_read_feature_state = no_answer

    link_script.after_prepare = gangs

    def before(hass, entry):
        er.async_get(hass).async_get_or_create(
            "light", DOMAIN, "s1-map-d_ledIndicator", config_entry=entry, suggested_object_id="unknown_indicator"
        )

    entry = await _setup(hass, before=before)
    link = _link(hass, entry)
    reloads = []
    monkeypatch.setattr(hass.config_entries, "async_schedule_reload", reloads.append)
    free = link.featuresets["s1-map-a"]
    mapped = link.featuresets["s1-map-b"]
    assert _eid(hass, "light", "s1-map-a_ledIndicator") is not None
    assert _eid(hass, "light", "s1-map-b_ledIndicator") is None
    assert link.featuresets["s1-map-c"].features["uiIOMap"].state == 1
    assert _eid(hass, "light", "s1-map-c_ledIndicator") is not None
    assert _eid(hass, "light", "s1-map-d_ledIndicator") == "light.unknown_indicator"
    assert not any(entity.unique_id == "s1-map-d_ledIndicator" for entity in _entities(hass, entry))

    mapped.call_event_callbacks(mapped.features["switch"], 1, 0)
    free.call_event_callbacks(free.features["uiIOMap"], 1, 1)
    free.call_event_callbacks(free.features["uiIOMap"], 1, 3)
    assert reloads == []

    mapped.features["uiIOMap"].channel_input_mapped = False
    mapped.call_event_callbacks(mapped.features["uiIOMap"], None, 0)
    assert reloads == []
    mapped.call_event_callbacks(mapped.features["uiIOMap"], 1, 0)
    mapped.call_event_callbacks(mapped.features["uiIOMap"], 0, 0)
    await hass.async_block_till_done()
    assert reloads == [entry.entry_id]

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert mapped._event_callbacks == []
    assert free._event_callbacks == []


async def test_mapping_read_timeout(monkeypatch, caplog):
    """A slow mapping read leaves the gang unknown instead of blocking setup."""

    class SlowMapping:
        state = None

        async def async_read_feature_state(self):
            await asyncio.sleep(1)

    monkeypatch.setattr(light_module, "MAPPING_READ_TIMEOUT", 0.01)
    await _async_read_unknown_mappings([SimpleNamespace(features={"uiIOMap": SlowMapping()})])
    assert "Timed out reading gang button mappings" in caplog.text


def test_colour_output_map_rules():
    assert _output_roles("nope") is None
    assert _output_roles(None) is None
    assert _map_matches_mode("nope", 0) is False
    for mode, value in enumerate(_DEFAULT_OUTPUT_MAP):
        assert _map_matches_mode(value, mode) is True
    assert _map_matches_mode(0, 4) is False
    assert _COLOUR_SETUPS


async def test_homekit_hides_cloud_features(hass, mock_link):
    def before(hass, entry):
        registry = er.async_get(hass)
        registry.async_get_or_create(
            "event",
            DOMAIN,
            "s1-switch-fs_uiButton",
            config_entry=entry,
            hidden_by=er.RegistryEntryHider.INTEGRATION,
        )
        registry.async_get_or_create(
            "update",
            DOMAIN,
            "s1-dimmer_firmware",
            config_entry=entry,
            hidden_by=er.RegistryEntryHider.INTEGRATION,
        )
        registry.async_get_or_create(
            "binary_sensor",
            DOMAIN,
            "s1-window-fs_uiDigitalInput",
            config_entry=entry,
            hidden_by=er.RegistryEntryHider.INTEGRATION,
        )

    entry = await _setup(hass, options={CONF_HOMEKIT: True}, before=before)
    registry = er.async_get(hass)

    def hidden(domain, unique_id):
        entity_id = _eid(hass, domain, unique_id)
        assert entity_id is not None
        return registry.async_get(entity_id).hidden_by

    assert hidden("light", "s1-dimmer-a_smartLightSwitch") == er.RegistryEntryHider.INTEGRATION
    assert hidden("switch", "s1-switch-fs_smartSwitch") == er.RegistryEntryHider.INTEGRATION
    assert hidden("event", "s1-switch-fs_uiButton") is None
    assert hidden("event", "s1-dimmer-a_uiButtonPair") is None
    assert hidden("binary_sensor", "s1-window-fs_windowPosition") == er.RegistryEntryHider.INTEGRATION
    assert hidden("binary_sensor", "s1-window-fs_movement") == er.RegistryEntryHider.INTEGRATION
    assert hidden("binary_sensor", "s1-socket-fs_outletInUse") == er.RegistryEntryHider.INTEGRATION
    assert hidden("binary_sensor", "s1-stat-fs_callForHeat") == er.RegistryEntryHider.INTEGRATION
    assert hidden("binary_sensor", "s1-window-fs_uiDigitalInput") is None
    assert hidden("update", "s1-dimmer_firmware") is None
    assert hidden("light", "s1-mk4-fs_uiLEDOnColour") is None
    assert hidden("switch", "s1-gen1-fs_smartSwitch") is None
    assert hidden("binary_sensor", "s1-hub_cloudLink") is None
    assert hidden("binary_sensor", "s1-dimmer_connectivity") is None
    assert hidden("climate", "s1-trv-fs_thermostat") is None
    assert hidden("cover", "s1-cover-fs_cover") is None
    assert hidden("lock", "s1-socket-fs_lock") is None
    assert hidden("select", "s1-driver-fs_colourSetup") is None
    assert entry.title == "House"


async def test_event_sensor_constructor_is_caught(hass, mock_link):
    entry = await _setup(hass)
    from custom_components.lightwave_smart import sensor as sensor_mod

    real = sensor_mod.LWRF2EventSensor

    class Boom(real):
        def __init__(self, *args, **kwargs):
            raise RuntimeError("event")

    sensor_mod.LWRF2EventSensor = Boom
    try:
        await sensor_mod.async_setup_entry(hass, entry, lambda entities: None)
    finally:
        sensor_mod.LWRF2EventSensor = real


async def test_parent_device_custom_name_survives_reload(hass, mock_link):
    entry = await _setup(hass)
    registry = er.async_get(hass)
    entity_id = _eid(hass, "update", "s1-dimmer_firmware")
    assert entity_id is not None
    from homeassistant.helpers import device_registry as dr

    device_reg = dr.async_get(hass)
    device_id = registry.async_get(entity_id).device_id
    registry.async_update_entity(entity_id, name="Dimmer firmware custom")

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    restored = registry.async_get(_eid(hass, "update", "s1-dimmer_firmware"))
    assert restored is not None
    assert restored.name == "Dimmer firmware custom"
    assert restored.device_id == device_id
    assert device_reg.async_get(device_id) is not None
