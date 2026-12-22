"""Set up a MHI bridge by selecting its existing ESPHome device."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_DEVICE_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.helpers import entity_registry as er, selector

from .const import (
    CONF_HIDE_SOURCES, CONF_SOURCES, DOMAIN,
    HORIZONTAL_OPTIONS, VERTICAL_OPTIONS,
    SOURCE_CLIMATE, SOURCE_HORIZONTAL, SOURCE_VERTICAL,
)


def discover_sources(hass, device_id):
    """Match the live ESPHome entities by domain and exact option sets.

    Registry IDs survive entity renames. No dependence on device names or language.
    """
    registry = er.async_get(hass)
    candidates = {SOURCE_CLIMATE: [], SOURCE_VERTICAL: [], SOURCE_HORIZONTAL: []}
    for entity in er.async_entries_for_device(registry, device_id):
        if entity.platform != "esphome" or entity.disabled_by is not None:
            continue
        state = hass.states.get(entity.entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            continue
        if entity.domain == "climate":
            if "3D Auto" in (state.attributes.get("preset_modes") or []):
                candidates[SOURCE_CLIMATE].append(entity.id)
        elif entity.domain == "select":
            options = set(state.attributes.get("options") or [])
            if options == set(VERTICAL_OPTIONS):
                candidates[SOURCE_VERTICAL].append(entity.id)
            elif options == set(HORIZONTAL_OPTIONS):
                candidates[SOURCE_HORIZONTAL].append(entity.id)
    if any(len(values) != 1 for values in candidates.values()):
        return None
    return {role: values[0] for role, values in candidates.items()}


class MhiClimateConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """One native Climate entity per existing MHI ESPHome device."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID]
            sources = discover_sources(self.hass, device_id)
            if sources is None:
                errors["base"] = "missing_sources"
            else:
                await self.async_set_unique_id(sources[SOURCE_CLIMATE])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input["name"],
                    data={
                        CONF_DEVICE_ID: device_id,
                        "name": user_input["name"],
                        CONF_SOURCES: sources,
                        CONF_HIDE_SOURCES: user_input[CONF_HIDE_SOURCES],
                    },
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_DEVICE_ID): selector.DeviceSelector(
                    selector.DeviceSelectorConfig(integration="esphome")
                ),
                vol.Required("name", default="MHI Air Conditioner"): str,
                vol.Required(CONF_HIDE_SOURCES, default=True): bool,
            }),
            errors=errors,
        )
