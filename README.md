# MHI AC Control for ESPHome & Home Assistant

Local control of **Mitsubishi Heavy Industries (MHI) air conditioners** with ESPHome. The optional MHI Climate integration brings all controls into a single Home Assistant climate entity.

[![Release](https://img.shields.io/github/v/release/danielwiege/MHI-AC-Ctrl-ESPHome?include_prereleases)](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/releases)
[![Tests](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/actions/workflows/ha-integration-tests.yaml/badge.svg)](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/actions/workflows/ha-integration-tests.yaml)

> **Beta:** Automated tests pass; live Home Assistant and hardware testing are still pending.

## Quick start

**Requirements:** compatible MHI interface, ESPHome 2026.7.4+, Home Assistant 2026.7.0+ (for MHI Climate), and a 33-byte frame for full vane control and 3D Auto.

### 1. Set up ESPHome

- Copy the [complete ESPHome configuration](examples/native-climate.yaml).
- Adjust the device name, secrets, board and pins for your hardware.
- Validate and install the firmware. Add the ESPHome device to Home Assistant if not already connected.

Already using ESPHome? Back up your YAML and compare it with the example. Keep the two vane selectors enabled and retain your sensors.

[Hardware, ESPHome options and migration guide →](docs/esphome.md)

### 2. Add MHI Climate to Home Assistant (optional)

[![Open in Home Assistant Marketplace / HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=danielwiege&repository=MHI-AC-Ctrl-ESPHome&category=integration)

1. Click the button, confirm the repository and download the integration.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → MHI Climate**.
4. Select your ESPHome air conditioner. Keep **Hide the three original control entities** enabled.
5. Repeat for each additional air conditioner.

[Manual installation, troubleshooting and rollback →](docs/home-assistant.md)

## Features

| Climate controls | Additional features |
| --- | --- |
| Operating mode and target temperature | Multiple air conditioners |
| Fan speed | Existing sensors and diagnostics retained |
| Vertical vane position | External room temperature |
| Horizontal vane position | Communication timeout and automatic bus recovery |
| 3D Auto preset | No MQTT or custom dashboard card required |

The Home Assistant integration hides redundant source controls without disabling them. ESPHome can also be used independently.

## Documentation

| Guide | Contents |
| --- | --- |
| [ESPHome](docs/esphome.md) | Hardware, YAML examples, migration and advanced settings |
| [Home Assistant](docs/home-assistant.md) | Installation, controls, testing and troubleshooting |
| [Upstream changelog](docs/upstream-changelog.md) | Original project history |

## Credits

Built on [absalom-muc/MHI-AC-Ctrl](https://github.com/absalom-muc/MHI-AC-Ctrl) (original protocol) and [ginkage/MHI-AC-Ctrl-ESPHome](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome) (ESPHome port). Thanks to [RobertJansen1](https://github.com/RobertJansen1), [fonske](https://github.com/fonske), [hberntsen](https://github.com/hberntsen/mhi-ac-ctrl-esp32-c3), [XMaarten](https://github.com/XMaarten) and all [upstream contributors](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/graphs/contributors).

This fork adds communication recovery and the optional MHI Climate integration. Powered by [ESPHome](https://esphome.io/) and [Home Assistant](https://www.home-assistant.io/).

Support the original developers: [ginkage (Buy Me a Coffee)](https://www.buymeacoffee.com/ginkage) · [RobertJansen1 (PayPal)](https://www.paypal.com/donate/?hosted_button_id=TL3SFZ4P6ZDHN).

MIT — [LICENSE](LICENSE).
