"""Small test doubles for running unit tests without a Home Assistant installation.

Only loaded on developer machines without HA. CI uses the real HA package.
"""
import sys
from enum import IntFlag, StrEnum
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock


def install():
    def module(name, **attrs):
        result = ModuleType(name)
        result.__dict__.update(attrs)
        sys.modules[name] = result
        if "." in name:
            parent, _, child = name.rpartition(".")
            setattr(sys.modules[parent], child, result)
        return result

    class Feature(IntFlag):
        TARGET_TEMPERATURE = 1
        TARGET_TEMPERATURE_RANGE = 2
        TARGET_HUMIDITY = 4
        FAN_MODE = 8
        PRESET_MODE = 16
        SWING_MODE = 32
        TURN_OFF = 128
        TURN_ON = 256
        SWING_HORIZONTAL_MODE = 512

    class Mode(StrEnum):
        OFF = "off"
        HEAT = "heat"
        COOL = "cool"
        HEAT_COOL = "heat_cool"
        DRY = "dry"
        FAN_ONLY = "fan_only"

    class ClimateEntity:
        _context = None
        _attr_supported_features = Feature(0)

        def __getattr__(self, attr):
            return getattr(self, "_attr_" + attr)

    class ConfigFlow:
        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__()

    class Hider(StrEnum):
        USER = "user"
        INTEGRATION = "integration"

    class EntityCategory(StrEnum):
        CONFIG = "config"
        DIAGNOSTIC = "diagnostic"

    module("voluptuous", Schema=Mock(), Required=Mock())
    module("homeassistant")
    module("homeassistant.components")
    module("homeassistant.components.climate", ClimateEntity=ClimateEntity,
           ClimateEntityFeature=Feature, HVACMode=Mode)
    module("homeassistant.config_entries", ConfigFlow=ConfigFlow)
    module("homeassistant.const", CONF_DEVICE_ID="device_id", EntityCategory=EntityCategory,
           Platform=SimpleNamespace(CLIMATE="climate"),
           STATE_UNAVAILABLE="unavailable", STATE_UNKNOWN="unknown")
    module("homeassistant.exceptions", ConfigEntryNotReady=RuntimeError,
           HomeAssistantError=RuntimeError)
    module("homeassistant.core", callback=lambda func: func)
    module("homeassistant.helpers")
    module("homeassistant.helpers.device_registry", async_get=Mock(), DeviceInfo=dict)
    module("homeassistant.helpers.entity_registry", async_get=Mock(),
           async_entries_for_device=Mock(), RegistryEntryHider=Hider,
           EVENT_ENTITY_REGISTRY_UPDATED="entity_registry_updated")
    module("homeassistant.helpers.event", async_track_state_change_event=Mock())
    module("homeassistant.helpers.selector", DeviceSelector=Mock(), DeviceSelectorConfig=dict)
