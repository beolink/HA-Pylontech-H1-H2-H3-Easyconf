#!/usr/bin/env python3
"""Write strings.json and the translations from the texts below.

strings.json and translations/en.json are the English texts, the same file
twice as Home Assistant wants it; translations/sv.json is the Swedish, and
German, French, Spanish and Portuguese (OTHER) each a file of their own. Kept
in one place so the three never drift apart: change a text here and run

    python3 scripts/build_strings.py

``--check`` exits non-zero when the files on disk differ from what this
script would write, which is what the tests run.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "pylontech_easyconf"

STATS = {
    "en": (
        "We ask for it: the report is the quickest way for us to rule out sources of faults and "
        "to tune how the integration reads and works out its values, and it is much appreciated. "
        "One report per day to {endpoint}: the integration's version, Home Assistant's version "
        "and installation type, the country you configured in Home Assistant, an approximate "
        "position rounded to about 11 km, the battery family (Force H1, H2 or H3), how it is "
        "reached (Wi-Fi or LAN module, Modbus TCP, RS485 converter or the Solarman cloud), how "
        "many modules and cells per module it has, its firmware, whether cell data is read, and "
        "how many polls failed since the last report. No reading: no voltage, no charge, no "
        "temperature. Never a name, an address, an exact position, a serial number or an entity "
        "name, and your IP address is not stored. It also sends a random id created when the "
        "integration was installed, so that the daily reports can be kept apart and erased on "
        "request (the server keeps it only as a hash, and it says nothing about who you are), a "
        "hash that links the beolink plugins running on the same Home Assistant, how many warnings "
        "and errors the integration logged since the previous report, and whether it is running or "
        "waiting to start again, never the messages themselves or the reason. Switching this off "
        "stops the reporting, and the installation is marked as having stopped. What has already "
        "been sent stays: it is anonymous, carries no free text and is stored per day, and which "
        "installations have existed is what the statistics are for. Erasure on request, from "
        "whoever runs the service. The full list: {privacy_url}"
    ),
    "sv": (
        "Vi ber om den: rapporten är det snabbaste sättet för oss att utesluta felkällor och "
        "finjustera hur integrationen läser och räknar fram sina värden, och den uppskattas mycket. "
        "En rapport per dygn till {endpoint}: integrationens version, Home Assistants version och "
        "installationstyp, landet du angett i Home Assistant, en ungefärlig position avrundad till "
        "ungefär 11 km, batteriets familj (Force H1, H2 eller H3), hur det nås (wifi- eller "
        "LAN-modul, Modbus TCP, RS485-omvandlare eller Solarman-molnet), hur många moduler och "
        "celler per modul det har, dess firmware, om celldata läses och hur många avläsningar som "
        "misslyckats sedan förra rapporten. Inga mätvärden: ingen spänning, ingen laddning, ingen "
        "temperatur. Aldrig ett namn, en adress, en exakt position, ett serienummer eller ett "
        "entitetsnamn, och din IP-adress sparas inte. Dessutom skickas ett slumpat id som skapas vid "
        "installationen, så att dygnsrapporterna kan hållas isär och raderas på begäran (servern "
        "sparar det bara som en hash, och det säger inget om vem du är), en hash som knyter ihop "
        "beolinks tillägg på samma Home Assistant, hur många varningar och fel integrationen loggat "
        "sedan förra rapporten, och om den är igång eller väntar på att starta igen, aldrig själva "
        "meddelandena eller skälet. Stänger du av den slutar rapporteringen, och installationen "
        "märks som avanmäld. Det som redan skickats står kvar: det är anonymt, bär ingen fritext och "
        "lagras per dygn, och vilka anläggningar som funnits är det statistiken är till för. "
        "Radering på begäran, av den som driver tjänsten. Hela listan: {privacy_url}"
    ),
}

#: The last step of every set-up, which asks with the box unticked.
STATS_SETUP = {
    "en": (
        "We ask you to tick the box: the anonymous daily report is the quickest way for us to rule "
        "out as many sources of faults as possible and to tune how the integration reads and works "
        "out its values on each battery family, connection and firmware. It is much appreciated. "
        "The box is unticked: nothing is sent unless you tick it, and you can change it later "
        "under Configure.\n\nWhat it holds: one report a day to {endpoint}, telling us which "
        "versions, models and set-ups are in use and how many warnings and errors the integration "
        "logged, never what they said. The report holds the integration's and Home Assistant's "
        "versions and installation type, the country you configured in Home Assistant, an "
        "approximate position rounded to about 11 km, the battery family (Force H1, H2 or H3), how "
        "it is reached (Wi-Fi or LAN module, Modbus TCP, RS485 converter or the Solarman cloud), "
        "how many modules and cells per module it has, its firmware, whether cell data is read, "
        "how many polls failed since the last report and a random id for this installation, but "
        "no reading: no voltage, no charge, no temperature.\n\nNever a name, an address, an exact "
        "position, a serial number or an entity name, and your IP address is not stored. "
        "Unticking it later stops the reports; what was already sent stays, anonymous and per "
        "day, and is erased on request. The full list: {privacy_url}"
    ),
    "sv": (
        "Vi ber dig kryssa i rutan: den anonyma dygnsrapporten är det snabbaste sättet för oss att "
        "utesluta så många felkällor som möjligt och att finjustera hur integrationen läser och "
        "räknar fram sina värden för varje batterifamilj, anslutning och firmware. Det uppskattas "
        "mycket. Rutan är tom: ingenting skickas om du inte kryssar i den, och du kan ändra det "
        "senare under Konfigurera.\n\nVad den innehåller: en rapport per dygn till {endpoint}, "
        "som visar vilka versioner, modeller och uppsättningar som används och hur många "
        "varningar och fel integrationen loggat, aldrig vad de sa. Rapporten innehåller "
        "integrationens och Home Assistants versioner och installationstyp, landet du angett i "
        "Home Assistant, en ungefärlig position avrundad till ungefär 11 km, batteriets familj "
        "(Force H1, H2 eller H3), hur det nås (wifi- eller LAN-modul, Modbus TCP, "
        "RS485-omvandlare eller Solarman-molnet), hur många moduler och celler per modul det har, "
        "dess firmware, om celldata läses, hur många avläsningar som misslyckats sedan förra "
        "rapporten och ett slumpat id för installationen, men inga mätvärden: ingen spänning, "
        "ingen laddning, ingen temperatur.\n\nAldrig namn, adress, exakt position, serienummer "
        "eller entitetsnamn, och din IP-adress sparas inte. Kryssar du ur den senare slutar "
        "rapporterna; det som redan skickats står kvar, anonymt och per dygn, och raderas på "
        "begäran. Hela listan: {privacy_url}"
    ),
}

STATS_LABEL = {"en": "Send anonymous usage statistics", "sv": "Skicka anonym användningsstatistik"}

ERRORS = {
    "en": {
        "cannot_connect": "Nothing answered at that address and port. Check the address, and that Home Assistant can reach that network.",
        "no_battery": "The module answered, but no Pylontech BMS answered behind it. Is the battery switched on? In a system of several towers each tower's BMS has a Modbus address of its own: left at 1, the addresses 1 to 8 are tried; any other address is tried alone.",
        "not_pylontech": "A device answered and named itself as something other than a Pylontech BMS, the logger of an inverter, say.",
        "invalid_serial": "The logger's serial number is digits only. Leave it empty to have it read from the logger.",
        "invalid_auth": "Solarman refused the app id, the app secret or the account.",
        "cloud_unreachable": "The Solarman cloud did not answer. Try again in a while.",
        "no_cloud_battery": "The account has no battery in the Solarman cloud.",
    },
    "sv": {
        "cannot_connect": "Inget svarade på den adressen och porten. Kontrollera adressen och att Home Assistant når det nätet.",
        "no_battery": "Modulen svarade, men ingen Pylontech-BMS svarade bakom den. Är batteriet påslaget? I ett system med flera torn har varje torns BMS en egen Modbus-adress: står fältet på 1 provas adresserna 1 till 8, en annan adress provas ensam.",
        "not_pylontech": "En enhet svarade och angav sig vara något annat än en Pylontech-BMS, till exempel loggaren till en växelriktare.",
        "invalid_serial": "Loggarens serienummer består bara av siffror. Lämna fältet tomt så läses det från loggaren.",
        "invalid_auth": "Solarman godtog inte app-id, app-hemlighet eller kontot.",
        "cloud_unreachable": "Solarman-molnet svarade inte. Försök igen om en stund.",
        "no_cloud_battery": "Kontot har inget batteri i Solarman-molnet.",
    },
}

ABORTS = {
    "en": {
        "already_configured": "This battery is already set up.",
        "already_in_progress": "This battery is already being set up.",
        "not_pylontech": "No Pylontech battery answered at this address.",
        "reauth_successful": "The new credentials work.",
        "reconfigure_successful": "The battery's new address is saved.",
        "another_battery": "A different battery answered at that address than the one set up here.",
        "reconfigure_cloud": "A battery read through the cloud has no address to change. If the password or secret changed, Home Assistant asks for them by itself.",
    },
    "sv": {
        "already_configured": "Det här batteriet är redan konfigurerat.",
        "already_in_progress": "Det här batteriet håller redan på att konfigureras.",
        "not_pylontech": "Inget Pylontech-batteri svarade på den här adressen.",
        "reauth_successful": "De nya uppgifterna fungerar.",
        "reconfigure_successful": "Batteriets nya adress är sparad.",
        "another_battery": "Ett annat batteri svarade på adressen än det som är konfigurerat här.",
        "reconfigure_cloud": "Ett batteri som läses via molnet har ingen adress att ändra. Har lösenordet eller hemligheten ändrats frågar Home Assistant efter dem av sig själv.",
    },
}

MANUAL_DATA = {
    "en": {
        "host": "Address",
        "port": "Port",
        "transport": "Protocol",
        "logger_serial": "Logger serial number (optional)",
        "slave": "Modbus address of the BMS",
    },
    "sv": {
        "host": "Adress",
        "port": "Port",
        "transport": "Protokoll",
        "logger_serial": "Loggarens serienummer (valfritt)",
        "slave": "BMS:ens Modbus-adress",
    },
}
MANUAL_HELP = {
    "en": {
        "host": "The IP address or name of the battery's Wi-Fi or LAN module, or of the converter on its RS485 port.",
        "port": "8899 for the Wi-Fi or LAN module (Solarman), 502 for Modbus TCP, or the converter's own port.",
        "transport": "Automatic tries Solarman, Modbus TCP and RTU over TCP in the order the port suggests.",
        "logger_serial": "Only for the Solarman protocol, and read from the logger when left empty.",
        "slave": "Left at 1, the addresses 1 to 8 are tried, which finds each tower of a system of several towers. Any other address is tried alone.",
    },
    "sv": {
        "host": "IP-adressen eller namnet på batteriets wifi- eller LAN-modul, eller på omvandlaren på dess RS485-port.",
        "port": "8899 för wifi- eller LAN-modulen (Solarman), 502 för Modbus TCP, eller omvandlarens egen port.",
        "transport": "Automatiskt provar Solarman, Modbus TCP och RTU över TCP i den ordning porten antyder.",
        "logger_serial": "Bara för Solarman-protokollet, och läses från loggaren om fältet lämnas tomt.",
        "slave": "Står den på 1 provas adresserna 1 till 8, vilket hittar varje torn i ett system med flera torn. En annan adress provas ensam.",
    },
}

CLOUD_DATA = {
    "en": {
        "app_id": "App id",
        "app_secret": "App secret",
        "account": "Account (e-mail or user name)",
        "password": "Password",
        "org_id": "Organisation id (business accounts only)",
    },
    "sv": {
        "app_id": "App-id",
        "app_secret": "App-hemlighet",
        "account": "Konto (e-post eller användarnamn)",
        "password": "Lösenord",
        "org_id": "Organisations-id (bara företagskonton)",
    },
}
CLOUD_HELP = {
    "en": {
        "password": "Only its SHA-256 hash is stored, which is what Solarman's API asks for.",
        "org_id": "Leave empty for a private SOLARMAN Smart account.",
    },
    "sv": {
        "password": "Bara dess SHA-256-hash sparas, vilket är vad Solarmans API vill ha.",
        "org_id": "Lämna tomt för ett privat SOLARMAN Smart-konto.",
    },
}


def config(lang: str) -> dict:
    stats_data = {"send_statistics": STATS_LABEL[lang]}
    en = lang == "en"
    return {
        "flow_title": "{name}",
        "step": {
            "user": {
                "title": "Pylontech Force",
                "description": (
                    "How should Home Assistant reach the battery?" if en
                    else "Hur ska Home Assistant nå batteriet?"
                ),
                "menu_options": {
                    "discover": "Search the network for the battery's Wi-Fi or LAN module" if en
                    else "Sök på nätverket efter batteriets wifi- eller LAN-modul",
                    "manual": "Enter an address" if en else "Ange en adress",
                    "cloud": "Through the Solarman cloud" if en else "Via Solarman-molnet",
                },
            },
            "discover_none": {
                "title": "No battery found" if en else "Inget batteri hittades",
                "description": (
                    "{loggers} Solarman loggers answered the search and {gateways} other addresses "
                    "took a connection on Modbus's ports 8899 and 502, and none had a Pylontech BMS "
                    "behind it that is not set up already. Next you can enter an address by hand: "
                    "that of the battery's Wi-Fi or LAN module, or of a converter on its RS485 port."
                    if en else
                    "{loggers} Solarman-loggare svarade på sökningen och {gateways} andra adresser "
                    "tog emot en anslutning på Modbus-portarna 8899 och 502, och ingen hade en "
                    "Pylontech-BMS bakom sig som inte redan är konfigurerad. Härnäst kan du ange en "
                    "adress för hand: den till batteriets wifi- eller LAN-modul, eller till en "
                    "omvandlare på dess RS485-port."
                ),
            },
            "pick": {
                "title": "Batteries found" if en else "Hittade batterier",
                "description": (
                    "{count} Pylontech batteries answered. Pick the one to set up; set up the others "
                    "the same way afterwards." if en else
                    "{count} Pylontech-batterier svarade. Välj det som ska konfigureras; de andra "
                    "konfigureras på samma sätt efteråt."
                ),
                "data": {"battery": "Battery" if en else "Batteri"},
            },
            "manual": {
                "title": "Battery address" if en else "Batteriets adress",
                "description": (
                    "The battery's control module has a Wi-Fi module (Force H2) or Wi-Fi and LAN "
                    "ports (Force H3), which answer on port 8899. A converter on the BMS's RS485 "
                    "port answers on its own port." if en else
                    "Batteriets styrenhet har en wifi-modul (Force H2) eller wifi- och LAN-portar "
                    "(Force H3), som svarar på port 8899. En omvandlare på BMS:ens RS485-port svarar "
                    "på sin egen port."
                ),
                "data": MANUAL_DATA[lang],
                "data_description": MANUAL_HELP[lang],
            },
            "dhcp_confirm": {
                "title": "{name}",
                "description": (
                    "A {name} answered at {host}. Set it up?" if en
                    else "Ett {name} svarade på {host}. Konfigurera det?"
                ),
            },
            "cloud": {
                "title": "Solarman cloud" if en else "Solarman-molnet",
                "description": (
                    "The second way in, when the battery's logger cannot be reached on the local "
                    "network. The data is at most five minutes old and has fewer values than the "
                    "local way: no single cells. Solarman's OpenAPI ({openapi_url}) needs an app id "
                    "and an app secret, which Solarman's customer service ({service_mail}) gives "
                    "out on request, besides the account you use in the SOLARMAN Smart app." if en else
                    "Andra vägen in, när batteriets loggare inte nås på det lokala nätet. Datan är "
                    "upp till fem minuter gammal och har färre värden än den lokala vägen: inga "
                    "enskilda celler. Solarmans OpenAPI ({openapi_url}) kräver ett app-id och en "
                    "app-hemlighet, som Solarmans kundtjänst ({service_mail}) lämnar ut på begäran, "
                    "utöver kontot du använder i appen SOLARMAN Smart."
                ),
                "data": CLOUD_DATA[lang],
                "data_description": CLOUD_HELP[lang],
            },
            "cloud_pick": {
                "title": "Batteries in the cloud" if en else "Batterier i molnet",
                "description": (
                    "The account has several batteries. Pick the one to set up." if en
                    else "Kontot har flera batterier. Välj det som ska konfigureras."
                ),
                "data": {"battery": "Battery" if en else "Batteri"},
            },
            "statistics": {
                "title": "Anonymous statistics" if en else "Anonym statistik",
                "description": STATS_SETUP[lang],
                "data": stats_data,
            },
            "reauth_confirm": {
                "title": "Solarman cloud" if en else "Solarman-molnet",
                "description": (
                    "Solarman no longer accepts the credentials of {account}. Enter the app secret "
                    "and the password again." if en else
                    "Solarman godtar inte längre uppgifterna för {account}. Ange app-hemligheten "
                    "och lösenordet igen."
                ),
                "data": {"app_secret": CLOUD_DATA[lang]["app_secret"],
                         "password": CLOUD_DATA[lang]["password"]},
            },
            "reconfigure": {
                "title": "Battery address" if en else "Batteriets adress",
                "description": (
                    "A new address for the same battery, for example after the module got a new "
                    "IP address." if en else
                    "En ny adress för samma batteri, till exempel när modulen fått en ny IP-adress."
                ),
                "data": MANUAL_DATA[lang],
                "data_description": MANUAL_HELP[lang],
            },
        },
        "error": ERRORS[lang],
        "abort": ABORTS[lang],
    }


def options(lang: str) -> dict:
    en = lang == "en"
    return {
        "step": {
            "init": {
                "title": "Pylontech Easyconf",
                "data": {
                    "scan_interval": "Seconds between readings" if en else "Sekunder mellan avläsningar",
                    "cell_data": "Read every cell" if en else "Läs varje cell",
                    "send_statistics": STATS_LABEL[lang],
                },
                "data_description": {
                    "scan_interval": (
                        "Locally 10 seconds at the least; the cloud has new data every five minutes."
                        if en else
                        "Lokalt minst 10 sekunder; molnet har nya data var femte minut."
                    ),
                    "cell_data": (
                        "Each cell's voltage and temperature. Off, the modules and the stack's "
                        "highest and lowest cell are still read, with far fewer requests to the logger."
                        if en else
                        "Varje cells spänning och temperatur. Avstängt läses modulerna och stapelns "
                        "högsta och lägsta cell ändå, med betydligt färre frågor till loggaren."
                    ),
                    "send_statistics": STATS[lang],
                },
            }
        }
    }


SELECTOR = {
    "en": {"auto": "Automatic", "solarman_v5": "Solarman (Wi-Fi or LAN module)",
           "modbus_tcp": "Modbus TCP", "rtu_over_tcp": "Modbus RTU over TCP (RS485 converter)"},
    "sv": {"auto": "Automatiskt", "solarman_v5": "Solarman (wifi- eller LAN-modul)",
           "modbus_tcp": "Modbus TCP", "rtu_over_tcp": "Modbus RTU över TCP (RS485-omvandlare)"},
}

WHERE = {
    "en": {"module": "Module", "cell": "Cell"},
    "sv": {"module": "Modul", "cell": "Cell"},
}

SENSORS = {
    # key: (en, sv, has the module/cell attributes)
    "soc": ("State of charge", "Laddningsnivå", False),
    "soh": ("State of health", "Batterihälsa", False),
    "voltage": ("Voltage", "Spänning", False),
    "current": ("Current", "Ström", False),
    "power": ("Power", "Effekt", False),
    "bms_temperature": ("BMS temperature", "BMS-temperatur", False),
    "cycles": ("Cycles", "Cykler", False),
    "remaining_energy": ("Remaining energy", "Kvarvarande energi", False),
    "charge_today": ("Charged today", "Laddat i dag", False),
    "discharge_today": ("Discharged today", "Urladdat i dag", False),
    "charge_total": ("Charged in total", "Laddat totalt", False),
    "discharge_total": ("Discharged in total", "Urladdat totalt", False),
    "cell_voltage_max": ("Highest cell voltage", "Högsta cellspänning", True),
    "cell_voltage_min": ("Lowest cell voltage", "Lägsta cellspänning", True),
    "cell_voltage_spread": ("Cell voltage spread", "Cellspridning", False),
    "cell_temperature_max": ("Warmest cell", "Varmaste cell", True),
    "cell_temperature_min": ("Coldest cell", "Kallaste cell", True),
    "module_voltage_max": ("Highest module voltage", "Högsta modulspänning", True),
    "module_voltage_min": ("Lowest module voltage", "Lägsta modulspänning", True),
    "module_temperature_max": ("Warmest module", "Varmaste modul", True),
    "module_temperature_min": ("Coldest module", "Kallaste modul", True),
    "charge_voltage_limit": ("Charge voltage limit", "Gräns för laddspänning", False),
    "charge_current_limit": ("Charge current limit", "Gräns för laddström", False),
    "discharge_voltage_limit": ("Discharge voltage limit", "Gräns för urladdningsspänning", False),
    "discharge_current_limit": ("Discharge current limit", "Gräns för urladdningsström", False),
    "module_count": ("Modules", "Moduler", False),
    "cell_count": ("Cells", "Celler", False),
    "module_voltage": ("Voltage", "Spänning", False),
    "module_temperature": ("Temperature", "Temperatur", False),
    "cell_voltage": ("Cell {cell} voltage", "Cell {cell} spänning", False),
    "cell_temperature": ("Cell {cell} temperature", "Cell {cell} temperatur", False),
}

STATES = {
    "en": {"charging": "Charging", "discharging": "Discharging", "idle": "Idle"},
    "sv": {"charging": "Laddar", "discharging": "Laddar ur", "idle": "Vilar"},
}


def entity(lang: str) -> dict:
    index = 0 if lang == "en" else 1
    sensors: dict[str, dict] = {}
    for key, (en, sv, where) in SENSORS.items():
        item: dict = {"name": (en, sv)[index]}
        if where:
            item["state_attributes"] = {k: {"name": v} for k, v in WHERE[lang].items()}
        sensors[key] = item
    sensors["state"] = {"name": ("State", "Läge")[index], "state": STATES[lang]}
    return {
        "sensor": dict(sorted(sensors.items())),
        "binary_sensor": {"fully_charged": {"name": ("Fully charged", "Fulladdat")[index]}},
    }


def device(lang: str) -> dict:
    return {"module": {"name": "{model} module {number}" if lang == "en" else "{model} modul {number}"}}


def build(lang: str) -> dict:
    return {
        "config": config(lang),
        "options": options(lang),
        "selector": {"transport": {"options": SELECTOR[lang]}},
        "entity": entity(lang),
        "device": device(lang),
    }


# The other languages: each a table of its own texts, put into the shape the
# English ones are built in by _translation(). A text added in English and
# missing in a language stops the script (translated() below).
OTHER = {
    "de": {
        "user_desc": "Wie soll Home Assistant die Batterie erreichen?",
        "menu": {"discover": "Im Netzwerk nach dem WLAN- oder LAN-Modul der Batterie suchen",
                 "manual": "Eine Adresse eingeben", "cloud": "Über die Solarman-Cloud"},
        "none_title": "Keine Batterie gefunden",
        "none_desc": (
            "{loggers} Solarman-Logger haben auf die Suche geantwortet und {gateways} andere "
            "Adressen haben eine Verbindung auf den Modbus-Ports 8899 und 502 angenommen, aber "
            "keine hatte ein Pylontech-BMS dahinter, das nicht bereits eingerichtet ist. Als "
            "Nächstes kannst du eine Adresse von Hand eingeben: die des WLAN- oder LAN-Moduls "
            "der Batterie oder die eines Wandlers an ihrem RS485-Anschluss."
        ),
        "pick_title": "Gefundene Batterien",
        "pick_desc": (
            "{count} Pylontech-Batterien haben geantwortet. Wähle die, die eingerichtet werden "
            "soll; die anderen richtest du danach auf dieselbe Weise ein."
        ),
        "battery": "Batterie",
        "manual_title": "Adresse der Batterie",
        "manual_desc": (
            "Das Steuermodul der Batterie hat ein WLAN-Modul (Force H2) oder WLAN- und "
            "LAN-Anschlüsse (Force H3), die auf Port 8899 antworten. Ein Wandler am "
            "RS485-Anschluss des BMS antwortet auf seinem eigenen Port."
        ),
        "manual_data": {"host": "Adresse", "port": "Port", "transport": "Protokoll",
                        "logger_serial": "Seriennummer des Loggers (optional)",
                        "slave": "Modbus-Adresse des BMS"},
        "manual_help": {
            "host": "Die IP-Adresse oder der Name des WLAN- oder LAN-Moduls der Batterie oder des Wandlers an ihrem RS485-Anschluss.",
            "port": "8899 für das WLAN- oder LAN-Modul (Solarman), 502 für Modbus TCP oder der eigene Port des Wandlers.",
            "transport": "Automatisch versucht Solarman, Modbus TCP und RTU über TCP in der Reihenfolge, die der Port nahelegt.",
            "logger_serial": "Nur für das Solarman-Protokoll, und wird vom Logger gelesen, wenn das Feld leer bleibt.",
            "slave": "Steht sie auf 1, werden die Adressen 1 bis 8 versucht, womit jeder Turm eines Systems aus mehreren Türmen gefunden wird. Jede andere Adresse wird allein versucht.",
        },
        "dhcp_desc": "Unter {host} hat ein {name} geantwortet. Einrichten?",
        "cloud_title": "Solarman-Cloud",
        "cloud_desc": (
            "Der zweite Weg, wenn der Logger der Batterie im lokalen Netz nicht erreichbar "
            "ist. Die Daten sind bis zu fünf Minuten alt und haben weniger Werte als der lokale "
            "Weg: keine einzelnen Zellen. Die OpenAPI von Solarman ({openapi_url}) braucht eine "
            "App-ID und ein App-Secret, die der Kundendienst von Solarman ({service_mail}) auf "
            "Anfrage herausgibt, dazu das Konto, das du in der App SOLARMAN Smart verwendest."
        ),
        "cloud_data": {"app_id": "App-ID", "app_secret": "App-Secret",
                       "account": "Konto (E-Mail oder Benutzername)", "password": "Passwort",
                       "org_id": "Organisations-ID (nur Geschäftskonten)"},
        "cloud_help": {
            "password": "Gespeichert wird nur sein SHA-256-Hash, den die API von Solarman verlangt.",
            "org_id": "Leer lassen für ein privates SOLARMAN-Smart-Konto.",
        },
        "cloud_pick_title": "Batterien in der Cloud",
        "cloud_pick_desc": "Das Konto hat mehrere Batterien. Wähle die, die eingerichtet werden soll.",
        "stats_title": "Anonyme Statistik",
        "stats_label": "Anonyme Nutzungsstatistik senden",
        "stats_setup": (
            "Wir bitten dich, das Kästchen anzukreuzen: Der anonyme Tagesbericht ist für uns der "
            "schnellste Weg, möglichst viele Fehlerquellen auszuschließen und abzustimmen, wie "
            "die Integration ihre Werte für jede Batteriefamilie, jede Verbindung und jede "
            "Firmware liest und berechnet. Das wird sehr geschätzt. Das Kästchen ist leer: Es "
            "wird nichts gesendet, solange du es nicht ankreuzt, und du kannst es später unter "
            "Konfigurieren ändern.\n\nWas er enthält: einen Bericht pro Tag an {endpoint}, der "
            "zeigt, welche Versionen, Modelle und Aufbauten im Einsatz sind und wie viele "
            "Warnungen und Fehler die Integration protokolliert hat, nie was sie besagten. Der "
            "Bericht enthält die Versionen der Integration und von Home Assistant und die "
            "Installationsart, das in Home Assistant eingestellte Land, eine ungefähre Position, "
            "auf etwa 11 km gerundet, die Batteriefamilie (Force H1, H2 oder H3), wie sie "
            "erreicht wird (WLAN- oder LAN-Modul, Modbus TCP, RS485-Wandler oder die "
            "Solarman-Cloud), wie viele Module und Zellen pro Modul sie hat, ihre Firmware, ob "
            "Zelldaten gelesen werden, wie viele Abfragen seit dem letzten Bericht "
            "fehlgeschlagen sind und eine zufällige ID für diese Installation, aber keinen "
            "Messwert: keine Spannung, keine Ladung, keine Temperatur.\n\nNie ein Name, eine "
            "Adresse, eine genaue Position, eine Seriennummer oder ein Entitätsname, und deine "
            "IP-Adresse wird nicht gespeichert. Entfernst du das Häkchen später, enden die "
            "Berichte; was bereits gesendet wurde, bleibt, anonym und pro Tag, und wird auf "
            "Anfrage gelöscht. Die vollständige Liste: {privacy_url}"
        ),
        "stats": (
            "Wir bitten darum: Der Bericht ist für uns der schnellste Weg, Fehlerquellen "
            "auszuschließen und abzustimmen, wie die Integration ihre Werte liest und berechnet, "
            "und er wird sehr geschätzt. Ein Bericht pro Tag an {endpoint}: die Version der "
            "Integration, die Version und Installationsart von Home Assistant, das in Home "
            "Assistant eingestellte Land, eine ungefähre Position, auf etwa 11 km gerundet, die "
            "Batteriefamilie (Force H1, H2 oder H3), wie sie erreicht wird (WLAN- oder "
            "LAN-Modul, Modbus TCP, RS485-Wandler oder die Solarman-Cloud), wie viele Module und "
            "Zellen pro Modul sie hat, ihre Firmware, ob Zelldaten gelesen werden, und wie viele "
            "Abfragen seit dem letzten Bericht fehlgeschlagen sind. Kein Messwert: keine "
            "Spannung, keine Ladung, keine Temperatur. Nie ein Name, eine Adresse, eine genaue "
            "Position, eine Seriennummer oder ein Entitätsname, und deine IP-Adresse wird nicht "
            "gespeichert. Außerdem wird eine zufällige ID gesendet, die bei der Installation der "
            "Integration erzeugt wurde, damit die Tagesberichte auseinandergehalten und auf "
            "Anfrage gelöscht werden können (der Server speichert sie nur als Hash, und sie sagt "
            "nichts darüber, wer du bist), ein Hash, der die beolink-Erweiterungen auf demselben "
            "Home Assistant verknüpft, wie viele Warnungen und Fehler die Integration seit dem "
            "vorigen Bericht protokolliert hat, und ob sie läuft oder auf einen Neustart wartet, "
            "nie die Meldungen selbst oder der Grund. Schaltest du dies aus, endet die "
            "Berichterstattung, und die Installation wird als abgemeldet markiert. Was bereits "
            "gesendet wurde, bleibt: Es ist anonym, enthält keinen Freitext und wird pro Tag "
            "gespeichert, und welche Installationen es gegeben hat, ist genau das, wofür die "
            "Statistik da ist. Löschung auf Anfrage beim Betreiber des Dienstes. Die vollständige "
            "Liste: {privacy_url}"
        ),
        "reauth_desc": (
            "Solarman akzeptiert die Zugangsdaten von {account} nicht mehr. Gib das App-Secret "
            "und das Passwort erneut ein."
        ),
        "reconfigure_desc": (
            "Eine neue Adresse für dieselbe Batterie, zum Beispiel nachdem das Modul eine neue "
            "IP-Adresse bekommen hat."
        ),
        "errors": {
            "cannot_connect": "Unter dieser Adresse und diesem Port hat nichts geantwortet. Prüfe die Adresse und ob Home Assistant dieses Netz erreicht.",
            "no_battery": "Das Modul hat geantwortet, aber dahinter hat kein Pylontech-BMS geantwortet. Ist die Batterie eingeschaltet? In einem System aus mehreren Türmen hat das BMS jedes Turms eine eigene Modbus-Adresse: Steht das Feld auf 1, werden die Adressen 1 bis 8 versucht; jede andere Adresse wird allein versucht.",
            "not_pylontech": "Ein Gerät hat geantwortet und sich als etwas anderes als ein Pylontech-BMS ausgegeben, zum Beispiel als Logger eines Wechselrichters.",
            "invalid_serial": "Die Seriennummer des Loggers besteht nur aus Ziffern. Lass das Feld leer, dann wird sie vom Logger gelesen.",
            "invalid_auth": "Solarman hat die App-ID, das App-Secret oder das Konto abgelehnt.",
            "cloud_unreachable": "Die Solarman-Cloud hat nicht geantwortet. Versuche es später noch einmal.",
            "no_cloud_battery": "Das Konto hat keine Batterie in der Solarman-Cloud.",
        },
        "aborts": {
            "already_configured": "Diese Batterie ist bereits eingerichtet.",
            "already_in_progress": "Diese Batterie wird bereits eingerichtet.",
            "not_pylontech": "Unter dieser Adresse hat keine Pylontech-Batterie geantwortet.",
            "reauth_successful": "Die neuen Zugangsdaten funktionieren.",
            "reconfigure_successful": "Die neue Adresse der Batterie ist gespeichert.",
            "another_battery": "Unter dieser Adresse hat eine andere Batterie geantwortet als die hier eingerichtete.",
            "reconfigure_cloud": "Eine über die Cloud gelesene Batterie hat keine Adresse, die sich ändern ließe. Haben sich Passwort oder Secret geändert, fragt Home Assistant von selbst danach.",
        },
        "scan_interval": "Sekunden zwischen den Abfragen",
        "cell_data": "Jede Zelle lesen",
        "scan_interval_help": "Lokal mindestens 10 Sekunden; die Cloud hat alle fünf Minuten neue Daten.",
        "cell_data_help": (
            "Spannung und Temperatur jeder Zelle. Ausgeschaltet werden die Module und die "
            "höchste und niedrigste Zelle des Stapels trotzdem gelesen, mit weit weniger "
            "Anfragen an den Logger."
        ),
        "selector": {"auto": "Automatisch", "solarman_v5": "Solarman (WLAN- oder LAN-Modul)",
                     "modbus_tcp": "Modbus TCP",
                     "rtu_over_tcp": "Modbus RTU über TCP (RS485-Wandler)"},
        "sensors": {
            "soc": "Ladezustand", "soh": "Gesundheitszustand", "voltage": "Spannung",
            "current": "Strom", "power": "Leistung", "bms_temperature": "BMS-Temperatur",
            "cycles": "Zyklen", "remaining_energy": "Verbleibende Energie",
            "charge_today": "Heute geladen", "discharge_today": "Heute entladen",
            "charge_total": "Insgesamt geladen", "discharge_total": "Insgesamt entladen",
            "cell_voltage_max": "Höchste Zellspannung", "cell_voltage_min": "Niedrigste Zellspannung",
            "cell_voltage_spread": "Zellspannungsdifferenz",
            "cell_temperature_max": "Wärmste Zelle", "cell_temperature_min": "Kälteste Zelle",
            "module_voltage_max": "Höchste Modulspannung",
            "module_voltage_min": "Niedrigste Modulspannung",
            "module_temperature_max": "Wärmstes Modul", "module_temperature_min": "Kältestes Modul",
            "charge_voltage_limit": "Ladespannungsgrenze", "charge_current_limit": "Ladestromgrenze",
            "discharge_voltage_limit": "Entladespannungsgrenze",
            "discharge_current_limit": "Entladestromgrenze",
            "module_count": "Module", "cell_count": "Zellen", "module_voltage": "Spannung",
            "module_temperature": "Temperatur", "cell_voltage": "Zelle {cell} Spannung",
            "cell_temperature": "Zelle {cell} Temperatur",
        },
        "where": {"module": "Modul", "cell": "Zelle"},
        "state": "Zustand",
        "states": {"charging": "Lädt", "discharging": "Entlädt", "idle": "Ruht"},
        "fully_charged": "Voll geladen",
        "module_device": "{model} Modul {number}",
    },
    "fr": {
        "user_desc": "Comment Home Assistant doit-il joindre la batterie ?",
        "menu": {"discover": "Rechercher sur le réseau le module Wi-Fi ou LAN de la batterie",
                 "manual": "Saisir une adresse", "cloud": "Via le cloud Solarman"},
        "none_title": "Aucune batterie trouvée",
        "none_desc": (
            "{loggers} enregistreurs Solarman ont répondu à la recherche et {gateways} autres "
            "adresses ont accepté une connexion sur les ports Modbus 8899 et 502, mais aucun "
            "n'avait derrière lui un BMS Pylontech qui ne soit pas déjà configuré. Vous pouvez "
            "ensuite saisir une adresse à la main : celle du module Wi-Fi ou LAN de la batterie, "
            "ou celle d'un convertisseur sur son port RS485."
        ),
        "pick_title": "Batteries trouvées",
        "pick_desc": (
            "{count} batteries Pylontech ont répondu. Choisissez celle à configurer ; "
            "configurez les autres de la même manière ensuite."
        ),
        "battery": "Batterie",
        "manual_title": "Adresse de la batterie",
        "manual_desc": (
            "Le module de commande de la batterie possède un module Wi-Fi (Force H2) ou des "
            "ports Wi-Fi et LAN (Force H3), qui répondent sur le port 8899. Un convertisseur sur "
            "le port RS485 du BMS répond sur son propre port."
        ),
        "manual_data": {"host": "Adresse", "port": "Port", "transport": "Protocole",
                        "logger_serial": "Numéro de série de l'enregistreur (facultatif)",
                        "slave": "Adresse Modbus du BMS"},
        "manual_help": {
            "host": "L'adresse IP ou le nom du module Wi-Fi ou LAN de la batterie, ou du convertisseur sur son port RS485.",
            "port": "8899 pour le module Wi-Fi ou LAN (Solarman), 502 pour Modbus TCP, ou le port propre du convertisseur.",
            "transport": "Automatique essaie Solarman, Modbus TCP et RTU sur TCP dans l'ordre que suggère le port.",
            "logger_serial": "Uniquement pour le protocole Solarman ; lu depuis l'enregistreur si le champ reste vide.",
            "slave": "Laissée à 1, les adresses 1 à 8 sont essayées, ce qui trouve chaque tour d'un système à plusieurs tours. Toute autre adresse est essayée seule.",
        },
        "dhcp_desc": "Un {name} a répondu à l'adresse {host}. Le configurer ?",
        "cloud_title": "Cloud Solarman",
        "cloud_desc": (
            "Le second accès, quand l'enregistreur de la batterie n'est pas joignable sur le "
            "réseau local. Les données ont jusqu'à cinq minutes et comptent moins de valeurs que "
            "l'accès local : pas de cellules individuelles. L'OpenAPI de Solarman "
            "({openapi_url}) demande un identifiant d'application et un secret d'application, "
            "que le service client de Solarman ({service_mail}) fournit sur demande, en plus du "
            "compte que vous utilisez dans l'application SOLARMAN Smart."
        ),
        "cloud_data": {"app_id": "Identifiant d'application", "app_secret": "Secret d'application",
                       "account": "Compte (e-mail ou nom d'utilisateur)",
                       "password": "Mot de passe",
                       "org_id": "Identifiant d'organisation (comptes professionnels uniquement)"},
        "cloud_help": {
            "password": "Seul son hachage SHA-256 est enregistré, ce que demande l'API de Solarman.",
            "org_id": "Laisser vide pour un compte SOLARMAN Smart privé.",
        },
        "cloud_pick_title": "Batteries dans le cloud",
        "cloud_pick_desc": "Le compte a plusieurs batteries. Choisissez celle à configurer.",
        "stats_title": "Statistiques anonymes",
        "stats_label": "Envoyer des statistiques d'utilisation anonymes",
        "stats_setup": (
            "Nous vous demandons de cocher la case : le rapport quotidien anonyme est pour nous "
            "le moyen le plus rapide d'écarter le plus grand nombre possible de sources de "
            "pannes et d'ajuster la façon dont l'intégration lit et calcule ses valeurs pour "
            "chaque famille de batteries, chaque connexion et chaque micrologiciel. C'est très "
            "apprécié. La case n'est pas cochée : rien n'est envoyé tant que vous ne la cochez "
            "pas, et vous pouvez changer cela plus tard sous Configurer.\n\nCe qu'il contient : "
            "un rapport par jour à {endpoint}, qui nous indique quelles versions, quels modèles "
            "et quelles installations sont utilisés et combien d'avertissements et d'erreurs "
            "l'intégration a journalisés, jamais leur contenu. Le rapport contient les versions "
            "de l'intégration et de Home Assistant et le type d'installation, le pays configuré "
            "dans Home Assistant, une position approximative arrondie à environ 11 km, la "
            "famille de la batterie (Force H1, H2 ou H3), la façon dont elle est jointe (module "
            "Wi-Fi ou LAN, Modbus TCP, convertisseur RS485 ou cloud Solarman), le nombre de "
            "modules et de cellules par module, son micrologiciel, si les données des cellules "
            "sont lues, le nombre de lectures échouées depuis le dernier rapport et un "
            "identifiant aléatoire pour cette installation, mais aucune mesure : ni tension, ni "
            "charge, ni température.\n\nJamais un nom, une adresse, une position exacte, un "
            "numéro de série ou un nom d'entité, et votre adresse IP n'est pas enregistrée. Si "
            "vous décochez la case plus tard, les rapports s'arrêtent ; ce qui a déjà été envoyé "
            "reste, anonyme et par jour, et est effacé sur demande. La liste complète : "
            "{privacy_url}"
        ),
        "stats": (
            "Nous vous demandons de les activer : le rapport est pour nous le moyen le plus "
            "rapide d'écarter des sources de pannes et d'ajuster la façon dont l'intégration lit "
            "et calcule ses valeurs, et il est très apprécié. Un rapport par jour à {endpoint} : "
            "la version de l'intégration, la version et le type d'installation de Home "
            "Assistant, le pays configuré dans Home Assistant, une position approximative "
            "arrondie à environ 11 km, la famille de la batterie (Force H1, H2 ou H3), la façon "
            "dont elle est jointe (module Wi-Fi ou LAN, Modbus TCP, convertisseur RS485 ou cloud "
            "Solarman), le nombre de modules et de cellules par module, son micrologiciel, si "
            "les données des cellules sont lues, et le nombre de lectures échouées depuis le "
            "dernier rapport. Aucune mesure : ni tension, ni charge, ni température. Jamais un "
            "nom, une adresse, une position exacte, un numéro de série ou un nom d'entité, et "
            "votre adresse IP n'est pas enregistrée. Il envoie aussi un identifiant aléatoire "
            "créé à l'installation de l'intégration, pour que les rapports quotidiens puissent "
            "être distingués et effacés sur demande (le serveur ne le garde que sous forme de "
            "hachage, et il ne dit rien de qui vous êtes), un hachage qui relie les extensions "
            "beolink d'un même Home Assistant, le nombre d'avertissements et d'erreurs que "
            "l'intégration a journalisés depuis le rapport précédent, et si elle fonctionne ou "
            "attend de redémarrer, jamais les messages eux-mêmes ni la raison. Désactiver ceci "
            "arrête les rapports, et l'installation est marquée comme arrêtée. Ce qui a déjà été "
            "envoyé reste : c'est anonyme, sans texte libre et stocké par jour, et savoir quelles "
            "installations ont existé est précisément ce à quoi servent les statistiques. "
            "Effacement sur demande auprès de l'exploitant du service. La liste complète : "
            "{privacy_url}"
        ),
        "reauth_desc": (
            "Solarman n'accepte plus les identifiants de {account}. Saisissez à nouveau le "
            "secret d'application et le mot de passe."
        ),
        "reconfigure_desc": (
            "Une nouvelle adresse pour la même batterie, par exemple après que le module a "
            "obtenu une nouvelle adresse IP."
        ),
        "errors": {
            "cannot_connect": "Rien n'a répondu à cette adresse et ce port. Vérifiez l'adresse, et que Home Assistant peut joindre ce réseau.",
            "no_battery": "Le module a répondu, mais aucun BMS Pylontech n'a répondu derrière lui. La batterie est-elle allumée ? Dans un système à plusieurs tours, le BMS de chaque tour a sa propre adresse Modbus : laissée à 1, les adresses 1 à 8 sont essayées ; toute autre adresse est essayée seule.",
            "not_pylontech": "Un appareil a répondu en se présentant comme autre chose qu'un BMS Pylontech, par exemple l'enregistreur d'un onduleur.",
            "invalid_serial": "Le numéro de série de l'enregistreur ne contient que des chiffres. Laissez-le vide pour qu'il soit lu depuis l'enregistreur.",
            "invalid_auth": "Solarman a refusé l'identifiant d'application, le secret d'application ou le compte.",
            "cloud_unreachable": "Le cloud Solarman n'a pas répondu. Réessayez dans un moment.",
            "no_cloud_battery": "Le compte n'a aucune batterie dans le cloud Solarman.",
        },
        "aborts": {
            "already_configured": "Cette batterie est déjà configurée.",
            "already_in_progress": "Cette batterie est déjà en cours de configuration.",
            "not_pylontech": "Aucune batterie Pylontech n'a répondu à cette adresse.",
            "reauth_successful": "Les nouveaux identifiants fonctionnent.",
            "reconfigure_successful": "La nouvelle adresse de la batterie est enregistrée.",
            "another_battery": "Une autre batterie que celle configurée ici a répondu à cette adresse.",
            "reconfigure_cloud": "Une batterie lue via le cloud n'a pas d'adresse à changer. Si le mot de passe ou le secret a changé, Home Assistant les redemande de lui-même.",
        },
        "scan_interval": "Secondes entre les lectures",
        "cell_data": "Lire chaque cellule",
        "scan_interval_help": "En local, 10 secondes au minimum ; le cloud a de nouvelles données toutes les cinq minutes.",
        "cell_data_help": (
            "La tension et la température de chaque cellule. Désactivé, les modules et les "
            "cellules la plus haute et la plus basse de la pile sont tout de même lus, avec bien "
            "moins de requêtes à l'enregistreur."
        ),
        "selector": {"auto": "Automatique", "solarman_v5": "Solarman (module Wi-Fi ou LAN)",
                     "modbus_tcp": "Modbus TCP",
                     "rtu_over_tcp": "Modbus RTU sur TCP (convertisseur RS485)"},
        "sensors": {
            "soc": "État de charge", "soh": "État de santé", "voltage": "Tension",
            "current": "Courant", "power": "Puissance", "bms_temperature": "Température du BMS",
            "cycles": "Cycles", "remaining_energy": "Énergie restante",
            "charge_today": "Chargé aujourd'hui", "discharge_today": "Déchargé aujourd'hui",
            "charge_total": "Chargé au total", "discharge_total": "Déchargé au total",
            "cell_voltage_max": "Tension de cellule la plus haute",
            "cell_voltage_min": "Tension de cellule la plus basse",
            "cell_voltage_spread": "Écart de tension des cellules",
            "cell_temperature_max": "Cellule la plus chaude",
            "cell_temperature_min": "Cellule la plus froide",
            "module_voltage_max": "Tension de module la plus haute",
            "module_voltage_min": "Tension de module la plus basse",
            "module_temperature_max": "Module le plus chaud",
            "module_temperature_min": "Module le plus froid",
            "charge_voltage_limit": "Limite de tension de charge",
            "charge_current_limit": "Limite de courant de charge",
            "discharge_voltage_limit": "Limite de tension de décharge",
            "discharge_current_limit": "Limite de courant de décharge",
            "module_count": "Modules", "cell_count": "Cellules", "module_voltage": "Tension",
            "module_temperature": "Température", "cell_voltage": "Tension cellule {cell}",
            "cell_temperature": "Température cellule {cell}",
        },
        "where": {"module": "Module", "cell": "Cellule"},
        "state": "État",
        "states": {"charging": "En charge", "discharging": "En décharge", "idle": "Au repos"},
        "fully_charged": "Pleine charge",
        "module_device": "{model} module {number}",
    },
    "es": {
        "user_desc": "¿Cómo debe Home Assistant llegar a la batería?",
        "menu": {"discover": "Buscar en la red el módulo Wi-Fi o LAN de la batería",
                 "manual": "Introducir una dirección", "cloud": "A través de la nube de Solarman"},
        "none_title": "No se encontró ninguna batería",
        "none_desc": (
            "{loggers} registradores Solarman respondieron a la búsqueda y {gateways} otras "
            "direcciones aceptaron una conexión en los puertos Modbus 8899 y 502, pero ninguno "
            "tenía detrás un BMS Pylontech que no esté ya configurado. A continuación puedes "
            "introducir una dirección a mano: la del módulo Wi-Fi o LAN de la batería, o la de "
            "un convertidor en su puerto RS485."
        ),
        "pick_title": "Baterías encontradas",
        "pick_desc": (
            "Respondieron {count} baterías Pylontech. Elige la que quieres configurar; configura "
            "las demás de la misma manera después."
        ),
        "battery": "Batería",
        "manual_title": "Dirección de la batería",
        "manual_desc": (
            "El módulo de control de la batería tiene un módulo Wi-Fi (Force H2) o puertos "
            "Wi-Fi y LAN (Force H3), que responden en el puerto 8899. Un convertidor en el "
            "puerto RS485 del BMS responde en su propio puerto."
        ),
        "manual_data": {"host": "Dirección", "port": "Puerto", "transport": "Protocolo",
                        "logger_serial": "Número de serie del registrador (opcional)",
                        "slave": "Dirección Modbus del BMS"},
        "manual_help": {
            "host": "La dirección IP o el nombre del módulo Wi-Fi o LAN de la batería, o del convertidor en su puerto RS485.",
            "port": "8899 para el módulo Wi-Fi o LAN (Solarman), 502 para Modbus TCP, o el propio puerto del convertidor.",
            "transport": "Automático prueba Solarman, Modbus TCP y RTU sobre TCP en el orden que sugiere el puerto.",
            "logger_serial": "Solo para el protocolo Solarman; se lee del registrador si se deja vacío.",
            "slave": "Si se deja en 1, se prueban las direcciones 1 a 8, lo que encuentra cada torre de un sistema de varias torres. Cualquier otra dirección se prueba sola.",
        },
        "dhcp_desc": "Un {name} respondió en {host}. ¿Configurarlo?",
        "cloud_title": "Nube de Solarman",
        "cloud_desc": (
            "La segunda vía, cuando el registrador de la batería no es accesible en la red "
            "local. Los datos tienen hasta cinco minutos de antigüedad y menos valores que la "
            "vía local: ninguna celda individual. La OpenAPI de Solarman ({openapi_url}) "
            "necesita un ID de aplicación y un secreto de aplicación, que el servicio de "
            "atención al cliente de Solarman ({service_mail}) proporciona a petición, además de "
            "la cuenta que usas en la aplicación SOLARMAN Smart."
        ),
        "cloud_data": {"app_id": "ID de aplicación", "app_secret": "Secreto de aplicación",
                       "account": "Cuenta (correo electrónico o nombre de usuario)",
                       "password": "Contraseña",
                       "org_id": "ID de organización (solo cuentas de empresa)"},
        "cloud_help": {
            "password": "Solo se guarda su hash SHA-256, que es lo que pide la API de Solarman.",
            "org_id": "Déjalo vacío para una cuenta privada de SOLARMAN Smart.",
        },
        "cloud_pick_title": "Baterías en la nube",
        "cloud_pick_desc": "La cuenta tiene varias baterías. Elige la que quieres configurar.",
        "stats_title": "Estadísticas anónimas",
        "stats_label": "Enviar estadísticas de uso anónimas",
        "stats_setup": (
            "Te pedimos que marques la casilla: el informe diario anónimo es para nosotros la "
            "forma más rápida de descartar el mayor número posible de fuentes de fallos y de "
            "ajustar cómo la integración lee y calcula sus valores para cada familia de "
            "baterías, cada conexión y cada firmware. Se agradece mucho. La casilla está "
            "desmarcada: no se envía nada a menos que la marques, y puedes cambiarlo más tarde "
            "en Configurar.\n\nQué contiene: un informe al día a {endpoint}, que nos muestra qué "
            "versiones, modelos y configuraciones se usan y cuántas advertencias y errores ha "
            "registrado la integración, nunca lo que decían. El informe contiene las versiones "
            "de la integración y de Home Assistant y el tipo de instalación, el país configurado "
            "en Home Assistant, una posición aproximada redondeada a unos 11 km, la familia de "
            "la batería (Force H1, H2 o H3), cómo se accede a ella (módulo Wi-Fi o LAN, Modbus "
            "TCP, convertidor RS485 o la nube de Solarman), cuántos módulos y celdas por módulo "
            "tiene, su firmware, si se leen los datos de las celdas, cuántas lecturas han "
            "fallado desde el último informe y un identificador aleatorio para esta instalación, "
            "pero ninguna medición: ni tensión, ni carga, ni temperatura.\n\nNunca un nombre, una "
            "dirección, una posición exacta, un número de serie o un nombre de entidad, y tu "
            "dirección IP no se guarda. Si la desmarcas más tarde, los informes se detienen; lo "
            "que ya se envió permanece, anónimo y por día, y se borra a petición. La lista "
            "completa: {privacy_url}"
        ),
        "stats": (
            "Te pedimos que las actives: el informe es para nosotros la forma más rápida de "
            "descartar fuentes de fallos y de ajustar cómo la integración lee y calcula sus "
            "valores, y se agradece mucho. Un informe al día a {endpoint}: la versión de la "
            "integración, la versión y el tipo de instalación de Home Assistant, el país "
            "configurado en Home Assistant, una posición aproximada redondeada a unos 11 km, la "
            "familia de la batería (Force H1, H2 o H3), cómo se accede a ella (módulo Wi-Fi o "
            "LAN, Modbus TCP, convertidor RS485 o la nube de Solarman), cuántos módulos y celdas "
            "por módulo tiene, su firmware, si se leen los datos de las celdas, y cuántas "
            "lecturas han fallado desde el último informe. Ninguna medición: ni tensión, ni "
            "carga, ni temperatura. Nunca un nombre, una dirección, una posición exacta, un "
            "número de serie o un nombre de entidad, y tu dirección IP no se guarda. También "
            "envía un identificador aleatorio creado al instalar la integración, para que los "
            "informes diarios puedan distinguirse y borrarse a petición (el servidor solo lo "
            "guarda como hash, y no dice nada de quién eres), un hash que une las extensiones de "
            "beolink en el mismo Home Assistant, cuántas advertencias y errores ha registrado la "
            "integración desde el informe anterior, y si está funcionando o esperando para "
            "volver a arrancar, nunca los mensajes ni el motivo. Desactivarlo detiene los "
            "informes, y la instalación se marca como dada de baja. Lo que ya se envió "
            "permanece: es anónimo, no lleva texto libre y se guarda por día, y saber qué "
            "instalaciones han existido es precisamente para lo que sirven las estadísticas. "
            "Borrado a petición, a quien gestiona el servicio. La lista completa: {privacy_url}"
        ),
        "reauth_desc": (
            "Solarman ya no acepta las credenciales de {account}. Introduce de nuevo el secreto "
            "de aplicación y la contraseña."
        ),
        "reconfigure_desc": (
            "Una nueva dirección para la misma batería, por ejemplo después de que el módulo "
            "haya obtenido una nueva dirección IP."
        ),
        "errors": {
            "cannot_connect": "Nada respondió en esa dirección y puerto. Comprueba la dirección y que Home Assistant llega a esa red.",
            "no_battery": "El módulo respondió, pero detrás de él no respondió ningún BMS Pylontech. ¿Está encendida la batería? En un sistema de varias torres, el BMS de cada torre tiene su propia dirección Modbus: si se deja en 1, se prueban las direcciones 1 a 8; cualquier otra dirección se prueba sola.",
            "not_pylontech": "Respondió un dispositivo que se identificó como algo distinto de un BMS Pylontech, por ejemplo el registrador de un inversor.",
            "invalid_serial": "El número de serie del registrador solo tiene dígitos. Déjalo vacío para que se lea del registrador.",
            "invalid_auth": "Solarman rechazó el ID de aplicación, el secreto de aplicación o la cuenta.",
            "cloud_unreachable": "La nube de Solarman no respondió. Inténtalo de nuevo dentro de un rato.",
            "no_cloud_battery": "La cuenta no tiene ninguna batería en la nube de Solarman.",
        },
        "aborts": {
            "already_configured": "Esta batería ya está configurada.",
            "already_in_progress": "Esta batería ya se está configurando.",
            "not_pylontech": "Ninguna batería Pylontech respondió en esta dirección.",
            "reauth_successful": "Las nuevas credenciales funcionan.",
            "reconfigure_successful": "La nueva dirección de la batería está guardada.",
            "another_battery": "En esa dirección respondió una batería distinta de la configurada aquí.",
            "reconfigure_cloud": "Una batería que se lee a través de la nube no tiene dirección que cambiar. Si la contraseña o el secreto han cambiado, Home Assistant los pide por sí mismo.",
        },
        "scan_interval": "Segundos entre lecturas",
        "cell_data": "Leer cada celda",
        "scan_interval_help": "En local, 10 segundos como mínimo; la nube tiene datos nuevos cada cinco minutos.",
        "cell_data_help": (
            "La tensión y la temperatura de cada celda. Desactivado, se siguen leyendo los "
            "módulos y la celda más alta y más baja de la pila, con muchas menos peticiones al "
            "registrador."
        ),
        "selector": {"auto": "Automático", "solarman_v5": "Solarman (módulo Wi-Fi o LAN)",
                     "modbus_tcp": "Modbus TCP",
                     "rtu_over_tcp": "Modbus RTU sobre TCP (convertidor RS485)"},
        "sensors": {
            "soc": "Estado de carga", "soh": "Estado de salud", "voltage": "Tensión",
            "current": "Corriente", "power": "Potencia", "bms_temperature": "Temperatura del BMS",
            "cycles": "Ciclos", "remaining_energy": "Energía restante",
            "charge_today": "Cargado hoy", "discharge_today": "Descargado hoy",
            "charge_total": "Cargado en total", "discharge_total": "Descargado en total",
            "cell_voltage_max": "Tensión de celda más alta",
            "cell_voltage_min": "Tensión de celda más baja",
            "cell_voltage_spread": "Diferencia de tensión entre celdas",
            "cell_temperature_max": "Celda más caliente", "cell_temperature_min": "Celda más fría",
            "module_voltage_max": "Tensión de módulo más alta",
            "module_voltage_min": "Tensión de módulo más baja",
            "module_temperature_max": "Módulo más caliente",
            "module_temperature_min": "Módulo más frío",
            "charge_voltage_limit": "Límite de tensión de carga",
            "charge_current_limit": "Límite de corriente de carga",
            "discharge_voltage_limit": "Límite de tensión de descarga",
            "discharge_current_limit": "Límite de corriente de descarga",
            "module_count": "Módulos", "cell_count": "Celdas", "module_voltage": "Tensión",
            "module_temperature": "Temperatura", "cell_voltage": "Tensión celda {cell}",
            "cell_temperature": "Temperatura celda {cell}",
        },
        "where": {"module": "Módulo", "cell": "Celda"},
        "state": "Estado",
        "states": {"charging": "Cargando", "discharging": "Descargando", "idle": "En reposo"},
        "fully_charged": "Batería llena",
        "module_device": "{model} módulo {number}",
    },
    "pt": {
        "user_desc": "Como deve o Home Assistant chegar à bateria?",
        "menu": {"discover": "Procurar na rede o módulo Wi-Fi ou LAN da bateria",
                 "manual": "Introduzir um endereço", "cloud": "Através da nuvem Solarman"},
        "none_title": "Nenhuma bateria encontrada",
        "none_desc": (
            "{loggers} registadores Solarman responderam à pesquisa e {gateways} outros "
            "endereços aceitaram uma ligação nas portas Modbus 8899 e 502, mas nenhum tinha por "
            "trás um BMS Pylontech que ainda não esteja configurado. A seguir pode introduzir um "
            "endereço manualmente: o do módulo Wi-Fi ou LAN da bateria, ou o de um conversor na "
            "sua porta RS485."
        ),
        "pick_title": "Baterias encontradas",
        "pick_desc": (
            "Responderam {count} baterias Pylontech. Escolha a que pretende configurar; "
            "configure as outras da mesma forma depois."
        ),
        "battery": "Bateria",
        "manual_title": "Endereço da bateria",
        "manual_desc": (
            "O módulo de controlo da bateria tem um módulo Wi-Fi (Force H2) ou portas Wi-Fi e "
            "LAN (Force H3), que respondem na porta 8899. Um conversor na porta RS485 do BMS "
            "responde na sua própria porta."
        ),
        "manual_data": {"host": "Endereço", "port": "Porta", "transport": "Protocolo",
                        "logger_serial": "Número de série do registador (opcional)",
                        "slave": "Endereço Modbus do BMS"},
        "manual_help": {
            "host": "O endereço IP ou o nome do módulo Wi-Fi ou LAN da bateria, ou do conversor na sua porta RS485.",
            "port": "8899 para o módulo Wi-Fi ou LAN (Solarman), 502 para Modbus TCP, ou a própria porta do conversor.",
            "transport": "Automático experimenta Solarman, Modbus TCP e RTU sobre TCP pela ordem que a porta sugere.",
            "logger_serial": "Apenas para o protocolo Solarman; é lido do registador se ficar vazio.",
            "slave": "Deixado em 1, são experimentados os endereços 1 a 8, o que encontra cada torre de um sistema com várias torres. Qualquer outro endereço é experimentado sozinho.",
        },
        "dhcp_desc": "Um {name} respondeu em {host}. Configurá-lo?",
        "cloud_title": "Nuvem Solarman",
        "cloud_desc": (
            "O segundo caminho, quando o registador da bateria não está acessível na rede "
            "local. Os dados têm até cinco minutos e menos valores do que o caminho local: "
            "nenhuma célula individual. A OpenAPI da Solarman ({openapi_url}) precisa de um ID "
            "de aplicação e de um segredo de aplicação, que o apoio ao cliente da Solarman "
            "({service_mail}) fornece a pedido, além da conta que usa na aplicação SOLARMAN Smart."
        ),
        "cloud_data": {"app_id": "ID da aplicação", "app_secret": "Segredo da aplicação",
                       "account": "Conta (e-mail ou nome de utilizador)",
                       "password": "Palavra-passe",
                       "org_id": "ID da organização (apenas contas empresariais)"},
        "cloud_help": {
            "password": "Só é guardado o seu hash SHA-256, que é o que a API da Solarman pede.",
            "org_id": "Deixe vazio para uma conta SOLARMAN Smart particular.",
        },
        "cloud_pick_title": "Baterias na nuvem",
        "cloud_pick_desc": "A conta tem várias baterias. Escolha a que pretende configurar.",
        "stats_title": "Estatísticas anónimas",
        "stats_label": "Enviar estatísticas de utilização anónimas",
        "stats_setup": (
            "Pedimos-lhe que assinale a caixa: o relatório diário anónimo é para nós a forma "
            "mais rápida de excluir o maior número possível de fontes de falhas e de afinar a "
            "forma como a integração lê e calcula os seus valores para cada família de "
            "baterias, cada ligação e cada firmware. É muito apreciado. A caixa está por "
            "assinalar: nada é enviado a menos que a assinale, e pode alterá-lo mais tarde em "
            "Configurar.\n\nO que contém: um relatório por dia para {endpoint}, que nos mostra "
            "que versões, modelos e configurações estão em uso e quantos avisos e erros a "
            "integração registou, nunca o que diziam. O relatório contém as versões da "
            "integração e do Home Assistant e o tipo de instalação, o país configurado no Home "
            "Assistant, uma posição aproximada arredondada a cerca de 11 km, a família da "
            "bateria (Force H1, H2 ou H3), como é acedida (módulo Wi-Fi ou LAN, Modbus TCP, "
            "conversor RS485 ou a nuvem Solarman), quantos módulos e células por módulo tem, o "
            "seu firmware, se os dados das células são lidos, quantas leituras falharam desde o "
            "último relatório e um identificador aleatório para esta instalação, mas nenhuma "
            "medição: nem tensão, nem carga, nem temperatura.\n\nNunca um nome, um endereço, uma "
            "posição exata, um número de série ou um nome de entidade, e o seu endereço IP não é "
            "guardado. Se desmarcar a caixa mais tarde, os relatórios param; o que já foi "
            "enviado fica, anónimo e por dia, e é apagado a pedido. A lista completa: "
            "{privacy_url}"
        ),
        "stats": (
            "Pedimos-lhe que as ative: o relatório é para nós a forma mais rápida de excluir "
            "fontes de falhas e de afinar a forma como a integração lê e calcula os seus "
            "valores, e é muito apreciado. Um relatório por dia para {endpoint}: a versão da "
            "integração, a versão e o tipo de instalação do Home Assistant, o país configurado "
            "no Home Assistant, uma posição aproximada arredondada a cerca de 11 km, a família "
            "da bateria (Force H1, H2 ou H3), como é acedida (módulo Wi-Fi ou LAN, Modbus TCP, "
            "conversor RS485 ou a nuvem Solarman), quantos módulos e células por módulo tem, o "
            "seu firmware, se os dados das células são lidos, e quantas leituras falharam desde "
            "o último relatório. Nenhuma medição: nem tensão, nem carga, nem temperatura. Nunca "
            "um nome, um endereço, uma posição exata, um número de série ou um nome de entidade, "
            "e o seu endereço IP não é guardado. Envia também um identificador aleatório criado "
            "ao instalar a integração, para que os relatórios diários possam ser distinguidos e "
            "apagados a pedido (o servidor só o guarda como hash, e não diz nada sobre quem é), "
            "um hash que liga as extensões beolink no mesmo Home Assistant, quantos avisos e "
            "erros a integração registou desde o relatório anterior, e se está a funcionar ou à "
            "espera de voltar a arrancar, nunca as mensagens em si nem o motivo. Desativar isto "
            "para os relatórios, e a instalação é marcada como tendo parado. O que já foi "
            "enviado fica: é anónimo, não tem texto livre e é guardado por dia, e saber que "
            "instalações existiram é precisamente para o que servem as estatísticas. Apagamento "
            "a pedido, junto de quem gere o serviço. A lista completa: {privacy_url}"
        ),
        "reauth_desc": (
            "A Solarman já não aceita as credenciais de {account}. Introduza novamente o segredo "
            "da aplicação e a palavra-passe."
        ),
        "reconfigure_desc": (
            "Um novo endereço para a mesma bateria, por exemplo depois de o módulo ter obtido um "
            "novo endereço IP."
        ),
        "errors": {
            "cannot_connect": "Nada respondeu nesse endereço e porta. Verifique o endereço e se o Home Assistant chega a essa rede.",
            "no_battery": "O módulo respondeu, mas nenhum BMS Pylontech respondeu por trás dele. A bateria está ligada? Num sistema com várias torres, o BMS de cada torre tem o seu próprio endereço Modbus: deixado em 1, são experimentados os endereços 1 a 8; qualquer outro endereço é experimentado sozinho.",
            "not_pylontech": "Respondeu um dispositivo que se identificou como algo diferente de um BMS Pylontech, por exemplo o registador de um inversor.",
            "invalid_serial": "O número de série do registador tem apenas dígitos. Deixe-o vazio para que seja lido do registador.",
            "invalid_auth": "A Solarman recusou o ID da aplicação, o segredo da aplicação ou a conta.",
            "cloud_unreachable": "A nuvem Solarman não respondeu. Tente novamente daqui a pouco.",
            "no_cloud_battery": "A conta não tem nenhuma bateria na nuvem Solarman.",
        },
        "aborts": {
            "already_configured": "Esta bateria já está configurada.",
            "already_in_progress": "Esta bateria já está a ser configurada.",
            "not_pylontech": "Nenhuma bateria Pylontech respondeu neste endereço.",
            "reauth_successful": "As novas credenciais funcionam.",
            "reconfigure_successful": "O novo endereço da bateria está guardado.",
            "another_battery": "Nesse endereço respondeu uma bateria diferente da que está configurada aqui.",
            "reconfigure_cloud": "Uma bateria lida através da nuvem não tem endereço para alterar. Se a palavra-passe ou o segredo mudaram, o Home Assistant pede-os por si.",
        },
        "scan_interval": "Segundos entre leituras",
        "cell_data": "Ler cada célula",
        "scan_interval_help": "Localmente, 10 segundos no mínimo; a nuvem tem dados novos a cada cinco minutos.",
        "cell_data_help": (
            "A tensão e a temperatura de cada célula. Desativado, os módulos e a célula mais "
            "alta e mais baixa da pilha continuam a ser lidos, com muito menos pedidos ao "
            "registador."
        ),
        "selector": {"auto": "Automático", "solarman_v5": "Solarman (módulo Wi-Fi ou LAN)",
                     "modbus_tcp": "Modbus TCP",
                     "rtu_over_tcp": "Modbus RTU sobre TCP (conversor RS485)"},
        "sensors": {
            "soc": "Estado de carga", "soh": "Estado de saúde", "voltage": "Tensão",
            "current": "Corrente", "power": "Potência", "bms_temperature": "Temperatura do BMS",
            "cycles": "Ciclos", "remaining_energy": "Energia restante",
            "charge_today": "Carregado hoje", "discharge_today": "Descarregado hoje",
            "charge_total": "Carregado no total", "discharge_total": "Descarregado no total",
            "cell_voltage_max": "Tensão de célula mais alta",
            "cell_voltage_min": "Tensão de célula mais baixa",
            "cell_voltage_spread": "Diferença de tensão entre células",
            "cell_temperature_max": "Célula mais quente", "cell_temperature_min": "Célula mais fria",
            "module_voltage_max": "Tensão de módulo mais alta",
            "module_voltage_min": "Tensão de módulo mais baixa",
            "module_temperature_max": "Módulo mais quente",
            "module_temperature_min": "Módulo mais frio",
            "charge_voltage_limit": "Limite de tensão de carga",
            "charge_current_limit": "Limite de corrente de carga",
            "discharge_voltage_limit": "Limite de tensão de descarga",
            "discharge_current_limit": "Limite de corrente de descarga",
            "module_count": "Módulos", "cell_count": "Células", "module_voltage": "Tensão",
            "module_temperature": "Temperatura", "cell_voltage": "Tensão célula {cell}",
            "cell_temperature": "Temperatura célula {cell}",
        },
        "where": {"module": "Módulo", "cell": "Célula"},
        "state": "Estado",
        "states": {"charging": "A carregar", "discharging": "A descarregar", "idle": "Em repouso"},
        "fully_charged": "Bateria cheia",
        "module_device": "{model} módulo {number}",
    },
}


def _translation(t: dict) -> dict:
    """A language's table, in the shape build() gives the English texts."""
    sensors: dict[str, dict] = {}
    for key, (_en, _sv, where) in SENSORS.items():
        item: dict = {"name": t["sensors"][key]}
        if where:
            item["state_attributes"] = {k: {"name": v} for k, v in t["where"].items()}
        sensors[key] = item
    sensors["state"] = {"name": t["state"], "state": t["states"]}
    return {
        "config": {
            "flow_title": "{name}",
            "step": {
                "user": {"title": "Pylontech Force", "description": t["user_desc"],
                         "menu_options": t["menu"]},
                "discover_none": {"title": t["none_title"], "description": t["none_desc"]},
                "pick": {"title": t["pick_title"], "description": t["pick_desc"],
                         "data": {"battery": t["battery"]}},
                "manual": {"title": t["manual_title"], "description": t["manual_desc"],
                           "data": t["manual_data"], "data_description": t["manual_help"]},
                "dhcp_confirm": {"title": "{name}", "description": t["dhcp_desc"]},
                "cloud": {"title": t["cloud_title"], "description": t["cloud_desc"],
                          "data": t["cloud_data"], "data_description": t["cloud_help"]},
                "cloud_pick": {"title": t["cloud_pick_title"], "description": t["cloud_pick_desc"],
                               "data": {"battery": t["battery"]}},
                "statistics": {"title": t["stats_title"], "description": t["stats_setup"],
                               "data": {"send_statistics": t["stats_label"]}},
                "reauth_confirm": {"title": t["cloud_title"], "description": t["reauth_desc"],
                                   "data": {"app_secret": t["cloud_data"]["app_secret"],
                                            "password": t["cloud_data"]["password"]}},
                "reconfigure": {"title": t["manual_title"], "description": t["reconfigure_desc"],
                                "data": t["manual_data"], "data_description": t["manual_help"]},
            },
            "error": t["errors"],
            "abort": t["aborts"],
        },
        "options": {"step": {"init": {
            "title": "Pylontech Easyconf",
            "data": {"scan_interval": t["scan_interval"], "cell_data": t["cell_data"],
                     "send_statistics": t["stats_label"]},
            "data_description": {"scan_interval": t["scan_interval_help"],
                                 "cell_data": t["cell_data_help"], "send_statistics": t["stats"]},
        }}},
        "selector": {"transport": {"options": t["selector"]}},
        "entity": {
            "sensor": dict(sorted(sensors.items())),
            "binary_sensor": {"fully_charged": {"name": t["fully_charged"]}},
        },
        "device": {"module": {"name": t["module_device"]}},
    }


