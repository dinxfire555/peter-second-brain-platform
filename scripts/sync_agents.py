#!/usr/bin/env python3
"""
sync_agents.py — Cross-Platform Agents & Skills Sync
Ports sync_agents.ps1 to Python and integrates with the sync_engine architecture (Option A).

Graceful Degradation:
    This script exits 0 (success) even when optional dependencies are missing:
    - Gemini config directory not found → WARNING + skills sections will be empty
    - mcp_config.json not found → WARNING + MCP servers section will be empty
    - Active_MCP_Tools.md not found → WARNING + hub sub-servers details skipped

    Only exits 1 (error) on hard failures:
    - vault.config.json cannot be loaded
    - Atomic write failure

Runtime Order:
    For complete output (including hub sub-server details):
        1. python scripts/sync_mcp.py      # Must run FIRST (generates Active_MCP_Tools.md)
        2. python scripts/sync_agents.py   # Reads Active_MCP_Tools.md and updates templates

    Running sync_agents.py without sync_mcp.py first is allowed (graceful),
    but the hub sub-server details will be skipped.

Usage:
    python scripts/sync_agents.py                      # Full sync all sections
    python scripts/sync_agents.py --dry-run           # Preview output without writing
    python scripts/sync_agents.py --silent            # Suppress all console logs
"""

import os
import sys
import re
import json
import logging
import argparse
from pathlib import Path

# Setup paths and python module resolution
VAULT_ROOT = Path(__file__).parent.parent
if str(VAULT_ROOT) not in sys.path:
    sys.path.append(str(VAULT_ROOT))

SCRIPTS_DIR = Path(__file__).parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.append(str(SCRIPTS_DIR))

try:
    import sync_engine
    from core.utils import atomic_write
except ImportError as e:
    print(f"Error importing required modules: {e}", file=sys.stderr)
    sys.exit(1)


def resolve_gemini_config_dir() -> Path | None:
    """
    Resolve Antigravity/Gemini config directory:
    1. Env var: ANTIGRAVITY_CONFIG_DIR
    2. Default: ~/.gemini/config/
    """
    env = os.environ.get("ANTIGRAVITY_CONFIG_DIR")
    if env:
        p = Path(env)
        if p.exists():
            return p

    default = Path.home() / ".gemini" / "config"
    if default.exists():
        return default

    return None


def resolve_mcp_config_path(config: dict) -> Path | None:
    """
    Resolve mcp_config.json location with 3-tier lookup priority.
    Returns None if not found, allowing graceful skip.
    """
    # Tier 1: Env var override
    env_path = os.environ.get("ANTIGRAVITY_MCP_CONFIG")
    if env_path:
        p = Path(env_path)
        if p.exists():
            return p

    # Tier 2: vault.config.json optional integrations key
    try:
        mcp_path = config.get("integrations", {}).get("antigravity", {}).get("mcp_config_path")
        if mcp_path:
            p = Path(mcp_path)
            if p.exists():
                return p
    except Exception:
        pass

    # Tier 3: Default Antigravity configuration install path
    default = Path.home() / ".gemini" / "config" / "mcp_config.json"
    if default.exists():
        return default

    return None


def collect_mcp_servers(mcp_config_path: Path | None, active_mcp_tools_path: Path | None) -> tuple[str, int]:
    """
    Collect active MCP servers and construct their Markdown list.
    Optionally reads Active_MCP_Tools.md to parse hub sub-server details.
    """
    if not mcp_config_path or not mcp_config_path.exists():
        logging.warning("⚠️  MCP config path not resolved. → Servers section will be empty.")
        return "", 0

    try:
        with open(mcp_config_path, encoding="utf-8") as f:
            mcp_config = json.load(f)
    except Exception as e:
        logging.warning(f"⚠️  Failed to parse MCP config JSON ({e}). → Servers section will be empty.")
        return "", 0

    servers = mcp_config.get("mcpServers", {})
    if not servers:
        return "", 0

    friendly_descriptions = {
        "google-developer-knowledge": "Google Developer Knowledge MCP",
        "mcp-example": "LLM routing server (MiniMax/DeepSeek via FPT Cloud Gateway or public API)",
        "mcp-hub": "Gateway hub"
    }

    # Dynamic sub-servers parsing for mcp-hub from Active_MCP_Tools.md
    hub_description = "Gateway hub"
    if active_mcp_tools_path and active_mcp_tools_path.exists():
        try:
            active_tools_content = active_mcp_tools_path.read_text(encoding="utf-8")
            # PS1 pattern: ## 2. mcp-hub [status] ... (## 3. or --- or end)
            match = re.search(r"## \d+\. mcp-hub[\s\S]*?(## \d+\.|---)", active_tools_content)
            if match:
                mcp_hub_section = match.group(0)
                sub_servers = []
                # Scan for all **name** patterns representing managed sub-servers
                for m in re.finditer(r"\*\*([a-zA-Z0-9_-]+)\*\*", mcp_hub_section):
                    sub_name = m.group(1)
                    if sub_name != "mcp-hub" and sub_name not in sub_servers:
                        sub_servers.append(sub_name)
                if sub_servers:
                    joined_servers = ", ".join(sub_servers)
                    hub_description = f"Gateway hub (manages: {joined_servers})"
        except Exception as e:
            logging.warning(f"⚠️  Error parsing Active_MCP_Tools.md for sub-servers ({e}). → Details skipped.")
    else:
        if active_mcp_tools_path:
            logging.warning(
                f"⚠️  {active_mcp_tools_path.name} not found. → "
                "Sub-server details skipped. Run sync_mcp.py first."
            )

    friendly_descriptions["mcp-hub"] = hub_description

    servers_md = []
    for name, details in servers.items():
        if details.get("enabled") is False:
            continue
        desc = friendly_descriptions.get(name, "MCP Server")
        servers_md.append(f"- **{name}** \u2014 {desc}")

    return "\n".join(servers_md), len(servers_md)


