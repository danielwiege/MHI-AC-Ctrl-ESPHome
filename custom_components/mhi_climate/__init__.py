"""Group existing ESPHome climate and vane controls into one native climate entity."""

from homeassistant.const import CONF_DEVICE_ID, EntityCategory, Platform
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import CONF_CATEGORIZED_SOURCES, CONF_HIDDEN_SOURCES, CONF_HIDE_SOURCES, CONF_SOURCES

PLATFORMS = [Platform.CLIMATE]


async def async_setup_entry(hass, entry):
    """Set up an existing device; never create a second physical device."""
    # Re-expose original controls if the bridge cannot be loaded.
    if entry.data.get(CONF_HIDDEN_SOURCES) or entry.data.get(CONF_CATEGORIZED_SOURCES):
        restore_sources(hass, entry)
    registry = er.async_get(hass)
    device = dr.async_get(hass).async_get(entry.data[CONF_DEVICE_ID])
    if device is None or not device.identifiers:
        raise ConfigEntryNotReady("The ESPHome device is missing")
    for registry_id in entry.data[CONF_SOURCES].values():
        source = registry.async_get(registry_id)
        if (
            source is None or source.device_id != device.id
            or source.platform != "esphome" or source.disabled_by is not None
        ):
            raise ConfigEntryNotReady("A required ESPHome source is missing or disabled")
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def hide_sources(hass, entry):
    """Hide only sources owned by this bridge; keep their services operational."""
    if not entry.data.get(CONF_HIDE_SOURCES, True):
        return
    registry = er.async_get(hass)
    owned = set(entry.data.get(CONF_HIDDEN_SOURCES, []))
    categorized = set(entry.data.get(CONF_CATEGORIZED_SOURCES, []))
    for registry_id in entry.data[CONF_SOURCES].values():
        source = registry.async_get(registry_id)
        if source is None:
            continue
        if source.hidden_by is None:
            # Save ownership before the change, including across restart.
            owned.add(registry_id)
            hass.config_entries.async_update_entry(
                entry, data={**entry.data, CONF_HIDDEN_SOURCES: sorted(owned)}
            )
            registry.async_update_entity(
                source.entity_id, hidden_by=er.RegistryEntryHider.INTEGRATION
            )
        # The device page lists even hidden, enabled entities. Classify the
        # backing controls as configuration so its Control panel has one row.
        if source.entity_category is None:
            categorized.add(registry_id)
            hass.config_entries.async_update_entry(
                entry, data={**entry.data, CONF_CATEGORIZED_SOURCES: sorted(categorized)}
            )
            registry.async_update_entity(source.entity_id, entity_category=EntityCategory.CONFIG)


def keep_source_categories(hass, entry):
    """Reapply grouping if ESPHome re-registers its source entities."""
    registry = er.async_get(hass)
    for registry_id in entry.data.get(CONF_CATEGORIZED_SOURCES, []):
        source = registry.async_get(registry_id)
        if source is not None and source.entity_category is None:
            registry.async_update_entity(source.entity_id, entity_category=EntityCategory.CONFIG)


def restore_sources(hass, entry, *, clear=True):
    """Restore only entities this bridge hid, preserving user visibility choices."""
    registry = er.async_get(hass)
    for registry_id in entry.data.get(CONF_HIDDEN_SOURCES, []):
        source = registry.async_get(registry_id)
        if source is not None and source.hidden_by == er.RegistryEntryHider.INTEGRATION:
            registry.async_update_entity(source.entity_id, hidden_by=None)
    for registry_id in entry.data.get(CONF_CATEGORIZED_SOURCES, []):
        source = registry.async_get(registry_id)
        if source is not None and source.entity_category == EntityCategory.CONFIG:
            registry.async_update_entity(source.entity_id, entity_category=None)
    if clear and (CONF_HIDDEN_SOURCES in entry.data or CONF_CATEGORIZED_SOURCES in entry.data):
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_HIDDEN_SOURCES: [], CONF_CATEGORIZED_SOURCES: []}
        )


async def async_unload_entry(hass, entry):
    """Restore access to the original controls when unloading the bridge."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    restore_sources(hass, entry)
    return True


async def async_remove_entry(hass, entry):
    """Also restore sources when an entry is deleted while not loaded."""
    restore_sources(hass, entry, clear=False)
