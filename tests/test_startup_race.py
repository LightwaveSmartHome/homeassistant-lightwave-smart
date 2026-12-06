"""States that arrive while the light platform is still setting up are not lost."""

from custom_components.lightwave_smart import light as light_module
from tests.helpers.link import add_device, add_featureset
from tests.test_platforms import _entities, _setup


def _hub_answers(featureset, values):
    """Deliver feature states the way the link does when the hub replies."""
    for feature_type, value in values.items():
        feature = featureset.features[feature_type]
        prev_value = feature._state
        feature._state = value
        featureset.call_event_callbacks(feature, prev_value, value)


async def test_state_arriving_during_mapping_read_is_kept(hass, mock_link, link_script, monkeypatch):
    """A light's switch, level and Off LED colour can arrive while the gang mappings are read.

    The light platform builds its entities, waits for unread gang mappings, then
    adds the entities. A state that arrives in that wait fires the feature
    callbacks before the new entities have subscribed. The entities must still
    show it once they are added, not the value they were built with.
    """

    def gangs(link):
        device = add_device(link, "s1-race", "L21", room="Hall")
        add_featureset(
            link,
            device,
            "s1-race-a",
            "Hall race",
            {"switch": None, "dimLevel": None, "rgbColor": None, "uiIndicator": 0, "uiIOMap": None},
        )

    link_script.after_prepare = gangs
    read_mappings = light_module._async_read_unknown_mappings

    async def hub_answers_during_read(featuresets):
        featureset = featuresets[0].link.featuresets["s1-race-a"]
        _hub_answers(featureset, {"switch": 0, "dimLevel": 40, "rgbColor": 0xFF0000, "uiIOMap": 257})
        await read_mappings(featuresets)

    monkeypatch.setattr(light_module, "_async_read_unknown_mappings", hub_answers_during_read)

    entry = await _setup(hass)
    await hass.async_block_till_done()

    light = next(
        e for e in _entities(hass, entry)
        if e.__class__.__name__ == "LWRF2Light" and e._featureset_id == "s1-race-a"
    )
    off_led = next(
        e for e in _entities(hass, entry)
        if e.__class__.__name__ == "LWRF2LED" and e.unique_id.endswith("_offLed")
        and "s1-race-a" in [fs.featureset_id for fs in e._featuresets]
    )

    assert hass.states.get(light.entity_id).state == "off"
    off_led_state = hass.states.get(off_led.entity_id)
    assert off_led_state.state == "on"
    assert tuple(off_led_state.attributes["rgb_color"]) == (255, 0, 0)
