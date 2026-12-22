# Upstream release history

Historical changelog inherited from [ginkage/MHI-AC-Ctrl-ESPHome](https://github.com/ginkage/MHI-AC-Ctrl-ESPHome). These are upstream releases, not separately published releases of this fork.

## Upstream versions


**v4.2** (2025-07)
 - Allow configuration of pins through yaml
 - Update calculation of Indoor Heat exchanger temperature 2 (capillary)
 - Don't spam unit with unchanged room_temp
 - **Deprecating set set_vertical_vanes and set_horizontal_vanes, will be removed in v4.3 use select functions for fan control**

**v4.1** (2025-07)
 - Changed climate.CLIMATE_SCHEMA to fix deprecation warning in 2025.5.0 and higher https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/151
 - Make 0.5 degrees setpoint actually work https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/88
 - Allow low temp heating and cooling (below 18 degrees) https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/152
 - Allow fan speed from esphome web interface https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/136
 - Deprecating set set_vertical_vanes and set_horizontal_vanes, will be removed in v4.3 use select functions for fan control

**v4.0** (2025-04)
 - Compatibility with ESPHOME 2025.2+
 - Breaking change: the implementation is ported to the native ESPHome codegen
   - The configuration file is significantly simplified
   - No need for custom code in the config file
   - Sensors are no longer positional
 - External sensor support

**v3.0** (2024-08)
 - Breaking change: moved all files to component and allow for easy install, thanks to @XMaarten and https://github.com/hberntsen/mhi-ac-ctrl-esp32-c3
   - When you are upgrading from v2.1 or older, and experience compile errors, please see https://github.com/ginkage/MHI-AC-Ctrl-ESPHome/issues/100#issuecomment-2395388853 for manual cleanup steps
 - Manually downloading the files to your Home Assistant setup is no longer needed
 - Legacy or Large framesize files are merged again

**v2.1** (2024-03)
 - Breaking change: Cleaned up conf files
 - Add restart button
 - Update Home Assistant naming convention
 - Enable energy dashboard usage 

**v2.0** (2024-01)
 - Based on absalom-muc v2.8 (September 2023)
 - Breaking change in YAML configuration (need to set frame_size in globals)
 - Added legacy support configurable from YAML (removing 3d auto and vanes LR control)

