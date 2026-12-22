"""Test bridge logic, service forwarding, device isolation and visibility lifecycle."""

import importlib.util
import json
from pathlib import Path
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

if importlib.util.find_spec("homeassistant") is None:
    if os.environ.get("REQUIRE_REAL_HA") == "1":
        raise RuntimeError("Home Assistant is required")
    from ha_stubs import install
    install()
    print("Using Home Assistant test doubles (not a running HA instance)")

from homeassistant.components.climate import ClimateEntityFeature as F
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.const import EntityCategory
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.mhi_climate import async_setup_entry, hide_sources, keep_source_categories, restore_sources
from custom_components.mhi_climate.climate import MhiClimate, async_setup_entry as async_setup_climate
from custom_components.mhi_climate.config_flow import discover_sources
from custom_components.mhi_climate.const import (
    CONF_HIDDEN_SOURCES, HORIZONTAL_OPTIONS, VERTICAL_OPTIONS,
)


class Registry:
    def __init__(self):
        self.items = {}

    def async_get(self, entity_id):
        return self.items.get(entity_id) or next(
            (entry for entry in self.items.values() if entry.entity_id == entity_id), None
        )

    def async_update_entity(self, entity_id, **kwargs):
        entry = self.async_get(entity_id)
        for key, value in kwargs.items():
            setattr(entry, key, value)


def state(entity_id, value, **attributes):
    return SimpleNamespace(entity_id=entity_id, state=value, attributes=attributes)


