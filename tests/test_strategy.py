"""The dashboard strategy: the frontend file and the module that serves it."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "pylontech_easyconf"
JS = PACKAGE / "www" / "pylontech-dashboard.js"


def test_the_strategy_file_defines_the_element_the_frontend_looks_for():
    source = JS.read_text(encoding="utf-8")
    # custom:pylontech-easyconf is looked up as ll-strategy-dashboard-pylontech-easyconf.
    assert '"ll-strategy-dashboard-pylontech-easyconf"' in source
    assert '"pylontech_easyconf/dashboard"' in source
    assert "!customElements.get(STRATEGY_TAG)" in source, "a second load must not throw"


def test_the_backend_uses_only_public_interfaces():
    source = (PACKAGE / "dashboard.py").read_text(encoding="utf-8")
    code = re.sub(r'""".*?"""', "", source, flags=re.S)
    for internal in ("__wrapped__", "__self__", "lovelace", "storage_collection",
                     "hass.data[\"websocket_api\"]", "Store("):
        assert internal not in code, internal
    assert "websocket_api.async_register_command" in code
    assert "frontend.add_extra_js_url" in code
    assert "async_register_static_paths" in code


def test_the_manifest_brings_what_the_strategy_needs():
    manifest = json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))
    assert {"http", "websocket_api"} <= set(manifest["dependencies"])
    assert "frontend" in manifest.get("after_dependencies", [])


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_generate_asks_the_integration_in_the_language_given():
    script = f"""
        const m = require({json.dumps(str(JS))});
        const calls = [];
        const hass = {{ locale: {{ language: "sv" }}, callWS: async (msg) => {{ calls.push(msg);
            return {{ views: [] }}; }} }};
        (async () => {{
            await m.PylontechDashboardStrategy.generate({{}}, hass);
            await m.PylontechDashboardStrategy.generate({{ language: "en" }}, hass);
            console.log(JSON.stringify(calls));
        }})();
    """
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) == [
        {"type": "pylontech_easyconf/dashboard", "language": "sv"},
        {"type": "pylontech_easyconf/dashboard", "language": "en"},
    ]
