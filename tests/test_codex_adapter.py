"""Tests for Codex Desktop adaptation: manifests, rollout transcript reader, and installer."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 fallback
    tomllib = None

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = str(REPO_ROOT / "server")
SCRIPTS_DIR = str(REPO_ROOT / "scripts")
for _d in (SERVER_DIR, SCRIPTS_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)

from install_codex import install, uninstall  # noqa: E402
from zotero_server.annotations_store import read_conversation_transcript  # noqa: E402


class CodexAdapterTests(unittest.TestCase):
    def test_codex_manifests_are_valid_json(self) -> None:
        plugin_json = json.loads((REPO_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin_json["name"], "zotero-desktop")
        self.assertEqual(plugin_json["skills"], "./skills/")
        self.assertEqual(plugin_json["mcpServers"], "./.mcp.json")

        mcp_json = json.loads((REPO_ROOT / ".mcp.json").read_text(encoding="utf-8"))
        self.assertIn("zotero-desktop", mcp_json["mcpServers"])

        market_json = json.loads(
            (REPO_ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8")
        )
        self.assertEqual(market_json["plugins"][0]["name"], "zotero-desktop")

    def test_read_codex_rollout_transcript_response_items(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ag_dir = root / "antigravity_empty"
            codex_home = root / "codex_home"
            sess_dir = codex_home / "sessions" / "2026" / "12" / "21"
            sess_dir.mkdir(parents=True)

            thread_id = "01a2972e-82e0-7543-af21-fc91de6c71ea"
            rollout = sess_dir / f"rollout-2026-12-21T13-58-57-{thread_id}.jsonl"
            lines = [
                json.dumps({"timestamp": "2026-12-21T13:58:57Z", "type": "session_meta", "payload": {"id": thread_id}}),
                json.dumps(
                    {
                        "timestamp": "2026-12-21T13:58:58Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": "# AGENTS.md instructions\n\n<INSTRUCTIONS>...</INSTRUCTIONS>"}],
                        },
                    }
                ),
                json.dumps(
                    {
                        "timestamp": "2026-12-21T13:59:00Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [
                                {
                                    "type": "input_text",
                                    "text": "[Zotero Paper Context]\nPaper: Test Paper\nPage: 4\n\n请解释 Eq. (3) 并跑个消融实验",
                                }
                            ],
                        },
                    }
                ),
                json.dumps(
                    {
                        "timestamp": "2026-12-21T13:59:15Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": "Eq. (3) 是温度缩放损失，我已运行对比实验。"}],
                        },
                    }
                ),
            ]
            rollout.write_text("\n".join(lines) + "\n", encoding="utf-8")

            res = read_conversation_transcript(thread_id, app_data_dir=ag_dir, codex_home=codex_home)
            self.assertTrue(res["found"])
            self.assertEqual(res["source"], "codex")
            self.assertEqual(len(res["turns"]), 2)
            self.assertEqual(res["turns"][0]["role"], "user")
            self.assertEqual(res["turns"][0]["text"], "请解释 Eq. (3) 并跑个消融实验")
            self.assertEqual(res["turns"][1]["role"], "assistant")
            self.assertIn("温度缩放损失", res["turns"][1]["text"])

    def test_codex_installer_idempotent_install_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            codex_home = Path(tmp) / ".codex"
            codex_home.mkdir()
            config_path = codex_home / "config.toml"
            config_path.write_text(
                'model = "gpt-5"\n\n[mcp_servers.zotero]\ncommand = "zotero-mcp"\nargs = ["serve"]\n',
                encoding="utf-8",
            )
            agents_path = codex_home / "AGENTS.md"
            agents_path.write_text("# My Personal Codex Rules\n\nKeep diffs small.\n", encoding="utf-8")

            # Install twice to verify idempotency
            install(codex_home, python_exe=sys.executable)
            install(codex_home, python_exe=sys.executable)

            config_text = config_path.read_text(encoding="utf-8")
            if tomllib is not None:
                parsed = tomllib.loads(config_text)
                self.assertEqual(parsed["model"], "gpt-5")
                self.assertIn("zotero", parsed["mcp_servers"])
                self.assertIn("zotero-desktop", parsed["mcp_servers"])
            else:
                self.assertIn('model = "gpt-5"', config_text)
                self.assertIn("[mcp_servers.zotero]", config_text)
                self.assertIn("[mcp_servers.zotero-desktop]", config_text)
                self.assertEqual(config_text.count("[mcp_servers.zotero-desktop]"), 1)
            self.assertTrue((codex_home / "skills" / "zotero-desktop" / "SKILL.md").is_file())

            agents_text = agents_path.read_text(encoding="utf-8")
            self.assertIn("# My Personal Codex Rules", agents_text)
            self.assertEqual(agents_text.count("<!-- zotero-desktop:start -->"), 1)

            # Uninstall restores cleanliness while preserving other entries
            removed = uninstall(codex_home)
            self.assertTrue(removed["removedConfig"])
            self.assertTrue(removed["removedSkill"])
            self.assertTrue(removed["removedAgents"])

            config_after = config_path.read_text(encoding="utf-8")
            if tomllib is not None:
                parsed_after = tomllib.loads(config_after)
                self.assertIn("zotero", parsed_after["mcp_servers"])
                self.assertNotIn("zotero-desktop", parsed_after["mcp_servers"])
            else:
                self.assertIn("[mcp_servers.zotero]", config_after)
                self.assertNotIn("[mcp_servers.zotero-desktop]", config_after)
            self.assertFalse((codex_home / "skills" / "zotero-desktop").exists())
            self.assertIn("# My Personal Codex Rules", agents_path.read_text(encoding="utf-8"))
            self.assertNotIn("zotero-desktop:start", agents_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