def translated(lang: str) -> dict:
    """A language's file: every text the English file has, in that language. A
    text missing, or one the English file no longer has, stops the script."""
    def fill(en, other, path):
        if isinstance(en, dict):
            if not isinstance(other, dict):
                raise SystemExit(f"{lang}: missing at {path}")
            if extra := set(other) - set(en):
                raise SystemExit(f"{lang}: texts English does not have at {path}: {sorted(extra)}")
            return {key: fill(value, other.get(key), f"{path}.{key}") for key, value in en.items()}
        if not isinstance(other, str) or not other:
            raise SystemExit(f"{lang}: missing at {path}")
        return other
    return fill(build("en"), _translation(OTHER[lang]), "")


def files() -> dict[Path, str]:
    def dump(data: dict) -> str:
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    en = dump(build("en"))
    return {
        PACKAGE / "strings.json": en,
        PACKAGE / "translations" / "en.json": en,
        PACKAGE / "translations" / "sv.json": dump(build("sv")),
        **{PACKAGE / "translations" / f"{lang}.json": dump(translated(lang)) for lang in OTHER},
    }


def main() -> int:
    check = "--check" in sys.argv
    stale = []
    for path, text in files().items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    for path in stale:
        print(f"{path.relative_to(ROOT)} is not what scripts/build_strings.py writes")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
