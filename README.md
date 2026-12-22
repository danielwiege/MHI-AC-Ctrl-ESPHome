# MHI AC Control for ESPHome & Home Assistant

Local control of **Mitsubishi Heavy Industries (MHI) air conditioners** with
ESPHome and Home Assistant (HA).

This fork adds communication timeout/recovery handling and an optional Home
Assistant integration that combines the complete air conditioner into a native
`climate` entity, including independent horizontal and vertical vane positions.

**Development branch:** `codex/native-climate-controls`  
**ESPHome example:** [native-climate.yaml](examples/native-climate.yaml)  
**Home Assistant setup:** [Installation guide (Deutsch)](docs/home-assistant.md)

## What is included?

| Feature | ESPHome only | With MHI Climate in HA |
| --- | :---: | :---: |
| On/off, operating mode, current/target temperature | Yes | Yes |
| Fan speed (Auto, Quiet, Low, Medium, High) | Yes | Yes |
| 3D Auto as climate preset (33-byte frame) | Yes | Yes |
| Independent vertical and horizontal vane positions | Separate selects | Two native climate controls |
| Operating, diagnostic and energy sensors | Yes | Yes |
| Optional external room temperature | Yes | Yes |
| Communication timeout and automatic bus recovery | Yes | Yes |
| Multiple air conditioners | Yes | Yes |

The HA integration uses the existing ESPHome connection. No custom dashboard
card, additional network service, MQTT broker or modification of HA Core or
ESPHome Core is required.

```mermaid
flowchart LR
    AC[MHI air conditioner] <--> ESP[ESPHome MhiAcCtrl]
    ESP <--> C[Climate + vane selects]
    C <--> H[MHI Climate integration]
    H <--> U[Native HA climate dialog]
    ESP --> S[Existing sensors and diagnostics]
```

## 1. Check compatibility and hardware

The project targets Mitsubishi Heavy Industries units, including many models
compatible with the WF-RAC Wi-Fi module. Verify the protocol and hardware
compatibility of your specific indoor unit.

| Requirement | Details |
| --- | --- |
| ESP controller | A compatible MHI interface, e.g. ESP8266 D1 mini or supported ESP32 controller |
| ESPHome | 2026.7.4 or newer for the provided native-preset example |
| Home Assistant | Core 2026.7.0 or newer for the optional MHI Climate integration |
| Frame size | 33 for full vane control and 3D Auto; 20 for older units |

Available hardware documentation:

