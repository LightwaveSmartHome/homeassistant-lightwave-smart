# Deprecated events and services

These still work so that existing automations keep running, but they will be removed in a future release. New automations should use the replacements below.

## `lightwave_smart.click` events

Use the device's button event entity instead; see [UI Button Events](../README.md#ui-button-events).

Devices fire a `lightwave_smart.click` event when a button is pressed. The event's `code` is the type of press:

| Code | Hex | Meaning |
| --- | --- | --- |
| 257 | 101 | Up button single press |
| 258 | 102 | Up button double press |
| 259 | 103 | Up button triple press |
| 260 | 104 | Up button quad press |
| 261+ | | Up button pressed 5 or more times |
| 512 | 200 | Up button press and hold |
| 768 | 300 | Up button release after long press |
| 4353 | 1101 | Down button single press |
| 4354 | 1102 | Down button double press |
| 4355 | 1103 | Down button triple press |
| 4356 | 1104 | Down button quad press |
| 4357+ | | Down button pressed 5 or more times |
| 4608 | 1200 | Down button press and hold |
| 4864 | 1300 | Down button release after long press |

Sockets send the "Up button" codes.

The button event types map to these codes as follows: `Short.1` to `Short.5` are single to five presses, `Long` is press and hold, and `Long-Release` is the release after a long press. On a dimmer or wirefree, `Up.` events use the Up codes and `Down.` events use the Down codes.

## Services

Connection and state handling no longer need these. If you still find you need them, please [open an issue](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/issues).

- `lightwave_smart.reconnect`: Force a reconnect to the Lightwave service.
- `lightwave_smart.update_states`: Force a read of all device states.
