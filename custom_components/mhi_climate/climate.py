"""Native climate entity forwarding calls to its ESPHome source entities."""

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.const import CONF_DEVICE_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

from . import hide_sources, keep_source_categories
from .const import (
    CONF_SOURCES, SOURCE_CLIMATE, SOURCE_HORIZONTAL, SOURCE_VERTICAL,
)

# MHI exposes these native functions via ESPHome. Replace its combined SWING
# with independent vertical and horizontal position lists.
FORWARDED_FEATURES = (
    ClimateEntityFeature.TARGET_TEMPERATURE
    | ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
    | ClimateEntityFeature.TARGET_HUMIDITY
    | ClimateEntityFeature.FAN_MODE
    | ClimateEntityFeature.PRESET_MODE
    | ClimateEntityFeature.TURN_ON
    | ClimateEntityFeature.TURN_OFF
)
VANE_FEATURES = ClimateEntityFeature.SWING_MODE | ClimateEntityFeature.SWING_HORIZONTAL_MODE


async def async_setup_entry(hass, entry, async_add_entities):
    """Add the combined climate entity to the existing ESPHome device."""
    device = dr.async_get(hass).async_get(entry.data[CONF_DEVICE_ID])
    entity = MhiClimate(entry, device)
    # Home Assistant reads capability_attributes before async_added_to_hass.
    # Initialize the unit, capabilities and values without subscribing yet.
    entity.hass = hass
    entity._refresh_source_ids(subscribe=False)
    entity._sync_state()
    async_add_entities([entity])