class TestBridge(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry = Registry()
        self.states = {}
        self.hass = SimpleNamespace(
            states=self.states, services=SimpleNamespace(async_call=AsyncMock()),
            config=SimpleNamespace(units=SimpleNamespace(temperature_unit="°C")),
            config_entries=SimpleNamespace(
                async_update_entry=lambda e, data: setattr(e, "data", data),
                async_forward_entry_setups=AsyncMock(),
            ),
        )
        self.addCleanup(patch.stopall)
        patch("custom_components.mhi_climate.climate.async_track_state_change_event",
              return_value=Mock()).start()
        patch.object(er, "async_get", return_value=self.registry).start()
        patch.object(er, "async_entries_for_device", side_effect=lambda registry, device_id:
                     [e for e in registry.items.values() if e.device_id == device_id]).start()
        self.flur, self.flur_entry = self.build("flur")
        self.paula, self.paula_entry = self.build("paula")

    def build(self, room):
        roles = {}
        for role, domain in (("climate", "climate"), ("vertical", "select"),
                             ("horizontal", "select"), ("diagnostic", "sensor")):
            uid = f"{room}-{role}"
            entity_id = f"{domain}.{room}_{role}"
            self.registry.items[uid] = SimpleNamespace(
                id=uid, entity_id=entity_id, device_id=room, domain=domain,
                platform="esphome", hidden_by=None, disabled_by=None, entity_category=None,
            )
            if role != "diagnostic":
                roles[role] = uid
            if role == "climate":
                self.states[entity_id] = state(
                    entity_id, "heat", hvac_modes=["off", "heat", "cool"],
                    current_temperature=23.1, temperature=24.5,
                    min_temp=17, max_temp=30, target_temp_step=0.5,
                    fan_mode="auto", fan_modes=["auto", "low", "medium", "high", "quiet"],
                    preset_mode="3D Auto", preset_modes=["none", "3D Auto"],
                    swing_mode="both", swing_modes=["off", "both"],
                    supported_features=int(F.TARGET_TEMPERATURE | F.FAN_MODE | F.PRESET_MODE | F.SWING_MODE),
                )
            elif role == "vertical":
                self.states[entity_id] = state(entity_id, "Up", options=list(VERTICAL_OPTIONS))
            elif role == "horizontal":
                self.states[entity_id] = state(entity_id, "Wide", options=list(HORIZONTAL_OPTIONS))
        entry = SimpleNamespace(unique_id=roles["climate"], entry_id=room, data={
            "device_id": room, "sources": roles, "name": "MHI Air Conditioner",
            "hide_sources": True,
        })
        entity = MhiClimate(entry, SimpleNamespace(id=room, identifiers=set(),
            connections={("mac", f"00:00:00:00:00:{1 if room == 'flur' else 2:02x}")}))
        entity.hass = self.hass
        entity._refresh_source_ids()
        entity._sync_state()
        return entity, entry

    def test_vane_icon_translation_covers_each_exact_option(self):
        path = Path(__file__).resolve().parents[1] / "custom_components" / "mhi_climate" / "icons.json"
        icons = json.loads(path.read_text(encoding="utf-8"))["entity"]["climate"]
        attributes = icons[self.flur._attr_translation_key]["state_attributes"]
        self.assertEqual(set(attributes["swing_mode"]["state"]), set(VERTICAL_OPTIONS))
        self.assertEqual(set(attributes["swing_horizontal_mode"]["state"]), set(HORIZONTAL_OPTIONS))
        for attribute in ("swing_mode", "swing_horizontal_mode"):
            mapping = attributes[attribute]["state"]
            self.assertEqual(len(set(mapping.values())), len(mapping))
            self.assertTrue(all(icon.startswith("mdi:") for icon in mapping.values()))

    def test_native_state_and_features(self):
        self.assertTrue(self.flur.available)
        self.assertEqual(self.flur.hvac_mode, "heat")
        self.assertEqual(self.flur.preset_mode, "3D Auto")
        self.assertEqual(self.flur.fan_mode, "auto")
        self.assertEqual(self.flur.swing_mode, "Up")
        self.assertEqual(self.flur.swing_horizontal_mode, "Wide")
        self.assertEqual(self.flur.swing_modes, list(VERTICAL_OPTIONS))
        self.assertEqual(self.flur.swing_horizontal_modes, list(HORIZONTAL_OPTIONS))
        self.assertEqual(self.flur._attr_target_temperature_step, 0.5)
        self.assertTrue(self.flur.supported_features & F.SWING_HORIZONTAL_MODE)
        if hasattr(type(self.flur), "native_target_temperature"):
            self.assertEqual(self.flur.native_target_temperature, 24.5)
        else:
            self.assertEqual(self.flur.target_temperature, 24.5)
        self.assertEqual(self.flur.device_entry.id, "flur")
        self.assertEqual(self.flur.device_entry.identifiers, set())
        self.assertEqual(self.flur.device_entry.connections, {("mac", "00:00:00:00:00:01")})

    async def test_platform_initializes_capabilities_before_entity_registration(self):
        added = Mock()
        with patch.object(dr, "async_get", return_value=SimpleNamespace(async_get=lambda _: self.flur.device_entry)):
            await async_setup_climate(self.hass, self.flur_entry, added)
        entity = added.call_args.args[0][0]
        if hasattr(type(entity), "native_temperature_unit"):
            self.assertEqual(entity.native_temperature_unit, "°C")
        else:
            self.assertEqual(entity.temperature_unit, "°C")
        self.assertTrue(entity.supported_features & F.SWING_HORIZONTAL_MODE)
        self.assertEqual(entity.swing_modes, list(VERTICAL_OPTIONS))
        self.assertIsNone(entity._state_unsub)
        entity._refresh_source_ids()
        self.assertIsNotNone(entity._state_unsub)

    async def test_setup_with_mac_only_device(self):
        device = self.flur.device_entry
        with patch.object(dr, "async_get", return_value=SimpleNamespace(async_get=lambda _: device)):
            self.assertTrue(await async_setup_entry(self.hass, self.flur_entry))
        self.hass.config_entries.async_forward_entry_setups.assert_awaited_once()

    async def test_setup_rejects_missing_device_or_wrong_source(self):
        with patch.object(dr, "async_get", return_value=SimpleNamespace(async_get=lambda _: None)):
            with self.assertRaises(ConfigEntryNotReady):
                await async_setup_entry(self.hass, self.flur_entry)
        self.registry.items["flur-horizontal"].device_id = "paula"
        with patch.object(dr, "async_get", return_value=SimpleNamespace(async_get=lambda _: self.flur.device_entry)):
            with self.assertRaises(ConfigEntryNotReady):
                await async_setup_entry(self.hass, self.flur_entry)
        self.hass.config_entries.async_forward_entry_setups.assert_not_awaited()

    async def test_vane_commands_are_independent_and_device_specific(self):
        for entity, room in ((self.flur, "flur"), (self.paula, "paula")):
            for option in VERTICAL_OPTIONS:
                await entity.async_set_swing_mode(option)
                self.hass.services.async_call.assert_awaited_with(
                    "select", "select_option", {"entity_id": f"select.{room}_vertical", "option": option},
                    blocking=True, context=None)
            for option in HORIZONTAL_OPTIONS:
                await entity.async_set_swing_horizontal_mode(option)
                self.hass.services.async_call.assert_awaited_with(
                    "select", "select_option", {"entity_id": f"select.{room}_horizontal", "option": option},
                    blocking=True, context=None)

    async def test_climate_and_preset_commands(self):
        for method, service, key, value in (
            ("async_set_hvac_mode", "set_hvac_mode", "hvac_mode", "cool"),
            ("async_set_fan_mode", "set_fan_mode", "fan_mode", "quiet"),
            ("async_set_preset_mode", "set_preset_mode", "preset_mode", "3D Auto"),
            ("async_set_preset_mode", "set_preset_mode", "preset_mode", "none"),
        ):
            await getattr(self.paula, method)(value)
            self.hass.services.async_call.assert_awaited_with(
                "climate", service, {"entity_id": "climate.paula_climate", key: value},
                blocking=True, context=None)
        await self.paula.async_set_temperature(temperature=22.5, hvac_mode="heat")
        self.hass.services.async_call.assert_awaited_with(
            "climate", "set_temperature", {
                "entity_id": "climate.paula_climate", "temperature": 22.5, "hvac_mode": "heat"
            }, blocking=True, context=None)

    async def test_remote_feedback_and_invalid_position(self):
        self.states["select.flur_horizontal"].state = "Spot"
        self.states["climate.flur_climate"].attributes["preset_mode"] = "none"
        self.flur._sync_state()
        self.assertEqual(self.flur.swing_horizontal_mode, "Spot")
        self.assertEqual(self.flur.preset_mode, "none")
        with self.assertRaises(HomeAssistantError):
            await self.flur.async_set_swing_horizontal_mode("Up")
        self.hass.services.async_call.assert_not_called()

    async def test_unavailable_and_recovery(self):
        self.states["select.flur_vertical"].state = "unavailable"
        self.flur._sync_state()
        self.assertFalse(self.flur.available)
        self.assertTrue(self.paula.available)
        with self.assertRaises(HomeAssistantError):
            await self.flur.async_set_swing_mode("Down")
        self.hass.services.async_call.assert_not_called()
        self.states["select.flur_vertical"].state = "Swing"
        self.flur._sync_state()
        self.assertTrue(self.flur.available)
        self.assertEqual(self.flur.swing_mode, "Swing")

    async def test_registry_rename(self):
        source = self.registry.items["flur-vertical"]
        source.entity_id = "select.renamed"
        self.states["select.renamed"] = state("select.renamed", "Up", options=VERTICAL_OPTIONS)
        del self.states["select.flur_vertical"]
        await self.flur.async_set_swing_mode("Down")
        self.hass.services.async_call.assert_awaited_with(
            "select", "select_option", {"entity_id": "select.renamed", "option": "Down"},
            blocking=True, context=None)

    def test_discovery_and_missing_or_ambiguous_source(self):
        self.assertEqual(discover_sources(self.hass, "flur"), self.flur_entry.data["sources"])
        self.assertEqual(discover_sources(self.hass, "paula"), self.paula_entry.data["sources"])
        self.states["select.flur_vertical"].state = "unavailable"
        self.assertIsNone(discover_sources(self.hass, "flur"))
        self.states["select.flur_vertical"].state = "Up"
        self.registry.items["flur-duplicate"] = SimpleNamespace(
            id="flur-duplicate", entity_id="select.duplicate", device_id="flur", domain="select",
            platform="esphome", hidden_by=None, disabled_by=None, entity_category=None)
        self.states["select.duplicate"] = state("select.duplicate", "Up", options=VERTICAL_OPTIONS)
        self.assertIsNone(discover_sources(self.hass, "flur"))

    def test_hide_and_restore_only_owned_sources(self):
        self.registry.items["flur-vertical"].hidden_by = er.RegistryEntryHider.USER
        hide_sources(self.hass, self.flur_entry)
        hide_sources(self.hass, self.flur_entry)
        self.assertEqual(set(self.flur_entry.data[CONF_HIDDEN_SOURCES]), {"flur-climate", "flur-horizontal"})
        self.assertEqual(self.registry.items["flur-climate"].hidden_by, er.RegistryEntryHider.INTEGRATION)
        self.assertIsNone(self.registry.items["flur-diagnostic"].hidden_by)
        self.assertIsNone(self.registry.items["paula-climate"].hidden_by)
        self.assertIsNone(self.registry.items["flur-climate"].disabled_by)
        for role in ("climate", "vertical", "horizontal"):
            self.assertEqual(self.registry.items[f"flur-{role}"].entity_category, EntityCategory.CONFIG)
        self.assertIsNone(self.registry.items["flur-diagnostic"].entity_category)
        self.assertIsNone(self.registry.items["paula-climate"].entity_category)
        # Simulate the ESPHome platform re-registering an entity on reconnect.
        self.registry.items["flur-horizontal"].entity_category = None
        keep_source_categories(self.hass, self.flur_entry)
        self.assertEqual(self.registry.items["flur-horizontal"].entity_category, EntityCategory.CONFIG)
        restore_sources(self.hass, self.flur_entry)
        self.assertIsNone(self.registry.items["flur-climate"].hidden_by)
        self.assertIsNone(self.registry.items["flur-climate"].entity_category)
        self.assertIsNone(self.registry.items["flur-vertical"].entity_category)
        self.assertEqual(self.registry.items["flur-vertical"].hidden_by, er.RegistryEntryHider.USER)

    def test_hide_opt_out(self):
        self.flur_entry.data["hide_sources"] = False
        hide_sources(self.hass, self.flur_entry)
        self.assertIsNone(self.registry.items["flur-climate"].hidden_by)
