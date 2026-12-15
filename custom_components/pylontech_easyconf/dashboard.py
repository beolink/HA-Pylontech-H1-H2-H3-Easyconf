"""The Pylontech dashboard, as a dashboard strategy.

The layout is dashboard_views.py; this file finds the entities and hands the
layout to the frontend. Nothing is written to Lovelace: a dashboard whose raw
configuration is ``strategy: type: custom:pylontech-easyconf`` asks for it
over the websocket command below each time it is opened (www/pylontech-
dashboard.js), so it always shows the batteries' current entities, and
*Take control* in the dashboard's menu turns it into an ordinary dashboard of
the user's own. Only public interfaces are used: a static path, a websocket
command and the frontend's extra module list.
"""

from __future__ import annotations

import logging
from pathlib import Path
import re
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.translation import async_get_translations
from homeassistant.loader import async_get_integration
import voluptuous as vol

from . import dashboard_views as views
from .const import DOMAIN, STRATEGY_URL

_LOGGER = logging.getLogger(__name__)

WS_DASHBOARD = f"{DOMAIN}/dashboard"
_READY = f"{DOMAIN}_frontend_ready"
_FILE = Path(__file__).parent / "www" / "pylontech-dashboard.js"

_MODULE_ID = re.compile(r"^m(\d+)_(.+)$")
_CELL_KEY = re.compile(r"^cell_(\d+)_(voltage|temperature)$")


async def async_setup_frontend(hass: HomeAssistant) -> None:
    """Serve the strategy, register its websocket command and load it in the
    frontend: once, whatever the number of batteries. A failure here only
    means there is no strategy; it never touches the batteries' entities."""
    if hass.data.get(_READY):
        return
    hass.data[_READY] = True
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STRATEGY_URL, str(_FILE), False)]
        )
        websocket_api.async_register_command(hass, ws_dashboard)
        if "frontend" in hass.config.components:
            from homeassistant.components import frontend

            version = (await async_get_integration(hass, DOMAIN)).version
            frontend.add_extra_js_url(hass, f"{STRATEGY_URL}?v={version}")
    except Exception:  # the dashboard must never break a set-up
        _LOGGER.warning("Could not set up the Pylontech dashboard strategy", exc_info=True)


def batteries(
    hass: HomeAssistant, translations: dict[str, str] | None = None
) -> list[dict[str, Any]]:
    """One plain dict per battery set up and not disabled, as
    dashboard_views expects.

    Read off the registries alone, so a battery that is away for the moment
    keeps its place. ``translations`` are the integration's own texts in the
    language the dashboard is drawn in (``entity`` and ``device``): each
    entity and module is named in it, unless a person gave it a name of their
    own. The registry's names are in the language Home Assistant had when the
    entity was made, which need not be the viewer's.
    """
    texts = translations or {}

    def entity_name(item: er.RegistryEntry) -> str | None:
        if item.translation_key and (text := texts.get(
                f"component.{DOMAIN}.entity.{item.domain}.{item.translation_key}.name")):
            return text
        return item.original_name

    def module_name(device: dr.DeviceEntry | None, model: str, number: int) -> str | None:
        if device is not None and device.name_by_user:
            return device.name_by_user
        if text := texts.get(f"component.{DOMAIN}.device.module.name"):
            try:
                return text.format(model=model, number=number)
            except (KeyError, IndexError, ValueError):
                pass
        return device.name if device is not None else None

    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    batteries: list[dict[str, Any]] = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.disabled_by:
            continue
        base = entry.unique_id or entry.entry_id
        prefix = f"{base}_"
        devices = {
            identifier[1]: device
            for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
            for identifier in device.identifiers if identifier[0] == DOMAIN
        }
        stack = devices.get(base)
        model = (stack.model if stack is not None else None) or "Force"
        entities: dict[str, str] = {}
        names: dict[str, str] = {}
        modules: dict[int, dict[str, Any]] = {}
        for item in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
            # Leave out what a person switched off or hid, as the built-in
            # dashboards do.
            if item.disabled_by or item.hidden_by or not item.unique_id.startswith(prefix):
                continue
            key = item.unique_id[len(prefix):]
            match = _MODULE_ID.match(key)
            plain = match[2] if match else key
            # The name a person gave it, else the entity's own in the
            # dashboard's language, else none: for a few the dashboard has a
            # shorter label of its own (SHORT).
            name = item.name or (None if plain in views.SHORT_KEYS else entity_name(item))
            if match is None:
                if views.STACK_ENTITIES.get(key) == item.domain:
                    entities[key] = item.entity_id
                    if name:
                        names[key] = name
                continue
            if item.domain != "sensor":
                continue
            number = int(match[1])
            module = modules.setdefault(number, {
                "number": number,
                "name": module_name(devices.get(f"{base}_module_{number}"), model, number),
                "entities": {}, "names": {}, "cells": [], "cell_temperatures": [],
            })
            if plain in views.MODULE_ENTITIES:
                module["entities"][plain] = item.entity_id
                if name:
                    module["names"][plain] = name
            elif cell := _CELL_KEY.match(plain):
                target = "cells" if cell[2] == "voltage" else "cell_temperatures"
                module[target].append((int(cell[1]), item.entity_id))
        batteries.append({
            "name": (stack.name_by_user or stack.name if stack is not None else None)
            or entry.title,
            # What tells two towers of the same name apart: the end of the
            # serial number, which is on the battery's label.
            "hint": f"…{base[-4:]}",
            "entities": entities,
            "names": names,
            "modules": [modules[number] for number in sorted(modules)],
        })
    return batteries


@websocket_api.websocket_command(
    {vol.Required("type"): WS_DASHBOARD, vol.Optional("language"): str}
)
@websocket_api.async_response
async def ws_dashboard(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The dashboard for the strategy, in the language asked for (the
    strategy sends the user's profile language) or Home Assistant's own."""
    lang = views.language(msg.get("language") or hass.config.language)
    translations: dict[str, str] = {}
    for category in ("entity", "device"):
        translations |= await async_get_translations(hass, lang, category, {DOMAIN})
    connection.send_result(msg["id"], views.build_dashboard(batteries(hass, translations), lang))
