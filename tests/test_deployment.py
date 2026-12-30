"""Check the real locked wheel and deployment contract without a Telegram login."""

import os
from pathlib import Path
import subprocess
import shutil
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DeploymentTests(unittest.TestCase):
    def test_locked_cli(self):
        manifest = tomllib.loads((ROOT / "pyproject.toml").read_text())
        version = next(
            dep.split("==", 1)[1]
            for dep in manifest["project"]["dependencies"]
            if dep.startswith("telegram-context-mcp==")
        )
        self.assertFalse(manifest["tool"]["uv"]["package"])
        self.assertEqual(
            subprocess.check_output(["telegram-mcp", "--version"], text=True).strip(),
            f"telegram-mcp {version}",
        )
        self.assertFalse((ROOT / "src" / "telegram_mcp").exists())

    def test_default_config_is_read_only(self):
        config = tomllib.loads((ROOT / "deploy/config.toml").read_text())
        self.assertEqual(config["http_port"], 8765)
        self.assertEqual(config["http_token_path"], "/token/mcp.token")
        self.assertEqual(config["allowed_chat_ids"], [])
        self.assertEqual(config["allowed_folder_ids"], [])
        for name, value in config.items():
            if name.startswith("allow_"):
                self.assertFalse(value, name)

    def test_upstream_accepts_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "config.toml"
            text = (ROOT / "deploy/config.toml").read_text()
            path.write_text(text.replace("/token/mcp.token", (root / "mcp.token").as_posix()))
            env = os.environ.copy()
            for key in ("TELEGRAM_API_ID", "TELEGRAM_API_HASH", "TELEGRAM_SESSION_PATH",
                        "TELEGRAM_MCP_CONFIG"):
                env.pop(key, None)
            env["XDG_DATA_HOME"] = str(root / "data")
            env["XDG_CONFIG_HOME"] = str(root / "config")
            self.assertIn(
                '"valid": true',
                subprocess.check_output(
                    ["telegram-mcp", "--config", str(path), "config", "check"], env=env, text=True
                ),
            )

    @unittest.skipUnless(shutil.which("sh"), "POSIX shell required")
    def test_gateway_refuses_missing_token(self):
        env = os.environ.copy()
        env.pop("MCP_TOKEN", None)
        result = subprocess.run(
            ["sh", str(ROOT / "deploy/gateway.sh")], env=env, capture_output=True, text=True
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires a random", result.stderr)


if __name__ == "__main__":
    unittest.main()