- [JLCPCB interface design](JLCPCB/Hardware.md) by [fonske](https://github.com/fonske).
- [Universal Air Conditioning Controller ESP32-S3 setup](UniversalAircoController/README.md).
- [Ready-made ESP32-S3 controller at TinyTronics](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/universal-air-conditioning-controller-esp32-s3).

Choose the configuration for your actual hardware and board. The example uses
ESP8266 D1 mini pin assignments.

## 2. Install or update ESPHome

### Recommended configuration for modern MHI units

1. Open ESPHome Device Builder. For an existing device, back up its current YAML.
2. Copy the complete [native-climate.yaml](examples/native-climate.yaml) example.
3. Edit the values to match your device.

   | Setting | What to provide |
   | --- | --- |
   | `device_name` | Unique ESPHome hostname per air conditioner |
   | `friendly_name` | Display name, e.g. Living room air conditioner |
   | Wi-Fi / fallback AP | Your `!secret` names |
   | API encryption key | The device's existing key, or a new key for a new device |
   | OTA password | Your existing password or password reference |
   | Board / pins | Your hardware configuration |
   | `frame_size` | 33 for the full feature set, or 20 for legacy units |

4. Confirm the external component comes from this fork and branch:

   ```yaml
   external_components:
     - source: github://danielwiege/MHI-AC-Ctrl-ESPHome@codex/native-climate-controls
       components: [MhiAcCtrl]
       refresh: 0s
   ```

   `refresh: 0s` is useful while testing the development branch. For repeatable
   production builds, pin a tested Git commit or release instead.

5. Leave the following two selectors present in the configuration, even if you
   intend to use the optional HA integration:

   ```yaml
   select:
     - platform: MhiAcCtrl
       vertical_vanes:
         name: Fan Control Up Down
       horizontal_vanes:
         name: Fan Control Left Right
   ```

6. Validate and compile in ESPHome. Install the firmware using the appropriate
   method for your controller. After updating, check the device log and wait
   for all source entities to become available in Home Assistant.

**Existing installations:** keep all required secrets, network settings, sensors
and original device name. If migrating from the timeout branch, the new branch
already includes its communication recovery changes. There is no need to apply
the older branch a second time.

`fan_speed`, `vanes_3d_auto` and `vanes_3d_auto_enabled` are redundant with
the native fan and preset support in the new 33-byte configuration. The example
omits them. Update automations referencing the removed entities as necessary.

### Other examples

| Example | Use case |
| --- | --- |
| [native-climate.yaml](examples/native-climate.yaml) | Recommended: full sensor set, 3D Auto preset and native HA integration |
| [simple.yaml](examples/simple.yaml) | Basic control |
| [full.yaml](examples/full.yaml) | Full upstream sensor set |
| [external_sensor.yaml](examples/external_sensor.yaml) | External room-temperature sensor |
| [simple-energy-measurement.yaml](examples/simple-energy-measurement.yaml) | Estimated power/energy using a configured voltage |

The last four are inherited examples. When adapting them, use the external
component URL from step 2 and update any deprecated ESPHome configuration
syntax for your installed ESPHome version. The native-climate example is the
preferred starting point for this branch.

## 3. Optional: install MHI Climate in Home Assistant

The ESPHome entities work independently. This step combines all climate
controls into one native Home Assistant climate dialog. It requires the full
33-byte configuration with both enabled vane selectors and the 3D Auto preset.

### Install the development version

1. [Download the branch ZIP](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/archive/refs/heads/codex/native-climate-controls.zip).
2. Extract `custom_components/mhi_climate` into the Home Assistant configuration
   folder at `/config/custom_components/mhi_climate`.
3. Restart Home Assistant Core.
4. Go to **Settings → Devices & services → Add integration → MHI Climate**.
5. Select the existing ESPHome device, enter the desired climate name and keep
   the option to hide the original controls enabled.
6. Repeat for each air conditioner.

### HACS installation

[![Open MHI Climate in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=danielwiege&repository=MHI-AC-Ctrl-ESPHome&category=integration)

Once the integration is available on the default branch or a suitable release:

1. Click the button above to open HACS in your Home Assistant instance.
2. Confirm adding the repository if prompted, then download the integration.
3. Restart Home Assistant Core and follow steps 4–6 above.

Alternatively, add `danielwiege/MHI-AC-Ctrl-ESPHome` manually as a custom
HACS repository in the **Integration** category.

At present the integration is on a development branch. HACS may reject the
initial repository validation because its default branch does not yet include
the integration. Use the branch ZIP method for testing now.

For screenshots-independent setup details, verification, troubleshooting and
rollback, see the [detailed Home Assistant installation guide (Deutsch)](docs/home-assistant.md).

## 4. Use the native climate dialog

Open the new Climate entity on the existing ESPHome device page, or add it to
any native thermostat/tile card.

| Control | Values |
| --- | --- |
| Mode | Off, Auto, Heat, Cool, Dry, Fan only |
| Temperature | Configured device range and step |
| Fan | Auto, Quiet, Low, Medium, High |
| Preset | None, 3D Auto |
| Vertical vane | Up, Up/Center, Center/Down, Down, Swing |
| Horizontal vane | Left, Left/Center, Center, Center/Right, Right, Wide, Spot, Swing |

The two individual Swing menus replace the original combined oscillation mode.
The source ESPHome climate entity and both vane selectors stay enabled and are
hidden/grouped under Configuration when selected during setup. Existing sensor
and diagnostic entities remain attached to the original device. Removing the
integration restores the source visibility and grouping.

## 5. Optional configuration

### External room temperature

The firmware can use a separate temperature sensor via ESPHome's
`climate.mhi.set_external_room_temperature` action. The provided native example
exposes the corresponding API action and sets `room_temp_timeout: 60` (seconds).
If updates stop, the indoor unit's own temperature sensor is used again.
See [external_sensor.yaml](examples/external_sensor.yaml).

### Lower temperature setpoints

```yaml
climate:
  - platform: MhiAcCtrl
    name: MHI Air Conditioner
    temperature_offset: true
    visual_min_temperature: 17.0
    visual:
      temperature_step:
        target_temperature: 0.5
        current_temperature: 0.1
```

The temperature-offset logic can represent lower or fractional setpoints;
actual appliance behavior depends on the unit.

### Communication recovery

The native-climate branch includes the changes from
[`codex/mhi-communication-timeout`](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/tree/codex/mhi-communication-timeout).

| Condition | Firmware response |
| --- | --- |
| Communication loop errors | Track consecutive errors and reset cached bus values on the first failure |
| Persistent error | Report a component warning after 5 seconds |
| Continued failure | Attempt bus recovery after 30 seconds; rate-limit repeat attempts to 30 seconds |
| Successful communication resumes | Clear warning and error counters |

The external room-temperature timeout is independent of the bus recovery timer.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| `mhi_ac_ctrl_core.loop error: -2` persists | Confirm pins, connection and protocol compatibility. Some older units require `frame_size: 20`, which removes 3D Auto and horizontal vane control. Use ESPHome directly for those units. |
| MHI Climate is not listed in Add integration | Check `/config/custom_components/mhi_climate/manifest.json`, HA version and restart. |
| The setup form reports missing sources | Verify that the original Climate has `3D Auto` in `preset_modes`, both selectors have full position lists, all three are enabled/available and belong to the same ESPHome device. |
| Climate is unavailable | Check that the ESPHome device and its three source entities are available; the wrapper follows their states. |
| Native climate still has only one Swing menu | Make sure you opened the new MHI Climate entity and not the original ESPHome entity. |
| Existing automation references a removed Fan Speed or 3D Auto entity | Replace that action with `climate.set_fan_mode` or `climate.set_preset_mode`. |
| Older YAML fails to compile | Start with the current example, copy settings from your backup and review the ESPHome compiler error. For very old versions, see [upstream migration issue #100](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/100). |

Upstream also documents slow-component warnings in
[issue #61](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/61). An
additional hardware setup walkthrough is available on
[TwoEnter (Dutch)](https://www.twoenter.nl/blog/smarthome/mitsubishi-airco-voorzien-van-wifi-besturing/).

## Development and testing

- [Home Assistant integration source](custom_components/mhi_climate/)
- [Unit tests](tests/)
- [Home Assistant CI](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/actions/workflows/ha-integration-tests.yaml)
- [Detailed installation and acceptance test](docs/home-assistant.md)
- [Upstream changelog](docs/upstream-changelog.md)

```bash
python -m unittest discover -s tests -v
```

The unit tests use simulated ESPHome states, entity registry entries and service
calls. CI additionally runs against Home Assistant 2026.7.0 and 2026.12.0. Test
the firmware and full UI behavior on compatible hardware before using this
development branch in production.

## Credits and acknowledgments

This repository is a fork built on the work of the original authors and
community contributors. In particular:

| Project / contributor | Contribution |
| --- | --- |
| [absalom-muc/MHI-AC-Ctrl](https://github.com/absalom-muc/MHI-AC-Ctrl) | Original MHI communication and control implementation |
| [ginkage/MHI-AC-Ctrl-ESPHome](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome) | Upstream port to ESPHome and basis for this fork |
| [hberntsen/mhi-ac-ctrl-esp32-c3](https://github.com/hberntsen/mhi-ac-ctrl-esp32-c3), [@XMaarten](https://github.com/XMaarten) | Contributions to the reusable ESPHome component structure, as credited by upstream |
| [@fonske](https://github.com/fonske) | Hardware interface design |
| [RobertJansen1](https://github.com/RobertJansen1) and the [upstream contributors](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/graphs/contributors) | Maintenance, enhancements, testing and community support |
| [ESPHome](https://esphome.io/) and [Home Assistant](https://www.home-assistant.io/) | Open-source firmware and home automation platforms |
| [danielwiege](https://github.com/danielwiege) | This fork: communication handling and the optional native Home Assistant climate integration |

Support the original developers:

[![Buy Me a Coffee — ginkage](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)](https://www.buymeacoffee.com/ginkage)
[![PayPal — RobertJansen1](https://www.paypalobjects.com/en_GB/i/btn/btn_donate_LG.gif)](https://www.paypal.com/donate/?hosted_button_id=TL3SFZ4P6ZDHN)

## License

MIT — see [LICENSE](LICENSE). Original copyright and license notices are retained.