class MhiClimate(ClimateEntity):
    """Expose the native climate UI with two independent vane controls."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "mhi_climate"
    _attr_available = False
    _attr_hvac_mode = None
    _attr_hvac_modes = []
    _attr_fan_modes = None
    _attr_preset_modes = None
    _attr_swing_modes = None
    _attr_swing_horizontal_modes = None
    _attr_swing_mode = None
    _attr_swing_horizontal_mode = None
    _attr_fan_mode = None
    _attr_preset_mode = None

    def __init__(self, entry, device):
        self._entry = entry
        self._registry_ids = dict(entry.data[CONF_SOURCES])
        self._attr_unique_id = entry.unique_id or entry.entry_id
        self._attr_name = entry.data["name"]
        # The ESPHome entity registry's original device stays the source of truth
        # for area, name, sensors, diagnostics and configuration entries.
        # Attach as a helper, like Home Assistant's switch_as_x integration.
        # Do not recreate a device from MAC connections or identifiers:
        # recent HA versions scope device registration to each config entry.
        self.device_entry = device
        self._ids = {}
        self._state_unsub = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._refresh_source_ids()
        self.async_on_remove(self._unsubscribe_states)
        self.async_on_remove(self.hass.bus.async_listen(
            er.EVENT_ENTITY_REGISTRY_UPDATED, self._registry_changed
        ))
        self._sync_state()
        hide_sources(self.hass, self._entry)

    @callback
    def _unsubscribe_states(self):
        if self._state_unsub is not None:
            self._state_unsub()
            self._state_unsub = None

    @callback
    def _refresh_source_ids(self, *, subscribe=True):
        registry = er.async_get(self.hass)
        ids = {}
        for role, registry_id in self._registry_ids.items():
            source = registry.async_get(registry_id)
            if source is not None and source.disabled_by is None:
                ids[role] = source.entity_id
        changed = ids != self._ids
        if changed:
            self._unsubscribe_states()
            self._ids = ids
        if subscribe and ids and self._state_unsub is None:
            self._state_unsub = async_track_state_change_event(
                self.hass, list(ids.values()), self._state_changed
            )
        return changed

    @callback
    def _registry_changed(self, event):
        # Re-resolve persistent IDs when an entity is renamed/removed/disabled.
        changed = self._refresh_source_ids()
        if event.data.get("entity_id") in self._ids.values():
            keep_source_categories(self.hass, self._entry)
        if changed:
            self._sync_state()
            self.async_write_ha_state()

    @callback
    def _state_changed(self, event):
        self._sync_state()
        self.async_write_ha_state()

    def _source(self, role):
        if entity_id := self._ids.get(role):
            return self.hass.states.get(entity_id)
        return None

    @staticmethod
    def _ready(state):
        return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)

    @callback
    def _sync_state(self):
        climate = self._source(SOURCE_CLIMATE)
        vertical = self._source(SOURCE_VERTICAL)
        horizontal = self._source(SOURCE_HORIZONTAL)
        self._attr_available = all(self._ready(s) for s in (climate, vertical, horizontal))

        # State temperatures are already in the HA configured unit. Use that
        # same unit for native values to avoid converting a second time.
        # HA 2026.7 uses temperature_unit; newer versions use native_*.
        prefix = "_attr_native_" if hasattr(ClimateEntity, "native_temperature_unit") else "_attr_"
        setattr(self, prefix + "temperature_unit", self.hass.config.units.temperature_unit)

        if self._ready(climate):
            attrs = climate.attributes
            self._attr_hvac_mode = HVACMode(climate.state)
            self._attr_hvac_modes = [HVACMode(mode) for mode in attrs.get("hvac_modes", [])]
            self._attr_hvac_action = attrs.get("hvac_action")
            self._attr_fan_mode = attrs.get("fan_mode")
            self._attr_fan_modes = attrs.get("fan_modes")
            self._attr_preset_mode = attrs.get("preset_mode")
            self._attr_preset_modes = attrs.get("preset_modes")
            for attr, key in (
                ("current_temperature", "current_temperature"),
                ("target_temperature", "temperature"),
                ("target_temperature_low", "target_temp_low"),
                ("target_temperature_high", "target_temp_high"),
            ):
                setattr(self, prefix + attr, attrs.get(key))
            self._attr_current_humidity = attrs.get("current_humidity")
            self._attr_target_humidity = attrs.get("humidity")
            for attr in ("min_temp", "max_temp", "target_temp_step", "min_humidity", "max_humidity"):
                if attrs.get(attr) is not None:
                    name = "target_temperature_step" if attr == "target_temp_step" else attr
                    setattr(self, "_attr_" + name, attrs[attr])
            self._attr_supported_features = (
                ClimateEntityFeature(attrs.get("supported_features", 0)) & FORWARDED_FEATURES
            ) | VANE_FEATURES

        # Do not use the ESPHome combined swing state. The selectors report
        # the complete individual vane positions, including physical remotes.
        if self._ready(vertical):
            self._attr_swing_modes = list(vertical.attributes.get("options", []))
            self._attr_swing_mode = vertical.state if vertical.state in self._attr_swing_modes else None
        if self._ready(horizontal):
            self._attr_swing_horizontal_modes = list(horizontal.attributes.get("options", []))
            self._attr_swing_horizontal_mode = (
                horizontal.state if horizontal.state in self._attr_swing_horizontal_modes else None
            )

    async def _call_source(self, role, domain, service, **data):
        # Look up the current registry ID again in case a rename just happened.
        self._refresh_source_ids()
        state = self._source(role)
        if not self._ready(state):
            raise HomeAssistantError("The required ESPHome entity is unavailable")
        await self.hass.services.async_call(
            domain, service, {"entity_id": state.entity_id, **data},
            blocking=True, context=self._context,
        )

    async def _climate(self, service, **data):
        await self._call_source(SOURCE_CLIMATE, "climate", service, **data)

    async def async_set_hvac_mode(self, hvac_mode):
        await self._climate("set_hvac_mode", hvac_mode=hvac_mode)

    async def async_set_temperature(self, **kwargs):
        await self._climate("set_temperature", **{
            key: value for key, value in kwargs.items()
            if key in ("temperature", "target_temp_low", "target_temp_high", "hvac_mode")
            and value is not None
        })

    async def async_set_humidity(self, humidity):
        await self._climate("set_humidity", humidity=humidity)

    async def async_set_fan_mode(self, fan_mode):
        await self._climate("set_fan_mode", fan_mode=fan_mode)

    async def async_set_preset_mode(self, preset_mode):
        await self._climate("set_preset_mode", preset_mode=preset_mode)

    async def async_turn_on(self):
        await self._climate("turn_on")

    async def async_turn_off(self):
        await self._climate("turn_off")

    async def _set_vane(self, role, option):
        self._refresh_source_ids()
        state = self._source(role)
        if not self._ready(state):
            raise HomeAssistantError("The vane selector is unavailable")
        if option not in state.attributes.get("options", []):
            raise HomeAssistantError(f"Unsupported vane position: {option}")
        await self._call_source(role, "select", "select_option", option=option)

    async def async_set_swing_mode(self, swing_mode):
        await self._set_vane(SOURCE_VERTICAL, swing_mode)

    async def async_set_swing_horizontal_mode(self, swing_horizontal_mode):
        await self._set_vane(SOURCE_HORIZONTAL, swing_horizontal_mode)
