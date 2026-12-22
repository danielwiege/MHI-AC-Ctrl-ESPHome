# MHI Climate for Home Assistant

[Back to overview](../README.md)

Beta release. Requires Home Assistant Core 2026.7.0 or later.
For MHI units using a 33-byte frame and the ESPHome configuration in
[`examples/native-climate.yaml`](../examples/native-climate.yaml).

## What the integration provides

| Native climate function | Source |
| --- | --- |
| Target/current temperature and HVAC mode | ESPHome Climate |
| Fan mode | ESPHome Climate |
| Preset (3D Auto / None) | ESPHome Climate |
| Swing mode / vertical vane | ESPHome Fan Control Up Down |
| Horizontal swing mode / horizontal vane | ESPHome Fan Control Left Right |

The integration is a local Home Assistant helper that registers a new climate
entity on the existing ESPHome device. The two swing attributes expose all five
vertical and eight horizontal vane positions using native Home Assistant
selection menus. Home Assistant translates the menu labels, which may vary
depending on the configured language and version. No custom card or frontend
patch is required.

## 1. Prepare ESPHome

Each air conditioner must retain its ESPHome climate entity and both vane
selectors. **Do not** remove or disable these selectors or set `internal: true`.
The integration relies on their Home Assistant states and services.

```yaml
external_components:
  - source: github://danielwiege/MHI-AC-Ctrl-ESPHome@v0.1.0-beta.1
    components: [MhiAcCtrl]
    refresh: 0s

select:
  - platform: MhiAcCtrl
    vertical_vanes:
      name: Fan Control Up Down
    horizontal_vanes:
      name: Fan Control Left Right
```

The separate fan-speed selector, 3D Auto switch and 3D Auto binary sensor are
redundant with the native fan mode and preset in this firmware. All other
sensors, including defrost, power, energy and diagnostics, remain unchanged.

Before setting up the integration in Home Assistant, verify that:

- The existing climate entity includes `3D Auto` in its `preset_modes` attribute.
- Both vane selectors are available and report their complete option lists, even
  when the air conditioner is switched off.
- All three entities belong to the same ESPHome device.

## 2. Install the integration

### Marketplace / HACS (recommended)

[![Open in Home Assistant Marketplace / HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=danielwiege&repository=MHI-AC-Ctrl-ESPHome&category=integration)

1. Click the button, confirm adding the repository and select **Download**.
2. Restart Home Assistant Core.

Alternatively, add `https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome` as a
custom repository in the **Integration** category. The default branch
(`master`) contains the integration. A tagged [beta release](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/releases/tag/v0.1.0-beta.1)
is also available if you enable pre-releases.

If initial repository validation previously failed, retry adding the repository.
If it is already listed but invalid, remove and re-add the repository before
downloading. Do not remove any installed integration or configured devices
merely to refresh the repository listing.

### Manual installation

1. Download the [beta release ZIP](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/archive/refs/tags/v0.1.0-beta.1.zip).
2. Extract `custom_components/mhi_climate` to `/config/custom_components/mhi_climate`.
   Confirm that `manifest.json` is directly inside that folder.
3. Restart Home Assistant Core.

For manual updates, replace the integration directory with the corresponding
directory from a newer release and restart Home Assistant. No additional Python
packages are required.

## 3. Configure each air conditioner

1. Open **Settings → Devices & services → Add integration**.
2. Search for **MHI Climate**.
3. Select an existing ESPHome device, for example "Hallway air conditioner".
4. Enter a climate entity name, for example "MHI Air Conditioner". The existing
   physical device and its area assignment are retained.
5. Keep **Hide the three original control entities** enabled.
6. Save. Repeat these steps for each additional air conditioner.

The integration uses persistent registry IDs rather than hard-coded entity IDs.
Device detection checks the vane options and 3D Auto support. Each air
conditioner can only be added once.

## 4. Verify the result

Open the original ESPHome device. Its **Controls** section should now contain one
visible climate entity. The three source entities remain enabled but are hidden
in the entity registry. Since the Home Assistant device page can still display
hidden entities, the three original control entities are also grouped under
Configuration. They may appear there with the "Hidden" label, but they no
longer appear under Controls. All sensor and diagnostic entities remain
unchanged.

| Vertical vane | Horizontal vane |
| --- | --- |
| Up | Left |
| Up/Center | Left/Center |
| Center/Down | Center |
| Down | Center/Right |
| Swing | Right |
| | Wide |
| | Spot |
| | Swing |

### Acceptance test on the device

1. Open the native climate dialog. Temperature, HVAC mode, fan mode, preset and
   two independent swing menus should be visible. The previous combined swing
   selection is replaced.
2. Select a vertical position and then a horizontal position. Verify that the
   bridge command does not change the other axis.
3. Enable 3D Auto and disable it again using the None preset. If necessary,
   disable 3D Auto before selecting manual vane positions.
4. Change a setting using the physical remote control and verify that the
   reported state updates.
5. Change a setting on one air conditioner and verify that another air
   conditioner remains unchanged.
6. Check the sensor values and diagnostic entities. Existing automations can
   continue to reference the original ESPHome climate entity. New automations
   and dashboard cards may use the new climate entity.
7. If any source entity becomes unavailable, the new climate entity also
   becomes unavailable. Its state should update automatically once the sources
   are available again.

Control commands are forwarded to ESPHome without additional optimistic
state changes. Actual state feedback still depends on the ESPHome driver
and MHI communication.

## Troubleshooting

| Problem | Check |
| --- | --- |
| Marketplace reports no installable content | Retry adding the custom repository. The default branch must contain `hacs.json` and `custom_components/mhi_climate/manifest.json`. |
| MHI Climate is not listed | Check the manifest path, Home Assistant version and restart. |
| Setup cannot find the device | Verify that the source climate has the 3D Auto preset and both vane selectors are enabled and available on the same ESPHome device. |
| Climate is unavailable | Check that the source ESPHome device and all three source entities are available. |
| Only one swing menu is shown | Open the new MHI Climate entity, not the original ESPHome entity. |
| Automation references a removed Fan Speed or 3D Auto entity | Use `climate.set_fan_mode` or `climate.set_preset_mode` instead. |

## Rollback

Remove or unload the MHI Climate configuration under Devices & services before
deleting the integration directory. The source entities hidden by the
integration become visible again and their original grouping is restored.
Entities already hidden by the user remain hidden. ESPHome remains installed,
and the original entity IDs are retained. If the integration was deleted
outside Home Assistant, the source entities can be unhidden manually using
their entity settings.

## Development and testing

```sh
python -m unittest discover -s tests -v
```

When Home Assistant is not installed, the unit tests use minimal test doubles.
The GitHub Actions matrix uses actual Home Assistant packages 2026.7.0 and
2026.12.0 with Python 3.14, together with simulated states and services.
This does not replace end-to-end testing on a running Home Assistant
installation with MHI hardware.
