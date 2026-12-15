#!/usr/bin/env python3
"""The integration under a real Home Assistant, against fake batteries.

The unit tests run without Home Assistant, which is what keeps them fast; the
price is that a renamed Home Assistant import, a selector config the real
selector refuses or a translation key that does not resolve would first show
in a house. This runs the integration the way a house does, with only the
outside world faked (tests/fake_logger.py and tests/fake_cloud.py on the
loopback interface), and checks what the owner would see:

Every set-up ends at the statistics step, with its box unticked, and the
answer is stored either way.

1. An address typed in: the logger's serial learned and kept, the stack, its
   two modules and their sixty cells as devices and entities with the real
   Force H2 dump's values and the translated names, the cells' temperatures
   there but disabled.
2. A logger that misses polls: the last reading kept for two, unavailable at
   the third, back at the next answer.
3. The options: a new interval, cell data off and its entities gone, through
   the options flow's own reload. The dashboard strategy's websocket command
   draws the battery's entities, and nothing is written to Lovelace. An entry
   of minor version 1 keeps the statistics choice it ran with.
4. The diagnostics, without the address and the serial numbers.
5. Reconfigure to the same battery, and the same battery once more (refused).
6. The network search: a logger found over UDP, a Force H3 behind it offered
   by name, set up with its 96 cells; then DHCP for the same logger (already
   set up, by its MAC and by its serial). A gateway set up from its DHCP
   discovery, with the statistics box ticked.
7. The Solarman cloud: the battery found on the account, its values and the
   extra ones Solarman sends, the password stored only as its hash; a refused
   login starts a reauth that a new password ends.
8. Every entry unloaded, every connection closed.

No anonymous statistics are sent: the one entry made with them on is gone
long before its first report is due, and the endpoint is pointed at a closed
port besides.

Usage: pip install homeassistant==<version> && python scripts/smoke_real_ha.py
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
import socket
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

DOMAIN = "pylontech_easyconf"


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def ok(what: str) -> None:
    print(f"smoke   ok    {what}")


def port_free(port: int, kind=socket.SOCK_STREAM) -> bool:
    with socket.socket(socket.AF_INET, kind) as s:
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


async def boot(config_dir: str):
    from homeassistant import auth as ha_auth, bootstrap, config_entries, loader
    from homeassistant.core import HomeAssistant
    from homeassistant.setup import async_setup_component

    custom = Path(config_dir) / "custom_components"
    custom.mkdir()
    (custom / DOMAIN).symlink_to(ROOT / "custom_components" / DOMAIN)
    sys.path.insert(0, config_dir)
    hass = HomeAssistant(config_dir)
    hass.config.language = "en"
    hass.config.skip_pip = True
    await hass.config.async_set_time_zone("Europe/Stockholm")
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    await hass.config_entries.async_initialize()
    assert await bootstrap.async_load_base_functionality(hass)
    hass.auth = await ha_auth.auth_manager_from_config(hass, [{"type": "homeassistant"}], [])
    assert await async_setup_component(hass, "homeassistant", {})
    # What a house has: the HTTP server's configuration (nothing listens, Home
    # Assistant is never started here), Lovelace and the notifications.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        free = probe.getsockname()[1]
    assert await async_setup_component(
        hass, "http", {"http": {"server_host": ["127.0.0.1"], "server_port": free}})
    assert await async_setup_component(hass, "lovelace", {})
    assert await async_setup_component(hass, "persistent_notification", {})
    return hass


def kind(result) -> str:
    value = result.get("type")
    return str(getattr(value, "value", value))


async def run(hass, failures: list[str]) -> None:
    from homeassistant.config_entries import ConfigEntryState
    from homeassistant.helpers import device_registry as dr, entity_registry as er
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

    from fake_cloud import ACCOUNT, APP_ID, APP_SECRET, BATTERY_SN, PASSWORD, FakeSolarman
    from fake_logger import FakeBattery, FakeServer
    from fixtures import force_h2 as h2, force_h3 as h3

    from custom_components.pylontech_easyconf import cloud, config_flow, stats
    from custom_components.pylontech_easyconf.diagnostics import (
        async_get_config_entry_diagnostics,
    )
    from custom_components.pylontech_easyconf.sensor import CELL_UNIQUE_ID

    stats.ENDPOINT = "http://127.0.0.1:1/never"
    flow = hass.config_entries.flow
    ents = er.async_get(hass)
    devs = dr.async_get(hass)

    def entity_id(platform: str, unique_id: str) -> str:
        eid = ents.async_get_entity_id(platform, DOMAIN, unique_id)
        assert eid, f"no {platform} with unique id {unique_id}"
        return eid

    def device(identifier: str, entry_id: str):
        key = (DOMAIN, identifier)
        if hasattr(devs, "async_get_device_by_identifier"):  # 2026.8 and later
            return devs.async_get_device_by_identifier(key, entry_id)
        return devs.async_get_device({key})

    def state(platform: str, unique_id: str):
        s = hass.states.get(entity_id(platform, unique_id))
        assert s is not None, unique_id
        return s

    async def last_step(result, send: bool | None = None):
        """The statistics step every set-up ends with: unticked, left so when
        send is None."""
        assert kind(result) == "form" and result["step_id"] == "statistics", result
        assert result["data_schema"]({}) == {"send_statistics": False}, result
        assert set(result["description_placeholders"]) >= {"endpoint", "privacy_url"}
        answer = {} if send is None else {"send_statistics": send}
        return await flow.async_configure(result["flow_id"], answer)

    # 1. An address typed in.
    battery = FakeBattery(h2.bank())
    async with FakeServer(battery) as server:
        result = await flow.async_init(DOMAIN, context={"source": "user"})
        assert kind(result) == "menu", result
        assert result["menu_options"] == ["discover", "manual", "cloud"]
        result = await flow.async_configure(result["flow_id"], {"next_step_id": "manual"})
        assert kind(result) == "form" and result["step_id"] == "manual", result
        result = await flow.async_configure(result["flow_id"], {
            "host": "127.0.0.1", "port": 1, "transport": "modbus_tcp", "slave": 1,
        })
        assert kind(result) == "form" and result["errors"] == {"base": "cannot_connect"}, result
        result = await flow.async_configure(result["flow_id"], {
            "host": "127.0.0.1", "port": server.port, "transport": "solarman_v5",
            "logger_serial": "", "slave": 1,
        })
        result = await last_step(result)
        assert kind(result) == "create_entry", result
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.title == "Pylontech Force H2", entry.title
        assert entry.unique_id == h2.SERIAL
        assert entry.data["logger_serial"] == battery.serial
        assert entry.data["transport"] == "solarman_v5"
        assert entry.options == {"send_statistics": False}
        assert entry.state is ConfigEntryState.LOADED, entry.state
        ok("manual set-up: serial learned, the statistics left unticked and stored off, "
           "entry loaded")

        devices = dr.async_entries_for_config_entry(devs, entry.entry_id)
        names = sorted(d.name for d in devices)
        assert names == ["Force H2 module 1", "Force H2 module 2", "Pylontech Force H2"], names
        stack = device(h2.SERIAL, entry.entry_id)
        assert stack.sw_version == "1.6" and stack.serial_number == h2.SERIAL
        assert stack.model == "Force H2"
        module = device(f"{h2.SERIAL}_module_1", entry.entry_id)
        assert module.via_device_id == stack.id
        ok("devices: the stack and its two modules, under it")

        s = h2.SERIAL
        soc = state("sensor", f"{s}_soc")
        assert soc.state == "33", soc
        assert soc.attributes["friendly_name"] == "Pylontech Force H2 State of charge", soc
        assert state("sensor", f"{s}_voltage").state == "196.5"
        assert state("sensor", f"{s}_cycles").state == "679"
        assert state("sensor", f"{s}_soh").state == "97"
        assert state("sensor", f"{s}_state").state == "idle"
        assert state("sensor", f"{s}_charge_total").state == "4942.0"
        high = state("sensor", f"{s}_cell_voltage_max")
        assert high.state == "3.276"
        assert (high.attributes["module"], high.attributes["cell"]) == (1, 4)
        assert state("sensor", f"{s}_cell_voltage_spread").state == "3"
        assert state("binary_sensor", f"{s}_fully_charged").state == "off"
        cell = state("sensor", f"{s}_m1_cell_1_voltage")
        assert cell.state == "3.276", cell
        assert cell.attributes["friendly_name"] == "Force H2 module 1 Cell 1 voltage", cell
        assert state("sensor", f"{s}_m2_voltage").state == "98.24"
        assert state("sensor", f"{s}_m2_temperature").state == "27.2"
        temp = ents.async_get(entity_id("sensor", f"{s}_m2_cell_1_temperature"))
        assert temp.disabled_by is er.RegistryEntryDisabler.INTEGRATION, temp
        mine = er.async_entries_for_config_entry(ents, entry.entry_id)
        cells_v = [e for e in mine if CELL_UNIQUE_ID.search(e.unique_id)
                   and e.unique_id.endswith("_voltage")]
        assert len(cells_v) == 60, len(cells_v)
        ok(f"entities: {len(mine)}, the real dump's values, 60 cell voltages, names translated")

        from homeassistant.helpers.translation import async_get_translations

        sv = await async_get_translations(hass, "sv", "entity", [DOMAIN])
        prefix = f"component.{DOMAIN}.entity.sensor"
        assert sv[f"{prefix}.soc.name"] == "Laddningsnivå", sv.get(f"{prefix}.soc.name")
        assert sv[f"{prefix}.state.state.discharging"] == "Laddar ur"
        assert sv[f"{prefix}.cell_voltage.name"] == "Cell {cell} spänning"
        sv_devices = await async_get_translations(hass, "sv", "device", [DOMAIN])
        assert sv_devices[f"component.{DOMAIN}.device.module.name"] == "{model} modul {number}"
        ok("the Swedish names load")

        # 2. Missed polls.
        coordinator = entry.runtime_data
        coordinator.transport.timeout = 0.5
        battery.silent = True
        for poll in (1, 2):
            await coordinator.async_refresh()
            await hass.async_block_till_done()
            assert state("sensor", f"{s}_soc").state == "33", f"poll {poll}"
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert state("sensor", f"{s}_soc").state == "unavailable"
        battery.silent = False
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert state("sensor", f"{s}_soc").state == "33"
        assert coordinator.failures_total == 3
        ok("two missed polls keep the reading, the third makes it unavailable, then back")

        # 2b. The energy counters: a wrong reading held back, the day's reset
        # believed once three readings agree, a missed poll's repeat of the last
        # reading not counted as one of them, and a lifetime counter never down.
        def counter(offset: int, value: int) -> None:
            for base in (0x1100, 0x1400):
                battery.bank[base + offset] = value >> 16
                battery.bank[base + offset + 1] = value & 0xFFFF

        async def poll(key: str = "charge_today") -> str:
            await coordinator.async_refresh()
            await hass.async_block_till_done()
            return state("sensor", f"{s}_{key}").state

        assert state("sensor", f"{s}_charge_today").state == "2.652"
        counter(0x23, 1000)  # one wrong lower reading mid-day
        assert await poll() == "2.652"
        counter(0x23, 2700)
        assert await poll() == "2.7"
        counter(0x23, 0)  # the BMS's midnight
        assert await poll() == "2.7"
        battery.silent = True
        assert await poll() == "2.7"
        battery.silent = False
        counter(0x23, 10)
        assert await poll() == "2.7"
        counter(0x23, 20)
        assert await poll() == "0.02"
        counter(0x2B, 4000)
        for _ in range(4):
            assert await poll("charge_total") == "4942.0"
        counter(0x2B, 4942)
        ok("energy counters: a wrong reading held, the day's reset believed after three "
           "agreeing readings, a lifetime total never down")

        # 3. The options.
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert kind(result) == "form" and result["step_id"] == "init", result
        result = await hass.config_entries.options.async_configure(result["flow_id"], {
            "scan_interval": 15, "cell_data": False, "send_statistics": False,
        })
        assert kind(result) == "create_entry", result
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED
        assert entry.runtime_data.update_interval.total_seconds() == 15
        mine = er.async_entries_for_config_entry(ents, entry.entry_id)
        assert not [e for e in mine if CELL_UNIQUE_ID.search(e.unique_id)], "cell entities left"
        assert not ents.async_get_entity_id("sensor", DOMAIN, f"{s}_m1_cell_voltage_spread")
        assert state("sensor", f"{s}_m1_voltage").state == "98.25"
        assert state("sensor", f"{s}_cell_voltage_max").state == "3.276"
        assert not [r for r in battery.requests[-6:] if r[0] >= 0x1500]
        ok("options: interval 15 s, cell data off, the cells' entities removed")

        # 3b. The dashboard strategy: no box under Configure, nothing written
        # to Lovelace, and the websocket command the strategy asks drawing the
        # battery's current entities.
        from homeassistant.components import websocket_api

        from custom_components.pylontech_easyconf import dashboard
        from custom_components.pylontech_easyconf.const import STRATEGY_URL

        async def save_options(**changes) -> None:
            form = await hass.config_entries.options.async_init(entry.entry_id)
            assert "dashboard" not in form["data_schema"].schema, form["data_schema"].schema
            done = await hass.config_entries.options.async_configure(form["flow_id"], {
                "scan_interval": 15, "cell_data": False, "send_statistics": False, **changes,
            })
            assert kind(done) == "create_entry", done
            await hass.async_block_till_done()
            assert entry.state is ConfigEntryState.LOADED

        handler, _schema = hass.data[websocket_api.DOMAIN][dashboard.WS_DASHBOARD]

        async def strategy(lang: str | None = "en") -> dict:
            # The command answers from a task of its own: it reads the
            # integration's translations in the language asked for first.
            answers: list = []
            connection = type("Connection", (), {
                "send_result": lambda self, msg_id, result: answers.append(result),
                "send_error": lambda self, msg_id, code, message: answers.append(
                    ("error", code, message))})()
            handler(hass, connection, {"id": 1, "type": dashboard.WS_DASHBOARD,
                                       **({"language": lang} if lang else {})})
            for _ in range(200):
                if answers:
                    break
                await asyncio.sleep(0.025)
            assert len(answers) == 1 and isinstance(answers[0], dict), answers
            return answers[0]

        async def tabs() -> list[str]:
            return [v.get("path") for v in (await strategy())["views"]]

        def card_names(built: dict) -> dict:
            # The tiles and the state of charge's gauge: every card of one entity.
            return {c["entity"]: c.get("name") for view in built["views"]
                    for section in view.get("sections", []) for c in section["cards"]
                    if "entity" in c}

        await save_options()
        assert await tabs() == ["overview", "modules"]  # cell data is off
        built = await strategy()
        status = built["views"][0]["sections"][0]["cards"]
        assert status[0]["heading"] == "Pylontech Force H2", status[0]
        assert status[1]["entity"] == entity_id("sensor", f"{s}_soc"), status[1]
        assert status[1]["name"] == "State of charge", status[1]
        assert status[2] == {"type": "tile", "entity": entity_id("sensor", f"{s}_state"),
                             "name": "State", "grid_options": {"columns": 6}}, status[2]
        module = built["views"][1]["sections"][1]["cards"]
        assert module[0]["heading"] == "Force H2 module 1", module[0]
        assert module[1]["entity"] == entity_id("sensor", f"{s}_m1_voltage"), module[1]
        # Names in the profile's language, from the integration's own
        # translations, whatever language the server runs in; the dashboard's
        # short labels where a name would be cut off on half a row.
        energy_left = entity_id("sensor", f"{s}_remaining_energy")
        for lang, title, soc_name, module_1, short in (
                ("sv", "Översikt", "Laddningsnivå", "Force H2 modul 1", "Energi kvar"),
                ("de-CH", "Übersicht", "Ladezustand", "Force H2 Modul 1", "Restenergie"),
                ("fr", "Aperçu", "État de charge", "Force H2 module 1", "En réserve"),
                ("es-419", "Resumen", "Estado de carga", "Force H2 módulo 1", "En reserva"),
                ("pt-BR", "Visão geral", "Estado de carga", "Force H2 módulo 1", "Em reserva"),
                ("it", "Overview", "State of charge", "Force H2 module 1", "Energy left")):
            spoken = await strategy(lang)
            assert spoken["views"][0]["title"] == title, (lang, spoken["views"][0])
            names = card_names(spoken)
            assert names[entity_id("sensor", f"{s}_soc")] == soc_name, (lang, names)
            assert names[energy_left] == short, (lang, names)
            heading = spoken["views"][1]["sections"][1]["cards"][0]["heading"]
            assert heading == module_1, (lang, heading)
        await save_options(cell_data=True)  # a reload, and the cells with it
        assert await tabs() == ["overview", "modules", "cells"]
        cells = (await strategy())["views"][2]["sections"]
        assert len(cells) == 2 and len(cells[0]["cards"][1]["entities"]) == 30, cells[0]
        assert cells[0]["cards"][1]["entities"][0] == {
            "entity": entity_id("sensor", f"{s}_m1_cell_1_voltage"), "name": "1"}
        await save_options()  # cell data off as before
        lovelace = hass.data["lovelace"]
        boards = getattr(lovelace, "dashboards", None) or lovelace.get("dashboards", {})
        assert "pylontech-easyconf" not in boards, list(boards)
        routes = {getattr(r, "canonical", "") for r in hass.http.app.router.resources()}
        assert STRATEGY_URL in routes, sorted(routes)
        ok("dashboard strategy: no box under Configure, nothing written to Lovelace, the "
           "websocket command draws the battery's current entities, cells with cell data, "
           "names in sv/de/fr/es/pt and English otherwise")

        # 3c. An entry from before the statistics were asked for (minor
        # version 1) keeps the choice it ran with; a stored choice stays.
        stored = dict(entry.options)
        for old, expected in (({}, True), ({"send_statistics": False}, False)):
            assert await hass.config_entries.async_unload(entry.entry_id)
            await hass.async_block_till_done()
            hass.config_entries.async_update_entry(
                entry, minor_version=1,
                options={**{k: v for k, v in stored.items() if k != "send_statistics"},
                         "dashboard": True, **old})
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            assert entry.state is ConfigEntryState.LOADED
            assert entry.minor_version == 2
            assert entry.options["send_statistics"] is expected, entry.options
            assert "dashboard" not in entry.options, entry.options
        hass.config_entries.async_update_entry(entry, options=stored)
        await hass.async_block_till_done()
        assert entry.options["send_statistics"] is False
        ok("migration: an entry of minor version 1 keeps the statistics it ran with, a stored "
           "choice stays, and the old dashboard option is dropped")

        # 4. The diagnostics, after a poll that failed: its error text names
        # the address, which the file must not.
        coordinator = entry.runtime_data
        coordinator.transport.timeout = 0.5
        battery.silent = True
        await coordinator.async_refresh()
        battery.silent = False
        assert "127.0.0.1" in coordinator.last_error, coordinator.last_error
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        diag = await async_get_config_entry_diagnostics(hass, entry)
        text = json.dumps(diag, default=str)
        assert "127.0.0.1" not in text
        assert h2.SERIAL not in text and str(battery.serial) not in text
        assert diag["reading"]["soc"] == 33
        assert diag["connection"]["transport"]["kind"] == "solarman_v5"
        assert "REDACTED" in diag["connection"]["last_error"], diag["connection"]
        assert diag["summary_blocks"]["0x1100"] == diag["reading"]["raw"]["summary"]
        assert len(diag["summary_blocks"]["0x1400"]) == 64
        ok("diagnostics: the reading, the connection and both summary blocks, no address "
           "and no serial")

        # 5. Reconfigure, and the same battery again.
        result = await flow.async_init(DOMAIN, context={"source": "reconfigure",
                                                        "entry_id": entry.entry_id})
        assert kind(result) == "form" and result["step_id"] == "reconfigure", result
        result = await flow.async_configure(result["flow_id"], {
            "host": "127.0.0.1", "port": server.port, "transport": "auto",
            "logger_serial": str(battery.serial), "slave": 1,
        })
        assert kind(result) == "abort" and result["reason"] == "reconfigure_successful", result
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED
        result = await flow.async_init(DOMAIN, context={"source": "user"})
        result = await flow.async_configure(result["flow_id"], {"next_step_id": "manual"})
        result = await flow.async_configure(result["flow_id"], {
            "host": "127.0.0.1", "port": server.port, "transport": "solarman_v5",
            "slave": 1,
        })
        assert kind(result) == "abort" and result["reason"] == "already_configured", result
        ok("reconfigure to the same battery, and the same battery not set up twice")

        transport = entry.runtime_data.transport
        assert transport.connected
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        assert not transport.connected
        # Removed too: the search below skips loggers at an address already set
        # up, and every fake here is at 127.0.0.1.
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        assert not er.async_entries_for_config_entry(ents, entry.entry_id)
        assert not dr.async_entries_for_config_entry(devs, entry.entry_id)
        ok("unloaded with the connection closed, removed with its devices and entities")
        empty = (await strategy())["views"]
        assert len(empty) == 1, empty
        assert "No Pylontech Easyconf battery" in empty[0]["cards"][0]["content"], empty
        ok("dashboard strategy: a note when no battery is left")

    # 6. The network search, and DHCP. First the broadcast addresses Home
    # Assistant's network integration gives, unpatched.
    targets = await config_flow._broadcast_targets(hass)
    assert targets and all(t.count(".") == 3 for t in targets), targets
    ok(f"broadcast addresses from Home Assistant's network integration: {len(targets)}")
    if port_free(8899) and port_free(48899, socket.SOCK_DGRAM):
        h3_battery = FakeBattery(h3.bank(), serial=3512345678)
        loop = asyncio.get_running_loop()

        class Responder(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                self.transport = transport

            def datagram_received(self, data, addr):
                self.transport.sendto(b"127.0.0.1,E8FDF8000003,3512345678", addr)

        udp, _ = await loop.create_datagram_endpoint(Responder, local_addr=("127.0.0.1", 48899))

        async def loopback(_hass):
            return ["127.0.0.1"]

        async def no_hosts(_hass):
            return []

        # The greeting goes to the loopback responder, and the port scan is
        # kept off the network this runs on.
        config_flow._broadcast_targets = loopback
        config_flow._scan_hosts = no_hosts
        server = FakeServer(h3_battery)
        server.server = await asyncio.start_server(server._client, "127.0.0.1", 8899)
        try:
            # Home Assistant saw the logger by DHCP first, and that discovery is
            # waiting for a yes when the owner searches by hand: the search must
            # still set the battery up, and the discovery must go.
            result = await flow.async_init(DOMAIN, context={"source": "dhcp"}, data=DhcpServiceInfo(
                ip="127.0.0.1", hostname="lsw3", macaddress="e8fdf8000003"))
            assert kind(result) == "form" and result["step_id"] == "dhcp_confirm", result
            waiting = result["flow_id"]
            result = await flow.async_init(DOMAIN, context={"source": "user"})
            result = await flow.async_configure(result["flow_id"], {"next_step_id": "discover"})
            assert kind(result) == "form" and result["step_id"] == "pick", result
            assert result["description_placeholders"]["count"] == "1"
            result = await flow.async_configure(result["flow_id"], {"battery": "0"})
            result = await last_step(result, False)
            assert kind(result) == "create_entry", result
            await hass.async_block_till_done()
            h3_entry = result["result"]
            assert waiting not in [f["flow_id"] for f in flow.async_progress()], "discovery left"
            assert h3_entry.title == "Pylontech Force H3"
            assert h3_entry.data["mac"] == "e8:fd:f8:00:00:03"
            assert h3_entry.data["port"] == 8899
            assert h3_entry.state is ConfigEntryState.LOADED
            t = h3.SERIAL
            coldest = state("sensor", f"{t}_cell_temperature_min")
            assert coldest.state == "-1.5" and coldest.attributes["module"] == 2
            assert coldest.attributes["cell"] == 5
            assert state("sensor", f"{t}_m3_cell_32_voltage").state == "3.342"
            assert state("sensor", f"{t}_state").state == "charging"
            mine = er.async_entries_for_config_entry(ents, h3_entry.entry_id)
            cells = [e for e in mine if CELL_UNIQUE_ID.search(e.unique_id)
                     and e.unique_id.endswith("_voltage")]
            assert len(cells) == 96, len(cells)
            stack = device(t, h3_entry.entry_id)
            assert ("mac", "e8:fd:f8:00:00:03") in stack.connections
            ok("network search with a DHCP discovery waiting: a Force H3 with 96 cells set up by "
               "name, the discovery closed")

            result = await flow.async_init(DOMAIN, context={"source": "dhcp"}, data=DhcpServiceInfo(
                ip="127.0.0.1", hostname="lsw3", macaddress="e8fdf8000003"))
            assert kind(result) == "abort" and result["reason"] == "already_configured", result
            result = await flow.async_init(DOMAIN, context={"source": "dhcp"}, data=DhcpServiceInfo(
                ip="127.0.0.1", hostname="lsw3", macaddress="e8fdf8000009"))
            assert kind(result) == "abort" and result["reason"] == "already_configured", result
            result = await flow.async_init(DOMAIN, context={"source": "user"})
            result = await flow.async_configure(result["flow_id"], {"next_step_id": "discover"})
            assert kind(result) == "form" and result["step_id"] == "discover_none", result
            result = await flow.async_configure(result["flow_id"], {})
            assert kind(result) == "form" and result["step_id"] == "manual", result
            flow.async_abort(result["flow_id"])
            ok("DHCP for a known logger, by MAC and by serial; a search with nothing new")
            assert await hass.config_entries.async_unload(h3_entry.entry_id)
            # Removed, so the next step can use the same address and port.
            await hass.config_entries.async_remove(h3_entry.entry_id)
        finally:
            udp.close()
            await server.close()

        # 6b. A Modbus TCP gateway on 8899 that answers no greeting, as the
        # Elfin module on one Force H3 does: DHCP must recognise its MAC and
        # find the battery in Modbus TCP, and the search must find it by the
        # port scan alone.
        gw_battery = FakeBattery(h2.bank(), kind="modbus_tcp")
        gateway = FakeServer(gw_battery)
        gateway.server = await asyncio.start_server(gateway._client, "127.0.0.1", 8899)

        async def no_targets(_hass):
            return []

        config_flow._broadcast_targets = no_targets
        config_flow._scan_hosts = loopback
        try:
            result = await flow.async_init(DOMAIN, context={"source": "dhcp"}, data=DhcpServiceInfo(
                ip="127.0.0.1", hostname="elfin-ee11", macaddress="74e9d8ecfe57"))
            assert kind(result) == "form" and result["step_id"] == "dhcp_confirm", result
            assert result["description_placeholders"]["name"] == "Pylontech Force H2"
            waiting = result["flow_id"]
            result = await flow.async_init(DOMAIN, context={"source": "user"})
            result = await flow.async_configure(result["flow_id"], {"next_step_id": "discover"})
            assert kind(result) == "form" and result["step_id"] == "pick", result
            labels = [o["label"] for o in result["data_schema"].schema["battery"].config["options"]]
            assert labels == ["Pylontech Force H2, 127.0.0.1:8899 (modbus tcp)"], labels
            result = await flow.async_configure(result["flow_id"], {"battery": "0"})
            result = await last_step(result, False)
            assert kind(result) == "create_entry", result
            await hass.async_block_till_done()
            gw_entry = result["result"]
            assert (gw_entry.data["transport"], gw_entry.data["port"]) == ("modbus_tcp", 8899)
            assert "mac" not in gw_entry.data
            assert waiting not in [f["flow_id"] for f in flow.async_progress()]
            assert gw_entry.state is ConfigEntryState.LOADED
            assert state("sensor", f"{h2.SERIAL}_soc").state == "33"
            ok("a Modbus TCP gateway that answers no greeting: DHCP knows its MAC, the port scan "
               "finds it, the battery reads in Modbus TCP")
            assert await hass.config_entries.async_unload(gw_entry.entry_id)
            await hass.config_entries.async_remove(gw_entry.entry_id)
            await hass.async_block_till_done()

            # The same gateway set up from its DHCP discovery, the box ticked.
            result = await flow.async_init(DOMAIN, context={"source": "dhcp"}, data=DhcpServiceInfo(
                ip="127.0.0.1", hostname="elfin-ee11", macaddress="74e9d8ecfe57"))
            assert kind(result) == "form" and result["step_id"] == "dhcp_confirm", result
            result = await flow.async_configure(result["flow_id"], {})
            result = await last_step(result, True)
            assert kind(result) == "create_entry", result
            await hass.async_block_till_done()
            dhcp_entry = result["result"]
            assert dhcp_entry.options == {"send_statistics": True}, dhcp_entry.options
            assert dhcp_entry.data["mac"] == "74:e9:d8:ec:fe:57"
            assert dhcp_entry.state is ConfigEntryState.LOADED
            ok("DHCP: confirmed, then the statistics ticked and stored on")
            assert await hass.config_entries.async_unload(dhcp_entry.entry_id)
            await hass.config_entries.async_remove(dhcp_entry.entry_id)
            await hass.async_block_till_done()
        finally:
            await gateway.close()
    else:
        print("smoke   skip  network search and DHCP: port 8899 or 48899 is taken here")

    # 6c. A second tower: its BMS on Modbus address 2 behind its own logger,
    # set up through the address step with the field left at 1, as an owner
    # of three towers did before finding the field (issue #1).
    tower = FakeBattery(h3.bank(), serial=3700000002, slave=2)
    async with FakeServer(tower) as server:
        result = await flow.async_init(DOMAIN, context={"source": "user"})
        result = await flow.async_configure(result["flow_id"], {"next_step_id": "manual"})
        result = await flow.async_configure(result["flow_id"], {
            "host": "127.0.0.1", "port": server.port, "transport": "solarman_v5",
            "logger_serial": "", "slave": 1,
        })
        result = await last_step(result, False)
        assert kind(result) == "create_entry", result
        await hass.async_block_till_done()
        tower_entry = result["result"]
        assert tower_entry.data["slave"] == 2, tower_entry.data
        assert tower_entry.data["logger_serial"] == tower.serial
        assert tower_entry.state is ConfigEntryState.LOADED
        assert state("sensor", f"{h3.SERIAL}_state").state == "charging"
        assert set(tower.slaves_asked) == {1, 2}
        ok("a second tower on Modbus address 2, found with the field left at 1")
        assert await hass.config_entries.async_unload(tower_entry.entry_id)
        await hass.config_entries.async_remove(tower_entry.entry_id)
        await hass.async_block_till_done()

    # 7. The cloud.
    async with FakeSolarman() as fake:
        cloud.BASE_URL = fake.url
        result = await flow.async_init(DOMAIN, context={"source": "user"})
        result = await flow.async_configure(result["flow_id"], {"next_step_id": "cloud"})
        assert kind(result) == "form" and result["step_id"] == "cloud", result
        result = await flow.async_configure(result["flow_id"], {
            "app_id": APP_ID, "app_secret": APP_SECRET, "account": ACCOUNT,
            "password": "fel",
        })
        assert kind(result) == "form" and result["errors"] == {"base": "invalid_auth"}, result
        result = await flow.async_configure(result["flow_id"], {
            "app_id": APP_ID, "app_secret": APP_SECRET, "account": ACCOUNT,
            "password": PASSWORD,
        })
        result = await last_step(result, False)
        assert kind(result) == "create_entry", result
        await hass.async_block_till_done()
        c_entry = result["result"]
        assert c_entry.unique_id == BATTERY_SN and c_entry.title == "Pylontech Force H2 (Solarman)"
        assert "password" not in c_entry.data and len(c_entry.data["password_sha256"]) == 64
        assert PASSWORD not in json.dumps(dict(c_entry.data))
        assert c_entry.options == {"send_statistics": False, "scan_interval": 300}, c_entry.options
        assert c_entry.state is ConfigEntryState.LOADED
        b = BATTERY_SN
        assert state("sensor", f"{b}_soc").state == "57"
        assert state("sensor", f"{b}_state").state == "discharging"
        assert state("sensor", f"{b}_m2_temperature").state == "27.2"
        extra = state("sensor", f"{b}_cloud_MAX_CV1")
        assert extra.state == "3.281" and extra.attributes["unit_of_measurement"] == "V", extra
        assert state("sensor", f"{b}_cloud_B_ST1").state == "Normal"
        assert c_entry.runtime_data.update_interval.total_seconds() == 300
        ok("cloud: the battery found on the account, its values, only the password's hash kept")

        fake.expire_token = True
        fake.refuse_login = True
        await c_entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        reauth = [f for f in flow.async_progress_by_handler(DOMAIN)
                  if f["context"]["source"] == "reauth"]
        assert len(reauth) == 1, flow.async_progress_by_handler(DOMAIN)
        fake.refuse_login = False
        result = await flow.async_configure(reauth[0]["flow_id"], {
            "app_secret": APP_SECRET, "password": PASSWORD,
        })
        assert kind(result) == "abort" and result["reason"] == "reauth_successful", result
        await hass.async_block_till_done()
        assert c_entry.state is ConfigEntryState.LOADED
        assert state("sensor", f"{b}_soc").state == "57"
        ok("cloud: a refused login asks for the password again, and the new one works")
        assert await hass.config_entries.async_unload(c_entry.entry_id)
        await hass.async_block_till_done()

    left = [e.title for e in hass.config_entries.async_entries(DOMAIN)
            if e.state is ConfigEntryState.LOADED]
    assert not left, left
    ok("every entry unloaded")


async def main() -> int:
    import homeassistant.const as ha_const

    print(f"Home Assistant {ha_const.__version__}, Python {sys.version.split()[0]}")
    capture = Capture()
    logging.getLogger().addHandler(capture)
    logging.getLogger().setLevel(logging.INFO)
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as config_dir:
        hass = await boot(config_dir)
        try:
            await asyncio.wait_for(run(hass, failures), 240)
        except Exception:
            print(f"smoke   FAIL  {traceback.format_exc()}", flush=True)
            failures.append("a step failed, above")
        finally:
            await asyncio.wait_for(hass.async_stop(force=True), 60)
    expected = (
        "which has not been tested by Home Assistant",
        # Home Assistant's own line when the deliberate outage in step 2 makes
        # the third poll fail.
        "Error fetching pylontech_easyconf Pylontech Force H2 data",
        # And when step 7 refuses the login on purpose.
        "Authentication failed while fetching pylontech_easyconf Pylontech Force H2 (Solarman)",
    )
    loud = [r for r in capture.records
            if ("pylontech" in r.name or "pylontech" in r.getMessage())
            and not any(e in r.getMessage() for e in expected)]
    for record in loud:
        print(f"log     {record.levelname:7} {record.name}: {record.getMessage().splitlines()[0]}")
    if loud:
        failures.append(f"{len(loud)} warnings or errors about the integration in the log")
    for failure in failures:
        print(f"smoke   FAIL  {failure}")
    print("smoke   " + ("FAILED" if failures else "passed"))
    return 1 if failures else 0


if __name__ == "__main__":
    code = asyncio.run(main())
    # Home Assistant on Homebrew's Python 3.14 crashes in the interpreter's
    # shutdown once it has loaded its C extensions, after all of the above
    # has run and printed. The exit code is the smoke's.
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
