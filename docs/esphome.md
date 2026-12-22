# ESPHome setup and hardware

[Back to overview](../README.md)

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

- [JLCPCB interface design](../JLCPCB/Hardware.md) by [fonske](https://github.com/fonske).
- [Universal Air Conditioning Controller ESP32-S3 setup](../UniversalAircoController/README.md).
- [Ready-made ESP32-S3 controller at TinyTronics](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/universal-air-conditioning-controller-esp32-s3).

Choose the configuration for your actual hardware and board. The example uses
ESP8266 D1 mini pin assignments.

## 2. Install or update ESPHome

### Recommended configuration for modern MHI units

1. Open ESPHome Device Builder. For an existing device, back up its current YAML.
2. Copy the complete [native-climate.yaml](../examples/native-climate.yaml) example.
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

4. Confirm the external component comes from this fork and beta tag:

   ```yaml
   external_components:
     - source: github://danielwiege/MHI-AC-Ctrl-ESPHome@v0.1.0-beta.1
       components: [MhiAcCtrl]
       refresh: 0s
   ```

   The example pins the first beta release for repeatable builds.
   For active development, use `@codex/native-climate-controls` instead.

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
and original device name. If migrating from the timeout branch, the beta
already includes its communication recovery changes. There is no need to apply
the older branch a second time.

`fan_speed`, `vanes_3d_auto` and `vanes_3d_auto_enabled` are redundant with
the native fan and preset support in the new 33-byte configuration. The example
omits them. Update automations referencing the removed entities as necessary.

### Other examples

| Example | Use case |
| --- | --- |
| [native-climate.yaml](../examples/native-climate.yaml) | Recommended: full sensor set, 3D Auto preset and native HA integration |
| [simple.yaml](../examples/simple.yaml) | Basic control |
| [full.yaml](../examples/full.yaml) | Full upstream sensor set |
| [external_sensor.yaml](../examples/external_sensor.yaml) | External room-temperature sensor |
| [simple-energy-measurement.yaml](../examples/simple-energy-measurement.yaml) | Estimated power/energy using a configured voltage |

The last four are inherited examples. When adapting them, use the external
component URL from the recommended configuration and update any deprecated ESPHome configuration
syntax for your installed ESPHome version. The native-climate example is the
preferred starting point for this project.

## 5. Optional configuration

### External room temperature

The firmware can use a separate temperature sensor via ESPHome's
`climate.mhi.set_external_room_temperature` action. The provided native example
exposes the corresponding API action and sets `room_temp_timeout: 60` (seconds).
If updates stop, the indoor unit's own temperature sensor is used again.
See [external_sensor.yaml](../examples/external_sensor.yaml).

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

The current firmware includes the changes from
[`codex/mhi-communication-timeout`](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/tree/codex/mhi-communication-timeout).

| Condition | Firmware response |
| --- | --- |
| Communication loop errors | Track consecutive errors and reset cached bus values on the first failure |
| Persistent error | Report a component warning after 5 seconds |
| Continued failure | Attempt bus recovery after 30 seconds; rate-limit repeat attempts to 30 seconds |
| Successful communication resumes | Clear warning and error counters |

The external room-temperature timeout is independent of the bus recovery timer.

## Firmware troubleshooting

- Persistent `mhi_ac_ctrl_core.loop error: -2`: check the connection, pins and protocol. Legacy devices may require frame size 20 (without horizontal vane control or 3D Auto).
- For old YAML configurations, start with the current example and copy your existing settings. See [upstream migration issue #100](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/100) and [slow-component warnings #61](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/61).
- [Hardware setup walkthrough (Dutch)](https://www.twoenter.nl/blog/smarthome/mitsubishi-airco-voorzien-van-wifi-besturing/).
