# Lightwave Smart for Home Assistant

Control your [Lightwave](https://lightwaverf.com) smart home in Home Assistant through a [Link Plus](https://lightwaverf.com/collections/all/products/link-plus) hub, including both **Smart Series (Gen 2)** and **Connect Series (Gen 1)** devices paired to that hub.

[![GitHub Release](https://img.shields.io/github/v/release/LightwaveSmartHome/homeassistant-lightwave-smart?style=flat-square)](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/releases)
[![GitHub Beta](https://img.shields.io/github/v/release/LightwaveSmartHome/homeassistant-lightwave-smart?include_prereleases&filter=*beta*&sort=semver&style=flat-square&label=beta)](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/releases)

## Requirements

- Home Assistant 2025.8 or newer.
- A **Lightwave Link Plus (Gen 2)** hub (`L2`). Smart Series (Gen 2) and Connect Series (Gen 1) devices paired to it are both controlled.
- A Lightwave account, with your devices set up in the Lightwave app.
- An internet connection. Home Assistant talks to your devices through the Lightwave cloud service, not directly to the hub on your network.

The older Connect Series hubs (*Lightwave Link / WiFi Link*, `LW930` / `LW500`) are not supported. For those, use Home Assistant's built-in [`lightwave`](https://www.home-assistant.io/integrations/lightwave/) integration.

**Coming from Lightwave2?** Lightwave Smart replaces the archived Lightwave2 integration. Read [Moving from Lightwave2](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/docs/migrating-from-lightwave2.md) before installing, so your entity IDs and Energy history carry over.

## Highlights

- **Your whole Lightwave setup:** Lights, sockets, relays, heating (thermostats, TRVs, heating switches), blinds, wirefree switches, and sensors, for both Smart Series and Connect Series devices on your Link Plus.
- **Multi-press and hold button events:** Run any automation or scene from single, double, triple, quad, five-times, or long presses on Smart Series dimmers, sockets, and wirefree switches. [Ready-made blueprints](#automation-blueprints) import in one click.
- **Energy dashboard ready:** Power (`W`) and energy (`Wh`) sensors on Smart Series dimmers, sockets, energy monitors, and other devices that report energy can be added to the Home Assistant Energy dashboard.
- **Works alongside HomeKit:** Already using the Link Plus with Apple Home or HomeKit Device? Hide the duplicates and keep the extras: button events, energy, LEDs, locks, and firmware updates. See [Using alongside HomeKit](#using-alongside-homekit).
- **Indicator LED colours:** Set the standby LED colour on Smart Series switches and sockets, and separate on and standby colours for each gang of an MK4 dimmer.
- **Firmware updates and connection health:** View release notes and install Smart Series firmware updates from Home Assistant, and see when a device or the hub loses its connection.
- **Account Linking sign-in:** Sign in on Lightwave in your browser. Your password is never entered or stored in Home Assistant.

## Supported hardware

| [<img src="https://assets.lightwaverf.com/home-assistant/readme/hub-l2.png" width="115" alt="Link Plus Hub">](https://lightwaverf.com/collections/all/products/link-plus) | [<img src="https://assets.lightwaverf.com/home-assistant/readme/dimmer-stainless.png" width="115" alt="Smart Dimmer">](https://lightwaverf.com/collections/smart-lighting) | [<img src="https://assets.lightwaverf.com/home-assistant/readme/dimmer-antique-brass.png" width="115" alt="Avalon & Bespoke Finishes">](https://lightwaverf.com/collections/the-avalon-collection) | [<img src="https://assets.lightwaverf.com/home-assistant/readme/socket-l42.png" width="115" alt="Smart Socket">](https://lightwaverf.com/collections/smart-sockets) | [<img src="https://assets.lightwaverf.com/home-assistant/readme/heating-lp92.png" width="115" alt="Smart Heating">](https://lightwaverf.com/collections/smart-heating) | [<img src="https://assets.lightwaverf.com/home-assistant/readme/relay-l83.png" width="115" alt="Relays & LED Drivers">](https://lightwaverf.com/collections/relays-and-led-drivers) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **[Link Plus Hub](https://lightwaverf.com/collections/all/products/link-plus)** | **[Smart Dimmers](https://lightwaverf.com/collections/smart-lighting)** | **[Avalon & Bespoke](https://lightwaverf.com/pages/bespoke-finishes)** | **[Smart Sockets](https://lightwaverf.com/collections/smart-sockets)** | **[Smart Heating](https://lightwaverf.com/collections/smart-heating)** | **[Relays & Drivers](https://lightwaverf.com/collections/relays-and-led-drivers)** |

*Works with the standard White and Stainless Steel finishes, [The Avalon Collection](https://lightwaverf.com/collections/the-avalon-collection) (Antique Brass, Brushed Brass, Matte Black, Mirror Chrome), and [Paint Match / Bespoke finishes](https://lightwaverf.com/pages/bespoke-finishes).*

| Category | Supported devices (via Link Plus hub) | Home Assistant entities |
| --- | --- | --- |
| **Lighting** | Smart Series and Connect Series dimmers; Smart LED strip drivers (`L84V24`) | `light` (brightness; RGB/RGBW/CCT and a `select` for Function on `L84V24`), `sensor` (power and energy on Smart Series), indicator LED lights, `lock` (button lock), `event` (button presses), `update` (firmware) |
| **Sockets and relays** | Smart Series and Connect Series wall sockets, plug-in sockets, and in-line relays | `switch`, `sensor` (power, energy, current, voltage on supported Smart Series models), `binary_sensor` (`Socket In Use`), `Off LED` light, `lock` (button lock), `event` (button presses), `update` (firmware) |
| **Heating** | Smart Thermostats, Smart Heating Switches, and Smart TRVs | `climate` (target and current temperature, HVAC mode and action, humidity where supported, TRV valve presets `Auto` and `20%–100%`), `sensor` (temperature, humidity, valve level, battery), `binary_sensor` (`Call for Heat`) |
| **Blinds and covers** | Three-way relays driving motorised blinds and curtains | `cover` (open, close, stop, and opening/closing state; no position) |
| **Wirefree and sensors** | Wirefree Scene Selectors, window/door sensors, motion sensors, energy monitors | `event` (button presses), `binary_sensor` (`Window Position`, `Movement`, `DigitalInput`), `sensor` (power, energy, illuminance, battery, signal strength) |
| **Hub** | Link Plus (`L2`), discovered on your network once the integration is installed | Hub device, `Cloud Link` sensor, `Dawn Time` and `Dusk Time`, `Firmware` update |

### In Home Assistant

<p>
  <img src="https://assets.lightwaverf.com/home-assistant/readme/ha-device-dimmer.png" width="760" alt="Lightwave Smart MK4 Dimmer in Home Assistant">
</p>

*A Smart Dimmer (`L22MK4`) gang showing power (`W`) and energy (`Wh`), button events (`Down.Short.1`), the button `Lock`, and the `On` / `Off LED Indicator` lights.*

<details>
<summary><strong>More device views (Smart Socket, Smart Relay blind controls)</strong></summary>
<br>
<p><strong>Smart Socket (<code>L42</code>): the <code>Firmware</code> update and <code>Connectivity</code> sensor, with a connected device for each outlet:</strong></p>
<p>
  <img src="https://assets.lightwaverf.com/home-assistant/readme/ha-device-socket.png" width="760" alt="Lightwave Smart Socket L42 in Home Assistant">
</p>
<p><strong>One outlet of that socket: the switch, power and energy, button events, the button lock, and the <code>Off LED</code> shared by both outlets:</strong></p>
<p>
  <img src="https://assets.lightwaverf.com/home-assistant/readme/ha-device-socket-outlet.png" width="760" alt="One outlet of a Lightwave Smart Socket L42 in Home Assistant">
</p>
<p><strong>Smart Relay (<code>L82</code>): Open / Stop / Close cover controls, button events, the button lock, and its <code>Off LED</code>:</strong></p>
<p>
  <img src="https://assets.lightwaverf.com/home-assistant/readme/ha-device-relay.png" width="760" alt="Lightwave Smart Relay L82 in Home Assistant">
</p>
</details>

<!-- ha-marketplace:exclude-start -->
## Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=LightwaveSmartHome&repository=homeassistant-lightwave-smart&category=integration)

### Home Assistant 2026.11 or newer (Marketplace)

Open **Settings > Marketplace**, search for **Lightwave Smart**, and select **Install**. Setup opens when installation finishes.

If you already installed Lightwave Smart through HACS, leave it in place. Home Assistant moves it to the Marketplace when it starts after the update, and your devices stay.

If it does not appear in search, select **Add from link** in the upper-right of the Marketplace and enter `https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart`. Adding from a link needs a GitHub account connected in the Marketplace.

### Home Assistant 2026.10 or older (HACS)

Install [HACS](https://www.hacs.xyz/), then search HACS for **Lightwave Smart**.

It can also be added in HACS as a custom repository. Use `https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart` and set the category to **Integration**:

<img src="https://assets.lightwaverf.com/home-assistant/readme/hacs-repository.png" width="400" alt="HACS custom repository">

### Manual

Copy `custom_components/lightwave_smart` to `<ha_config_dir>/custom_components/lightwave_smart`, so that `<ha_config_dir>/custom_components/lightwave_smart/__init__.py` and the rest of the integration files are there. Then restart Home Assistant.

The latest release is at <https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/releases/latest>. With a manual install, check this repository for updates yourself.

<!-- ha-marketplace:exclude-end -->

## Configuration

Once installed, Home Assistant discovers your Link Plus hub on your network and offers it under **Settings > Devices & services**. Select **Add** on it, then choose **Account Linking** (recommended) and sign in on Lightwave in your browser.

If the hub is not discovered, add the integration yourself:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=lightwave_smart)

1. Go to **Settings > Devices & services** and select **Add integration**.
2. Search for **Lightwave Smart**.
3. Choose **Account Linking** (recommended) and sign in on Lightwave in your browser.

At first only the hub may show, because the other entities are created in the background. Your devices appear within a few seconds.

All devices on that Lightwave account are added. Add the integration again to set up another Lightwave account.

### Sign-in methods

- **Account Linking (recommended):** Signs in on Lightwave in your browser. Your password is never entered or stored in Home Assistant. Needs Home Assistant's `cloud` integration, which is part of `default_config:`. A Nabu Casa subscription is not needed.
- **Refresh Token:** Uses your Lightwave email and password once to get a token, and does not store the password. Use this if your configuration does not load `cloud`.
- **Password Authentication:** Stores your email and password.

On Refresh Token and Password Authentication, **Instance name** is optional. If you leave it blank, your email address is used.

### Adding devices later

When you pair a new device in the Lightwave app, reload the integration (**Settings > Devices & services > Lightwave Smart > three-dot menu > Reload**) or restart Home Assistant.

### Using alongside HomeKit

The integration options (**Settings > Devices & services > Lightwave Smart > Configure**) include **Hide entities from HomeKit**.

- **Alongside the HomeKit Device integration:** You can pair the Link Plus to Home Assistant's built-in HomeKit Device integration for local switching and dimming, and run Lightwave Smart next to it with this option on. Smart Series switches and lights are hidden, and so are window, motion, socket-in-use, and call-for-heat sensors, because HomeKit Device already provides them. Button events, firmware updates, connectivity sensors, digital inputs, thermostats, covers, locks, power and energy sensors, indicator LEDs, and Cloud Link stay visible. Connect Series switches and lights stay visible.
- **With the HomeKit Bridge:** Hidden entities are not exported by Home Assistant's HomeKit Bridge, so a Link Plus already paired to Apple Home does not show its lights and switches twice.

Hidden entities can still be viewed, or unhidden one at a time, on the device page.

## Updates

The Marketplace and HACS install the latest stable release. Beta versions are pre-releases. To receive those, turn on **Pre-release** for this repository. In the Marketplace that switch is on this repository's device under **Settings > Devices & services > Marketplace**. After an update, restart Home Assistant. The Marketplace raises a repair that can restart it for you.

An update keeps your existing setup. Do not add the integration again after updating. If the existing entry needs you to sign in, it shows **Reauthenticate** on that entry. If Home Assistant offers to set up a Link Plus that is already set up, ignore it.

If the same Lightwave account was added a second time, the newer entry is not started. A repair names both entries and can remove the newer one. The repair also appears if you disabled the newer entry. The original entry, its devices, and their history stay.

## Automation blueprints

Import any of these in one click. The button blueprints need Smart sockets, dimmers, or wirefrees on **firmware 5 or newer**; see [UI Button Events](#ui-button-events) for the press names.

### Double press runs a scene

Turn on a scene from a double press, or any other press or hold, on a Smart Switch or Smart Switch Pair.

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FLightwaveSmartHome%2Fhomeassistant-lightwave-smart%2Fblob%2Fmaster%2Fblueprints%2Fautomation%2Flightwave_smart%2Fbutton_press_scene.yaml)

[View blueprint](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/blueprints/automation/lightwave_smart/button_press_scene.yaml)

### Long press sets a brightness

Set a light to a brightness you choose when a button is held. If the button is mapped to a dimmer gang's output, that gang dims while the button is held, then the blueprint sets your brightness once the hold event arrives.

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FLightwaveSmartHome%2Fhomeassistant-lightwave-smart%2Fblob%2Fmaster%2Fblueprints%2Fautomation%2Flightwave_smart%2Flong_press_brightness.yaml)

[View blueprint](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/blueprints/automation/lightwave_smart/long_press_brightness.yaml)

### Sockets on for a season

Turn sockets on at sunset and off at a time you choose, only between two dates each year (for example 1 December to 6 January). An optional morning period runs 07:00 to 09:00 unless you change it. A Smart socket's energy sensor on the Energy dashboard shows what the lights cost.

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FLightwaveSmartHome%2Fhomeassistant-lightwave-smart%2Fblob%2Fmaster%2Fblueprints%2Fautomation%2Flightwave_smart%2Fseasonal_sockets.yaml)

[View blueprint](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/blueprints/automation/lightwave_smart/seasonal_sockets.yaml)

## Devices and entities

### Lights and LED strip drivers

Smart LED strip drivers (`L84V24`) follow the function set in the Lightwave app, and the **Function** select on the light changes it:

- `White`: brightness only
- `RGB` and `RGB with White`: hue, saturation, and brightness
- `Warm White Cool White`: colour temperature (`2000K` to `9800K`) and brightness

A custom output assignment is kept when it still matches the new function.

On Smart Series lights, `lightwave_smart.set_brightness` sets the brightness (`0–255`) without turning the light on.

### Blinds

Blinds open, close, and stop. They show as opening or closing while the relay is moving. They do not report a position or whether they are closed.

### Sensors

Power (`Current Consumption`) and energy (`Total Consumption`) appear with each gang or outlet that reports them, including on sockets and dimmers. Thermostats and TRVs have a `Temperature` sensor, plus `Humidity`, `Valve Level`, and `Call for Heat` when the device reports them. `Signal Strength`, `Voltage`, and the hub's `Last Event Received` start disabled; enable them on the device page if you want them.

Every feature a device reports is also a read-only `lwrf_*` attribute on the entity, including features that have their own entity.

### Status LEDs and button locks

The button lock is a `lock` entity on the device.

Each device has one `Off LED` light, shared across its gangs. On MK1 to MK3 devices its colour applies to the whole plate. MK4 dimmers instead have an `On LED Indicator` and an `Off LED Indicator` on each gang, for a separate colour per gang.

A gang whose buttons are de-mapped from its output (for example, set to control smart bulbs in the Lightwave app) also gets an `LED Indicator` light. Use it to show the state of whatever that gang controls.

- When you map or de-map a gang, the integration reloads itself to add or remove the LED Indicator.
- The device keeps this colour in memory only, so a power cut clears it. Home Assistant writes the last colour again when the device reconnects and after a restart, but it cannot confirm the colour shown, so the entity has an assumed state.
- A button press briefly shows the press colour (green, red, or blue) over it.
- If Auto LED Off is on for the device, the LED may be switched off.

### Firmware and connectivity

Smart Series devices have a firmware update entity that shows release notes and can install the update.

Each Smart Series device other than the hub also has one **Connectivity** sensor, covering all its gangs because they share one radio. It is on while the hub can reach the device and off when the hub reports it disconnected. It is unavailable when that status is not known, when Home Assistant cannot reach the Lightwave service, or when the hub's own connection to the service has been down long enough that the last status is no longer trusted. Connect Series devices do not have this sensor.

Each hub has a **Cloud Link** sensor. It is on while Home Assistant can hear the Lightwave service and the hub's own connection to the service is up. A brief drop in the hub's connection does not turn it off. Home Assistant raises a repair when its own connection is still down two minutes after it drops, and removes it when the connection is back. The repair is not raised when only the hub's connection drops.

### Areas

A device that Home Assistant is creating for the first time is suggested for the Lightwave room it belongs to. A device that is already set up keeps its area, including when that area is empty.

## Button events (device firmware 5 or newer)

### UI Button Events

Button presses are `event` entities, separate from the switch or light turning on.

- **Sockets** (a `Smart Switch`, for example an `L42`): `Short.1` to `Short.5`, `Long`, and `Long-Release`. A single press is `Short.1`, a double press is `Short.2`.
- **Dimmers and wirefrees** (a `Smart Switch Pair`): the same names with `Up.` or `Down.` in front. Pressing the down button twice is `Down.Short.2`; holding the up button is `Up.Long`.

The automation editor lists these event types. For example, a gang of an `L42` named "Lounge Xmas" has an event entity named "Lounge Xmas Smart Switch". Trigger on it with Event type `Short.2` to run any action on a double press:

<img src="https://assets.lightwaverf.com/home-assistant/readme/ui-button-events.png" width="400" alt="UI Button Events">

The older `lightwave_smart.click` events are still fired for existing automations, but they are deprecated. Their codes are in [Deprecated events and services](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/docs/deprecated.md).

## Service calls

- `lightwave_smart.set_brightness`: Set the brightness (`0–255`) of a Smart Series light without changing whether it is on.
- `lightwave_smart.reset_enabled_status_to_defaults`: Reset every Lightwave Smart device and entity back to its default enabled or disabled state.

`lightwave_smart.reconnect` and `lightwave_smart.update_states` are deprecated and should no longer be needed; see [Deprecated events and services](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/docs/deprecated.md).

## Troubleshooting

- **Only the hub appears after setup:** Wait a few seconds; devices are created in the background. If some are still missing, reload the integration.
- **A new device does not appear:** Reload the integration from its three-dot menu, or restart Home Assistant.
- **Devices are unavailable:** Check the hub's **Cloud Link** sensor and the device's **Connectivity** sensor. Control goes through the Lightwave service, so an internet outage makes devices unavailable.
- **The entry asks you to sign in:** Select **Reauthenticate** on the existing entry. Do not add the integration again.

### Reporting a problem

When you open an issue, please include:

1. **Diagnostics:** **Settings > Devices & services > Lightwave Smart > three-dot menu > Download diagnostics**.
2. **Debug logs:** On the same menu, select **Enable debug logging**, reproduce the problem, then select **Disable debug logging** to download the log. Or add this to `configuration.yaml` and restart:

   ```yaml
   logger:
     logs:
       custom_components.lightwave_smart: debug
       lightwave_smart: debug
   ```

## Moving from Lightwave2

Lightwave Smart uses a different domain and unique IDs from the archived [Lightwave2 integration](https://github.com/bigbadblunt/homeassistant-lightwave2). **Remove Lightwave2 before adding Lightwave Smart** to keep clean entity IDs without `_2` suffixes and continue your existing history. [Moving from Lightwave2](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/blob/master/docs/migrating-from-lightwave2.md) covers the recommended order, what changes, and what you gain.

## Help and contributing

- **Questions and ideas:** [GitHub Discussions](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/discussions).
- **Bugs:** Check the [open issues](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart/issues?q=is%3Aopen+is%3Aissue) and add to an existing one, or open a new issue. See [Reporting a problem](#reporting-a-problem) for what to include.
- **Pull requests:** Code, blueprints, and documentation improvements are all welcome.
- **Maintainers:** If you would like to help maintain this project (reviewing pull requests, keeping an eye on discussions and issues), open a discussion or message a current maintainer.

If this integration is useful, a [star on GitHub](https://github.com/LightwaveSmartHome/homeassistant-lightwave-smart) helps other Lightwave owners find it.

## Credits

- Bryan Blunt, for the original [homeassistant-lightwave2](https://github.com/bigbadblunt/homeassistant-lightwave2) integration.
- Warren Ashcroft, for [LightwaveRF-LinkPlus](https://github.com/washcroft/LightwaveRF-LinkPlus), used as the original base.
