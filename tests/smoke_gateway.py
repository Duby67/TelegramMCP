"""Anonymous/authorized MCP transport smoke test; no Telegram account needed."""

import json
import os
import sys
import tomllib
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


URL = os.environ.get("MCP_TEST_URL", "http://127.0.0.1:8000/mcp")
TOKEN = os.environ["MCP_TOKEN"]
MANIFEST = Path(__file__).resolve().parents[1] / "pyproject.toml"
UPSTREAM_VERSION = next(
    dep.split("==", 1)[1]
    for dep in tomllib.loads(MANIFEST.read_text())["project"]["dependencies"]
    if dep.startswith("telegram-context-mcp==")
)


def request(method, token=None, origin=None, params=None):
    data = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        data["params"] = params
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if origin is not None:
        headers["Origin"] = origin
    try:
        with urlopen(Request(URL, json.dumps(data).encode(), headers), timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, None


def main():
    for _ in range(50):
        try:
            if request("tools/list")[0] == 401:
                break
        except (URLError, OSError):
            pass
        time.sleep(0.2)
    else:
        raise AssertionError("Gateway failed to start")
    assert request("tools/list")[0] == 401
    assert request("tools/list", token="wrong")[0] == 401
    assert request("tools/list", TOKEN, origin="https://untrusted.example")[0] == 401
    status, init = request(
        "initialize", TOKEN, params={
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "deployment-smoke", "version": "1"},
        },
    )
    assert status == 200 and init["result"]["serverInfo"]["version"] == UPSTREAM_VERSION
    status, result = request("tools/list", TOKEN)
    assert status == 200
    tools = {item["name"] for item in result["result"]["tools"]}
    assert {"get_status", "get_history", "search_messages"} <= tools
    assert not {"send_message", "send_file", "edit_message", "delete_message"} & tools
    print("MCP: authenticated initialize and read-only tools/list; missing/wrong token and Origin rejected")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Gateway smoke test failed: {type(exc).__name__}", file=sys.stderr)
        raise