def collect_workflow_skills(gemini_config_dir: Path | None) -> tuple[str, int]:
    """
    Scan global_workflows/*.md for commands.
    Excludes README.md and paths containing 'archive'.
    """
    if not gemini_config_dir or not gemini_config_dir.exists():
        logging.warning("⚠️  Gemini config directory not resolved. → Workflow skills will be empty.")
        return "", 0

    workflows_dir = gemini_config_dir / "global_workflows"
    if not workflows_dir.exists():
        logging.warning("⚠️  global_workflows directory not found. → Workflow skills will be empty.")
        return "", 0

    files = []
    for p in workflows_dir.glob("*.md"):
        if p.name != "README.md" and "archive" not in p.parts:
            files.append(p)

    files = sorted(files, key=lambda x: x.name.lower())
    count = len(files)

    commands_joined = ", ".join(f"`/{p.stem}`" for p in files)
    
    output = []
    output.append(f"Use via custom commands: {commands_joined} (Total: {count})")
    output.append("")
    output.append("Each workflow has a distinct Persona and Non-Tech Mode for newbie users.")

    return "\n".join(output), count


def collect_functional_skills(gemini_config_dir: Path | None) -> tuple[str, int]:
    """
    Scan skills/ subdirectories for functional skill names.
    """
    if not gemini_config_dir or not gemini_config_dir.exists():
        logging.warning("⚠️  Gemini config directory not resolved. → Functional skills will be empty.")
        return "", 0

    skills_dir = gemini_config_dir / "skills"
    if not skills_dir.exists():
        logging.warning("⚠️  skills directory not found. → Functional skills will be empty.")
        return "", 0

    folders = [p for p in skills_dir.iterdir() if p.is_dir()]
    folders = sorted(folders, key=lambda x: x.name.lower())
    count = len(folders)

    folder_names_str = ", ".join(f"`{f.name}`" for f in folders)
    
    output = f"{folder_names_str} (Total: {count})"
    return output, count


def main():
    parser = argparse.ArgumentParser(description="sync_agents.py — Platform Agents Sync")
    parser.add_argument("--dry-run", action="store_true", help="Preview output without writing files")
    parser.add_argument("--silent", action="store_true", help="Suppress all console logs and output")
    args = parser.parse_args()

    # Apply silence redirection if requested
    if args.silent:
        sys.stdout = open(os.devnull, 'w')
        log_level = logging.WARNING
    else:
        log_level = logging.INFO

    # Configure logging
    root = logging.getLogger()
    if root.handlers:
        for handler in root.handlers:
            root.removeHandler(handler)
    logging.basicConfig(
        level=log_level,
        format="[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    logging.info("Starting AGENTS.md synchronization...")

    # Load master config
    try:
        from core.config_manager import load_effective_config
        config = load_effective_config(VAULT_ROOT)
    except Exception as e:
        logging.error(f"Failed to load vault config: {e}")
        sys.exit(1)

    # 1. Resolve paths
    gemini_config_dir = resolve_gemini_config_dir()
    mcp_config_path = resolve_mcp_config_path(config)

    from core.resolver import resolve_folder_map
    final_folder_map = resolve_folder_map(config.get("folder_map", {}))
    subs = sync_engine.build_subs_map(final_folder_map, config)

    meta_dir = VAULT_ROOT / final_folder_map.get("meta", "00_System/Meta")
    active_mcp_tools_path = meta_dir / "Active_MCP_Tools.md"

    # 2. Collect sections data
    auto_mcp_servers, mcp_count = collect_mcp_servers(mcp_config_path, active_mcp_tools_path)
    auto_workflow_skills, wf_count = collect_workflow_skills(gemini_config_dir)
    auto_functional_skills, fn_count = collect_functional_skills(gemini_config_dir)

    extra_subs = {
        "auto_mcp_servers": auto_mcp_servers,
        "auto_workflow_skills": auto_workflow_skills,
        "auto_functional_skills": auto_functional_skills,
    }

    # 3. Render all templates
    rule_templates = list(sync_engine.RULE_TEMPLATES.glob(f"*{sync_engine.TEMPLATE_SUFFIX}"))
    plugin_templates = sync_engine.load_plugins(config)
    all_templates = rule_templates + plugin_templates

    adapter_templates = list(sync_engine.ADAPTER_TEMPLATES.glob(f"*{sync_engine.TEMPLATE_SUFFIX}"))
    all_templates += adapter_templates

    for tmpl in all_templates:
        if not tmpl.exists():
            logging.warning(f"Template not found: {tmpl}")
            continue
        try:
            rendered = sync_engine.render_with_extra_subs(tmpl, subs, extra_subs)
            output_name = sync_engine.get_output_name(tmpl)
            output_path = sync_engine.VAULT_ROOT / output_name

            if args.dry_run:
                logging.info(f"[DRY RUN] Would write: {output_path.relative_to(sync_engine.VAULT_ROOT)}")
            else:
                if not atomic_write(output_path, rendered):
                    logging.error(f"❌ Failed to write: {output_name}")
                    sys.exit(1)
                logging.info(f"  ✓ {output_name}")
        except Exception as e:
            logging.error(f"❌ Error rendering {tmpl.name}: {e}")
            sys.exit(1)

    logging.info("✅ Sync Completed Successfully.")
    logging.info(f"Summary: {mcp_count} MCP Servers | {wf_count} Workflow Skills | {fn_count} Functional Skills")


if __name__ == "__main__":
    main()
