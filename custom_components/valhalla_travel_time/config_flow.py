"""Config flow for Valhalla travel time."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME, CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    ValhallaClient,
    ValhallaConnectionError,
    ValhallaNoRouteError,
    is_valid_url,
    normalize_url,
)
from .const import (
    CONF_COSTING,
    CONF_DESTINATION_COORDINATES,
    CONF_DESTINATION_ENTITY,
    CONF_ORIGIN_COORDINATES,
    CONF_ORIGIN_ENTITY,
    CONF_UPDATE_MINUTES,
    COSTINGS,
    DEFAULT_COSTING,
    DEFAULT_UPDATE_MINUTES,
    DOMAIN,
    LOCATION_DOMAINS,
    MAX_UPDATE_MINUTES,
    MIN_UPDATE_MINUTES,
)
from .helpers import LocationError, parse_coordinates, resolve_end

_LOGGER = logging.getLogger(__name__)

EXAMPLE_URL = "http://valhalla.local:8002"

URL_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(
            TextSelectorConfig(type=TextSelectorType.URL)
        )
    }
)
COSTING_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=COSTINGS, translation_key=CONF_COSTING, mode=SelectSelectorMode.LIST
    )
)
LOCATION_ENTITY = EntitySelector(EntitySelectorConfig(domain=LOCATION_DOMAINS))
COORDINATES = TextSelector()


def route_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Schema for the route step, keeping what the user typed."""

    def opt(key: str) -> vol.Optional:
        if defaults.get(key):
            return vol.Optional(key, description={"suggested_value": defaults[key]})
        return vol.Optional(key)

    return vol.Schema(
        {
            vol.Required(
                CONF_NAME, description={"suggested_value": defaults.get(CONF_NAME)}
            ): TextSelector(),
            opt(CONF_ORIGIN_ENTITY): LOCATION_ENTITY,
            opt(CONF_ORIGIN_COORDINATES): COORDINATES,
            opt(CONF_DESTINATION_ENTITY): LOCATION_ENTITY,
            opt(CONF_DESTINATION_COORDINATES): COORDINATES,
            vol.Required(
                CONF_COSTING, default=defaults.get(CONF_COSTING, DEFAULT_COSTING)
            ): COSTING_SELECTOR,
        }
    )


async def _test_server(hass: HomeAssistant, url: str) -> str | None:
    """Return an error key, or None when the server answers like Valhalla."""
    try:
        await ValhallaClient(async_get_clientsession(hass), url).status()
    except ValhallaConnectionError as err:
        _LOGGER.debug("Valhalla server test failed: %s", err)
        return "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected error while testing the Valhalla server")
        return "unknown"
    return None


def _check_ends(data: dict[str, Any]) -> dict[str, str]:
    """Each end needs exactly one of entity or coordinates."""
    errors: dict[str, str] = {}
    for entity_key, coords_key in (
        (CONF_ORIGIN_ENTITY, CONF_ORIGIN_COORDINATES),
        (CONF_DESTINATION_ENTITY, CONF_DESTINATION_COORDINATES),
    ):
        has_entity, coords = bool(data.get(entity_key)), data.get(coords_key) or ""
        if has_entity and coords:
            errors[coords_key] = "entity_and_coordinates"
        elif not has_entity and not coords:
            errors[coords_key] = "location_missing"
        elif coords and parse_coordinates(coords) is None:
            errors[coords_key] = "invalid_coordinates"
    return errors


class ValhallaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a route on your own Valhalla server."""

    VERSION = 1

    def __init__(self) -> None:
        """Start with an empty URL."""
        self._url = ""

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return ValhallaOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the URL of the Valhalla server and test it."""
        errors: dict[str, str] = {}
        if user_input is not None:
            url = normalize_url(user_input[CONF_URL])
            if not is_valid_url(url):
                errors[CONF_URL] = "invalid_url"
            elif not (error := await _test_server(self.hass, url)):
                self._url = url
                return await self.async_step_route()
            else:
                errors["base"] = error
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(URL_SCHEMA, user_input),
            errors=errors,
            description_placeholders={"example_url": EXAMPLE_URL},
        )

    async def async_step_route(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for origin, destination and travel mode, then test one route."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {
                k: v.strip() if isinstance(v, str) else v
                for k, v in user_input.items()
                if v not in (None, "")
            }
            data[CONF_URL] = self._url
            errors = _check_ends(data)
            if not errors:
                self._async_abort_entries_match(
                    {k: v for k, v in data.items() if k != CONF_NAME}
                )
                try:
                    origin = resolve_end(self.hass, data, "origin")
                    destination = resolve_end(self.hass, data, "destination")
                    client = ValhallaClient(
                        async_get_clientsession(self.hass), self._url
                    )
                    await client.route(origin, destination, data[CONF_COSTING])
                except LocationError:
                    errors["base"] = "no_location"
                except ValhallaNoRouteError:
                    errors["base"] = "no_route"
                except ValhallaConnectionError:
                    errors["base"] = "cannot_connect"
                except Exception:
                    _LOGGER.exception("Unexpected error while testing the route")
                    errors["base"] = "unknown"
                else:
                    return self.async_create_entry(title=data.pop(CONF_NAME), data=data)
        return self.async_show_form(
            step_id="route",
            data_schema=route_schema(user_input or {}),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the server URL, for example after moving the server."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            url = normalize_url(user_input[CONF_URL])
            if not is_valid_url(url):
                errors[CONF_URL] = "invalid_url"
            elif not (error := await _test_server(self.hass, url)):
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_URL: url}
                )
            else:
                errors["base"] = error
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                URL_SCHEMA, user_input or {CONF_URL: entry.data[CONF_URL]}
            ),
            errors=errors,
            description_placeholders={"example_url": EXAMPLE_URL},
        )


class ValhallaOptionsFlow(OptionsFlow):
    """Change the travel mode and the update interval."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options form."""
        if user_input is not None:
            user_input[CONF_UPDATE_MINUTES] = int(user_input[CONF_UPDATE_MINUTES])
            return self.async_create_entry(data=user_input)
        entry = self.config_entry
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_COSTING,
                    default=entry.options.get(
                        CONF_COSTING, entry.data.get(CONF_COSTING, DEFAULT_COSTING)
                    ),
                ): COSTING_SELECTOR,
                vol.Required(
                    CONF_UPDATE_MINUTES,
                    default=entry.options.get(
                        CONF_UPDATE_MINUTES, DEFAULT_UPDATE_MINUTES
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_UPDATE_MINUTES,
                        max=MAX_UPDATE_MINUTES,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
