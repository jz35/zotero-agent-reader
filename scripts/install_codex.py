#!/usr/bin/env python3
"""Install or uninstall Zotero Desktop Reader for OpenAI Codex Desktop / CLI.

Idempotently configures:
1. ~/.codex/config.toml  -> [mcp_servers.zotero-desktop] (without touching existing [mcp_servers.zotero])
2. ~/.codex/skills/zotero-desktop/ -> SKILL.md
3. ~/.codex/AGENTS.md    -> delimited Zotero papers/ convention block
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MCP_SECTION_NAME = "zotero-desktop"
AGENTS_START_MARKER = "<!-- zotero-desktop:start -->"
AGENTS_END_MARKER = "<!-- zotero-desktop:end -->"


def _resolve_codex_home(override: str | None = None) -> Path:
    if override:
        return Path(override).expanduser().resolve()
    env = os.environ.get("CODEX_HOME", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    return (Path.home() / ".codex").resolve()


def _toml_basic_string(val: str) -> str:
    escaped = val.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _build_mcp_block(python_exe: str, server_script: Path, data_dir: Path, zotero_data_dir: str | None) -> str:
    lines = [
        f"[mcp_servers.{MCP_SECTION_NAME}]",
        f"command = {_toml_basic_string(python_exe)}",
        "args = [",
        '    "-u",',
        f"    {_toml_basic_string(str(server_script))},",
        f"    {_toml_basic_string(f'--data-dir={data_dir}')},",
        "]",
        "startup_timeout_sec = 60",
    ]
    if zotero_data_dir:
        lines.extend(
            [
                "",
                f"[mcp_servers.{MCP_SECTION_NAME}.env]",
                f"ZOTERO_DATA_DIR = {_toml_basic_string(zotero_data_dir)}",
            ]
        )
    return "\n".join(lines) + "\n"


def _strip_toml_tables(text: str, table_prefixes: tuple[str, ...]) -> str:
    """Remove TOML sections whose header matches any prefix (exact or dotted subtable)."""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    skipping = False
    header_re = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")

    for line in lines:
        m = header_re.match(line)
        if m:
            section = m.group(1).strip()
            skipping = any(
                section == prefix or section.startswith(f"{prefix}.")
                for prefix in table_prefixes
            )
            if skipping:
                continue
        if not skipping:
            out.append(line)

    result = "".join(out)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result


def _upsert_config_toml(
    config_path: Path,
    *,
    python_exe: str,
    server_script: Path,
    data_dir: Path,
    zotero_data_dir: str | None,
) -> Path | None:
    existing = config_path.read_text(encoding="utf-8") if config_path.is_file() else ""
    backup_path: Path | None = None
    if config_path.is_file():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_path = config_path.with_name(f"config.toml.backup-zotero-desktop-{stamp}")
        shutil.copy2(config_path, backup_path)

    cleaned = _strip_toml_tables(existing, (f"mcp_servers.{MCP_SECTION_NAME}",))
    block = _build_mcp_block(python_exe, server_script, data_dir, zotero_data_dir)
    if cleaned and not cleaned.endswith("\n\n"):
        sep = "\n" if cleaned.endswith("\n") else "\n\n"
    else:
        sep = ""
    updated = f"{cleaned}{sep}{block}"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(updated, encoding="utf-8")
    return backup_path


def _remove_from_config_toml(config_path: Path) -> bool:
    if not config_path.is_file():
        return False
    existing = config_path.read_text(encoding="utf-8")
    cleaned = _strip_toml_tables(existing, (f"mcp_servers.{MCP_SECTION_NAME}",))
    if cleaned == existing:
        return False
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(config_path, config_path.with_name(f"config.toml.backup-zotero-desktop-{stamp}"))
    config_path.write_text(cleaned, encoding="utf-8")
    return True


def _upsert_agents_md(agents_path: Path, rules_text: str) -> None:
    block = f"{AGENTS_START_MARKER}\n{rules_text.strip()}\n{AGENTS_END_MARKER}\n"
    existing = agents_path.read_text(encoding="utf-8") if agents_path.is_file() else ""
    pattern = re.compile(
        re.escape(AGENTS_START_MARKER) + r".*?" + re.escape(AGENTS_END_MARKER) + r"\n?",
        re.DOTALL,
    )
    if pattern.search(existing):
        updated = pattern.sub(block, existing, count=1)
    else:
        sep = "" if not existing else ("\n" if existing.endswith("\n\n") else ("\n" if existing.endswith("\n") else "\n\n"))
        updated = f"{existing}{sep}{block}"
    agents_path.parent.mkdir(parents=True, exist_ok=True)
    agents_path.write_text(updated, encoding="utf-8")


def _remove_from_agents_md(agents_path: Path) -> bool:
    if not agents_path.is_file():
        return False
    existing = agents_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"\n?" + re.escape(AGENTS_START_MARKER) + r".*?" + re.escape(AGENTS_END_MARKER) + r"\n?",
        re.DOTALL,
    )
    updated, count = pattern.subn("\n", existing)
    if count == 0:
        return False
    updated = re.sub(r"\n{3,}", "\n\n", updated).strip()
    agents_path.write_text((updated + "\n") if updated else "", encoding="utf-8")
    return True


def install(
    codex_home: Path,
    *,
    python_exe: str,
    zotero_data_dir: str | None = None,
    skip_agents_md: bool = False,
) -> dict[str, str]:
    server_script = (REPO_ROOT / "server" / "zotero_mcp.py").resolve()
    if not server_script.is_file():
        raise FileNotFoundError(f"MCP server script not found: {server_script}")

    data_dir = (codex_home / "plugin-data" / "zotero-desktop").resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    config_path = codex_home / "config.toml"
    backup_path = _upsert_config_toml(
        config_path,
        python_exe=python_exe,
        server_script=server_script,
        data_dir=data_dir,
        zotero_data_dir=zotero_data_dir,
    )

    # Install skill
    src_skill_dir = REPO_ROOT / "skills" / "zotero-desktop"
    dst_skill_dir = codex_home / "skills" / "zotero-desktop"
    if dst_skill_dir.exists():
        shutil.rmtree(dst_skill_dir)
    shutil.copytree(src_skill_dir, dst_skill_dir)

    # Upsert AGENTS.md convention
    agents_path = codex_home / "AGENTS.md"
    if not skip_agents_md:
        rules_text = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
        _upsert_agents_md(agents_path, rules_text)

    return {
        "codexHome": str(codex_home),
        "configPath": str(config_path),
        "backupPath": str(backup_path) if backup_path else "",
        "skillDir": str(dst_skill_dir),
        "dataDir": str(data_dir),
        "agentsPath": str(agents_path) if not skip_agents_md else "",
    }


def uninstall(codex_home: Path) -> dict[str, bool]:
    removed_config = _remove_from_config_toml(codex_home / "config.toml")
    dst_skill_dir = codex_home / "skills" / "zotero-desktop"
    removed_skill = False
    if dst_skill_dir.exists():
        shutil.rmtree(dst_skill_dir)
        removed_skill = True
    removed_agents = _remove_from_agents_md(codex_home / "AGENTS.md")
    return {
        "removedConfig": removed_config,
        "removedSkill": removed_skill,
        "removedAgents": removed_agents,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install or uninstall Zotero Desktop Reader for OpenAI Codex Desktop / CLI."
    )
    parser.add_argument("--codex-home", default=None, help="Override CODEX_HOME (default: ~/.codex)")
    parser.add_argument(
        "--python",
        dest="python_exe",
        default=sys.executable,
        help="Python executable for running server/zotero_mcp.py (default: current interpreter)",
    )
    parser.add_argument(
        "--zotero-data-dir",
        default=None,
        help="Optional explicit ZOTERO_DATA_DIR if Zotero is in a non-standard location",
    )
    parser.add_argument(
        "--skip-agents-md",
        action="store_true",
        help="Do not append the papers/ workflow convention to ~/.codex/AGENTS.md",
    )
    parser.add_argument("--uninstall", action="store_true", help="Remove Codex installation")
    args = parser.parse_args(argv)

    codex_home = _resolve_codex_home(args.codex_home)
    if args.uninstall:
        res = uninstall(codex_home)
        print("Uninstalled Zotero Desktop Reader from Codex:")
        for k, v in res.items():
            print(f"  {k}: {v}")
        return 0

    res = install(
        codex_home,
        python_exe=args.python_exe,
        zotero_data_dir=args.zotero_data_dir,
        skip_agents_md=args.skip_agents_md,
    )
    print("Installed Zotero Desktop Reader for Codex Desktop / CLI:")
    print(f"  MCP config : {res['configPath']} ([mcp_servers.{MCP_SECTION_NAME}])")
    if res["backupPath"]:
        print(f"  Backup     : {res['backupPath']}")
    print(f"  Skill      : {res['skillDir']}")
    print(f"  Data dir   : {res['dataDir']}")
    if res["agentsPath"]:
        print(f"  AGENTS.md  : {res['agentsPath']}")
    print("\nRestart or reload Codex Desktop to pick up the new MCP server and skill.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
