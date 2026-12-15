"""The texts: generated, complete, and the same shape in every language."""

import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "custom_components" / "pylontech_easyconf"


def load(name):
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


def keys(data, prefix=""):
    out = set()
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        out.add(path)
        if isinstance(value, dict):
            out |= keys(value, path)
    return out


def test_the_files_are_what_the_generator_writes():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_strings.py"), "--check"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout


LANGUAGES = ("sv", "de", "fr", "es", "pt")


def leaves(data, prefix=""):
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            yield from leaves(value, path)
        else:
            yield path, value


def test_every_language_has_the_same_keys_as_english():
    for lang in LANGUAGES:
        assert keys(load("translations/en.json")) == keys(load(f"translations/{lang}.json")), lang
    assert load("strings.json") == load("translations/en.json")


def test_placeholders_match_between_the_languages():
    en = dict(leaves(load("translations/en.json")))
    for lang in LANGUAGES:
        for path, text in leaves(load(f"translations/{lang}.json")):
            found = set(re.findall(r"{(\w+)}", en[path])), set(re.findall(r"{(\w+)}", text))
            assert found[0] == found[1], (lang, path)


def test_no_english_left_in_the_other_languages():
    """A text equal to the English one is a name, a number, a placeholder or a
    word the language spells the same, never a sentence somebody forgot."""
    same_anyway = {"{name}", "Pylontech Force", "Pylontech Easyconf", "Modbus TCP"}
    spelled_the_same = {"de": {"Port"},
                        "fr": {"Port", "Modules", "Module", "Cycles", "{model} module {number}"}}
    en = dict(leaves(load("translations/en.json")))
    for lang in LANGUAGES[1:]:
        allowed = same_anyway | spelled_the_same.get(lang, set())
        left = {path for path, text in leaves(load(f"translations/{lang}.json"))
                if text == en[path] and text not in allowed}
        assert not left, (lang, sorted(left))


def test_every_translation_key_in_the_code_has_a_name():
    entity = load("strings.json")["entity"]
    code = (PACKAGE / "sensor.py").read_text()
    used = set(re.findall(r'translation_key="(\w+)"', code)) | {"cell_voltage", "cell_temperature"}
    assert used <= set(entity["sensor"]), used - set(entity["sensor"])
    binary_code = (PACKAGE / "binary_sensor.py").read_text()
    binary = set(re.findall(r'translation_key = "(\w+)"', binary_code))
    assert binary <= set(entity["binary_sensor"])
    assert "module" in load("strings.json")["device"]


def test_every_step_of_the_flows_has_its_texts():
    code = (PACKAGE / "config_flow.py").read_text()
    shown = set(re.findall(r'step_id="(\w+)"', code))
    config = load("strings.json")["config"]["step"]
    assert shown - {"init"} <= set(config), shown - set(config)
    assert set(load("strings.json")["options"]["step"]) == {"init"}
    for reason in re.findall(r'errors\["base"\] = "(\w+)"', code):
        assert reason in load("strings.json")["config"]["error"], reason
    for reason in re.findall(r'reason="(\w+)"', code):
        assert reason in load("strings.json")["config"]["abort"], reason
    probe = (PACKAGE / "reader.py").read_text()
    for reason in set(re.findall(r'"(cannot_connect|no_battery|not_pylontech)"', probe)):
        assert reason in load("strings.json")["config"]["error"], reason


def test_no_dashes_in_the_texts():
    # The house style of these integrations: no en or em dash in a sentence.
    for name in ("translations/en.json", *(f"translations/{lang}.json" for lang in LANGUAGES)):
        text = (PACKAGE / name).read_text(encoding="utf-8")
        assert chr(0x2013) not in text and chr(0x2014) not in text, name
