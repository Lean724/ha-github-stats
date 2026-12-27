"""Pytest configuration and Home Assistant mocks for standalone testing."""

from __future__ import annotations

import os
import sys
from unittest.mock import AsyncMock, MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if "homeassistant" not in sys.modules:
    ha = MagicMock()

    # Constants
    const = MagicMock()

    class Platform:
        SENSOR = "sensor"
        BUTTON = "button"

    class EntityCategory:
        CONFIG = "config"
        DIAGNOSTIC = "diagnostic"

    const.Platform = Platform
    const.EntityCategory = EntityCategory
    const.PERCENTAGE = "%"

    # Exceptions
    exceptions = MagicMock()

    class ConfigEntryAuthFailed(Exception):
        pass

    class HomeAssistantError(Exception):
        pass

    exceptions.ConfigEntryAuthFailed = ConfigEntryAuthFailed
    exceptions.HomeAssistantError = HomeAssistantError

    # Core
    core = MagicMock()
    core.callback = lambda fn: fn

    # Config entries
    config_entries = MagicMock()

    class ConfigFlow:
        def __init_subclass__(cls, domain=None, **kwargs):
            super().__init_subclass__(**kwargs)
            cls.domain = domain

        def __init__(self):
            self.hass = None
            self.context = {}
            self._unique_id = None

        async def async_set_unique_id(self, unique_id):
            self._unique_id = unique_id

        def _abort_if_unique_id_configured(self):
            return None

        def async_create_entry(self, title="", data=None):
            return {"type": "create_entry", "title": title, "data": data or {}}

        def async_show_form(
            self, step_id="", data_schema=None, errors=None, description_placeholders=None
        ):
            return {
                "type": "form",
                "step_id": step_id,
                "data_schema": data_schema,
                "errors": errors or {},
                "description_placeholders": description_placeholders or {},
            }

        def async_abort(self, reason=""):
            return {"type": "abort", "reason": reason}

    class OptionsFlow:
        # Simulate HA 2024.12+ read-only config_entry property
        @property
        def config_entry(self):
            return self._mock_config_entry

        def async_create_entry(self, title="", data=None):
            return {"type": "create_entry", "title": title, "data": data or {}}

        def async_show_form(self, step_id="", data_schema=None, errors=None):
            return {
                "type": "form",
                "step_id": step_id,
                "data_schema": data_schema,
                "errors": errors or {},
            }

    config_entries.ConfigFlow = ConfigFlow
    config_entries.OptionsFlow = OptionsFlow
    config_entries.ConfigEntry = MagicMock

    # Data update coordinator
    class DataUpdateCoordinator:
        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__(**kwargs)

        def __class_getitem__(cls, item):
            return cls

        def __init__(self, hass, logger, name, update_interval):
            self.hass = hass
            self.logger = logger
            self.name = name
            self.update_interval = update_interval
            self.data = None
            self._listeners = []

        def async_add_listener(self, update_callback):
            self._listeners.append(update_callback)

            def _remove():
                if update_callback in self._listeners:
                    self._listeners.remove(update_callback)

            return _remove

        async def async_request_refresh(self):
            self.data = await self._async_update_data()
            for cb in list(self._listeners):
                cb()

        async def async_config_entry_first_refresh(self):
            await self.async_request_refresh()

    class CoordinatorEntity:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, coordinator):
            self.coordinator = coordinator

        @property
        def available(self):
            return True

    class UpdateFailed(Exception):
        pass

    update_coord = MagicMock()
    update_coord.DataUpdateCoordinator = DataUpdateCoordinator
    update_coord.CoordinatorEntity = CoordinatorEntity
    update_coord.UpdateFailed = UpdateFailed

    # Device registry
    class DeviceEntryType:
        SERVICE = "service"

    dev_reg = MagicMock()
    dev_reg.DeviceEntryType = DeviceEntryType
    dev_reg.DeviceInfo = dict
    dev_reg.async_get = MagicMock()
    dev_reg.async_entries_for_config_entry = MagicMock(return_value=[])

    # Sensor component
    class SensorStateClass:
        MEASUREMENT = "measurement"
        TOTAL = "total"
        TOTAL_INCREASING = "total_increasing"

    class SensorEntity:
        pass

    from dataclasses import dataclass

    @dataclass(frozen=True, kw_only=True)
    class SensorEntityDescription:
        key: str
        translation_key: str | None = None
        icon: str | None = None
        native_unit_of_measurement: str | None = None
        state_class: str | None = None
        entity_category: str | None = None
        entity_registry_enabled_default: bool = True

    sensor_mod = MagicMock()
    sensor_mod.SensorEntity = SensorEntity
    sensor_mod.SensorEntityDescription = SensorEntityDescription
    sensor_mod.SensorStateClass = SensorStateClass

    # Button component
    class ButtonEntity:
        pass

    button_mod = MagicMock()
    button_mod.ButtonEntity = ButtonEntity

    # Selector helpers
    class _PassThroughSelector:
        def __init__(self, config=None):
            self.config = config

        def __call__(self, value):
            return value

    class NumberSelectorMode:
        BOX = "box"
        SLIDER = "slider"

    class TextSelectorType:
        TEXT = "text"
        PASSWORD = "password"

    selector_mod = MagicMock()
    selector_mod.BooleanSelector = _PassThroughSelector
    selector_mod.NumberSelector = _PassThroughSelector
    selector_mod.NumberSelectorConfig = MagicMock
    selector_mod.NumberSelectorMode = NumberSelectorMode
    selector_mod.TextSelector = _PassThroughSelector
    selector_mod.TextSelectorConfig = MagicMock
    selector_mod.TextSelectorType = TextSelectorType

    # aiohttp_client
    aiohttp_client = MagicMock()
    aiohttp_client.async_get_clientsession = MagicMock()

    # frontend & http
    frontend_mod = MagicMock()
    frontend_mod.add_extra_js_url = MagicMock()

    http_mod = MagicMock()

    class StaticPathConfig:
        def __init__(self, url_path, path, cache_headers=True):
            self.url_path = url_path
            self.path = path
            self.cache_headers = cache_headers

    http_mod.StaticPathConfig = StaticPathConfig

    # data_entry_flow
    data_entry_flow = MagicMock()
    data_entry_flow.FlowResult = dict

    # entity_platform
    entity_platform = MagicMock()
    entity_platform.AddEntitiesCallback = object

    modules = {
        "homeassistant": ha,
        "homeassistant.const": const,
        "homeassistant.core": core,
        "homeassistant.exceptions": exceptions,
        "homeassistant.config_entries": config_entries,
        "homeassistant.data_entry_flow": data_entry_flow,
        "homeassistant.components": MagicMock(),
        "homeassistant.components.sensor": sensor_mod,
        "homeassistant.components.button": button_mod,
        "homeassistant.components.frontend": frontend_mod,
        "homeassistant.components.http": http_mod,
        "homeassistant.helpers": MagicMock(),
        "homeassistant.helpers.update_coordinator": update_coord,
        "homeassistant.helpers.device_registry": dev_reg,
        "homeassistant.helpers.entity_platform": entity_platform,
        "homeassistant.helpers.selector": selector_mod,
        "homeassistant.helpers.aiohttp_client": aiohttp_client,
    }
    ha.config_entries = config_entries
    ha.const = const
    ha.core = core
    ha.exceptions = exceptions
    ha.data_entry_flow = data_entry_flow
    sys.modules.update(modules)
