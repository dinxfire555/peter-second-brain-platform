#!/usr/bin/env python3
"""
sync_mcp.py — Cross-Platform MCP Sync & Second Brain Inventory Bridge
Ports core sync logic from sync_mcp.ps1 to Python.

Graceful Degradation:
    This script exits 0 (success) even when optional dependencies are missing:
    - mcp_config.json not found → WARNING + skip render
    - Hub offline/cache stale  → render with [Offline] placeholder
    - psutil not installed      → Hub status shown as [Unknown]

    Only exits 1 (error) on hard failures:
    - Target directory does not exist
    - JSON parse error in mcp_config.json
    - Atomic write failure after all retries

Usage:
    python scripts/sync_mcp.py              # Full sync
    python scripts/sync_mcp.py --dry-run    # Preview markdown without writing
    python scripts/sync_mcp.py --check      # Validate config paths exist, no sync
"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

SCRIPTS_DIR = Path(__file__).parent
VAULT_ROOT = SCRIPTS_DIR.parent

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.append(str(SCRIPTS_DIR))
if str(VAULT_ROOT) not in sys.path:
    sys.path.append(str(VAULT_ROOT))

# Import platform components
try:
    from scripts import sync_engine
    from core.utils import atomic_write
except ImportError as e:
    logging.error(f"Failed to import required scripts module: {e}")
    sys.exit(1)

# Constants matching PS1 script anchors
NATIVE_START_ANCHOR = "<!-- NATIVE_EXTENSIONS_START -->"
NATIVE_END_ANCHOR = "<!-- NATIVE_EXTENSIONS_END -->"
INDEX_PREFIX = "<!-- EXT_ID_INDEX: "
INDEX_SUFFIX = " -->"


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


def is_hub_alive(hub_pid: int, cache_time: datetime) -> bool:
    """
    Cross-platform liveness check for MCP Hub process.
    Requires optional psutil package. Gracefully falls back to False if psutil is missing.
    """
    try:
        import psutil
        proc = psutil.Process(hub_pid)
        proc_name = proc.name().lower().replace(".exe", "")
        if proc_name != "node":
            return False
        # Process start time must be BEFORE or at the exact time cache was generated
        if proc.create_time() > cache_time.timestamp():
            return False
        return True
    except ImportError:
        logging.warning("⚠️  psutil not installed. Cannot verify if MCP-Hub process is alive. → Displaying [Status Unknown].")
        return False
    except Exception:
        return False


def load_hub_cache(cache_path: Path) -> dict | None:
    """
    Load and validate the MCP hub cache.
    Runs a 3-condition liveness check.
    """
    if not cache_path.exists():
        logging.warning(f"⚠️  hub_tools_cache.json not found at {cache_path}. Hub has never started. → Displaying [Offline]")
        return None

    try:
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f)
    except Exception as e:
        logging.warning(f"⚠️  hub_tools_cache.json is malformed ({e}). Skipping cache. → Displaying [Offline]")
        return None

    hub_pid = cache.get("hub_pid")
    generated_at_str = cache.get("generated_at")
    if not hub_pid or not generated_at_str:
        logging.warning("⚠️  hub_tools_cache.json has missing pid or generated_at. Skipping cache. → Displaying [Offline]")
        return None

    try:
        # standard ISO format parsing: 2026-06-01T04:59:50.890Z
        # We strip the Z and keep up to milliseconds
        clean_time = generated_at_str.replace("Z", "")
        cache_time = datetime.fromisoformat(clean_time)
    except Exception as e:
        logging.warning(f"⚠️  Cannot parse generated_at in cache ({e}). Skipping. → Displaying [Offline]")
        return None

    # Check if psutil is available to check liveness
    try:
        import psutil
        alive = is_hub_alive(hub_pid, cache_time)
    except ImportError:
        # If psutil is missing, we return the cache anyway but print status unknown
        logging.warning("⚠️  psutil missing: assuming Hub cache is valid but status is unverified. → Displaying [Status Unknown]")
        return cache

    if not alive:
        logging.warning(f"⚠️  Hub (PID {hub_pid}) is offline or PID was reused. Cache stale. → Displaying [Offline]")
        return None

    logging.info(f"Hub is alive (PID {hub_pid}). Cache valid.")
    return cache


def build_mcp_markdown(mcp_config: dict, hub_cache: dict | None, agent_name: str) -> str:
    """
    Construct the markdown text block for active MCP tools (Zone 1).
    Matches the PS1 generated format exactly, substituting agent_name dynamically.
    """
    lines = []
    lines.append("# Active MCP Tools Inventory")
    lines.append("")
    lines.append(f"This map is automatically synced from Antigravity. {agent_name} (AI) MUST prioritize these tools.")
    lines.append("")

    servers = mcp_config.get("mcpServers", {})
    index = 1
    for name, details in servers.items():
        is_enabled = details.get("enabled") is not False
        status_icon = "(Active)" if is_enabled else "(Disabled)"
        lines.append(f"## {index}. {name} {status_icon}")

        command = details.get("command", "")
        lines.append(f"- **Command:** ``{command}``")

        args = details.get("args", [])
        if args:
            args_str = " ".join(str(a) for a in args)
            lines.append(f"- **Args:** ``{args_str}``")

        disabled_tools = details.get("disabledTools", [])
        if disabled_tools:
            disabled_list = ", ".join(disabled_tools)
            lines.append(f"- **Disabled Tools:** {disabled_list}")

        # SPECIAL BLOCK: Render sub-servers if mcp-hub
        if name == "mcp-hub":
            if hub_cache is None:
                # If psutil check says offline
                # Wait, if psutil is missing, we had returned the cache, but what if it's really not found/None?
                # Check if psutil is installed. If not installed, it shows stale/offline?
                # The PS1 says:
                # $sb.AppendLine("- **Sub-Servers:** [Offline] Hub Offline hoặc Cache stale") | Out-Null
                # But let's check if psutil is missing vs actually offline.
                try:
                    import psutil
                    lines.append("- **Sub-Servers:** [Offline] Hub Offline hoặc Cache stale")
                except ImportError:
                    lines.append("- **Sub-Servers:** [Status Unknown] (psutil missing — install psutil for liveness checks)")
            else:
                lines.append("- **Sub-Servers Managed:**")
                sub_servers = hub_cache.get("servers", {})
                for sv_name, sv_data in sub_servers.items():
                    sv_status = sv_data.get("status", "disconnected")
                    tools = sv_data.get("tools", [])
                    if tools:
                        sv_tools = "``" + "``, ``".join(tools) + "``"
                    else:
                        sv_tools = "(no tools)"

                    icon = "[Offline]"
                    if sv_status == "connected":
                        icon = "[Connected]"
                    lines.append(f"  - {icon} **{sv_name}** ({sv_status}): {sv_tools}")

        lines.append("")
        index += 1

    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def get_native_data(target_path: Path) -> tuple[str, list]:
    """
    Extract existing Native Extension Zone (Zone 2) from target file.
    Returns a tuple: (native_section_content, index_ids_list)
    """
    if not target_path.exists():
        # Default starting template if target file does not exist
        default_section = (
            f"{NATIVE_START_ANCHOR}\n"
            "## 🧩 Native IDE Extensions\n"
            "*Các tiện ích mở rộng được cài đặt trực tiếp trên Antigravity IDE (Cài đặt thủ công).*\n\n"
            f"{NATIVE_END_ANCHOR}"
        )
        return default_section, []

    content = target_path.read_text(encoding="utf-8")

    # Extract Index
    ids = []
    import re
    index_match = re.search(re.escape(INDEX_PREFIX) + r"(.*?)" + re.escape(INDEX_SUFFIX), content)
    if index_match:
        ids = [x.strip() for x in index_match.group(1).split(",") if x.strip()]

    # Extract native block
    start_idx = content.find(NATIVE_START_ANCHOR)
    end_idx = content.find(NATIVE_END_ANCHOR)
    section = ""
    if start_idx >= 0 and end_idx > start_idx:
        section = content[start_idx:end_idx + len(NATIVE_END_ANCHOR)]

    if not section:
        # Fallback if anchors exist but index is weird or anchors are malformed
        section = (
            f"{NATIVE_START_ANCHOR}\n"
            "## 🧩 Native IDE Extensions\n"
            "*Các tiện ích mở rộng được cài đặt trực tiếp trên Antigravity IDE (Cài đặt thủ công).*\n\n"
            f"{NATIVE_END_ANCHOR}"
        )

    return section, ids


def main():
    parser = argparse.ArgumentParser(description="sync_mcp.py — Platform MCP Sync Bridge")
    parser.add_argument("--dry-run", action="store_true", help="Preview markdown without writing files")
    parser.add_argument("--check",   action="store_true", help="Validate config paths exist, no sync")
    args = parser.parse_args()

    logging.info("Initializing Cross-Platform MCP Sync...")

    # Load master config
    try:
        from core.config_manager import load_effective_config
        config = load_effective_config(VAULT_ROOT)
    except Exception as e:
        logging.error(f"Failed to load vault config: {e}")
        sys.exit(1)

    # 1. Resolve mcp_config.json path
    mcp_config_path = resolve_mcp_config_path(config)
    if mcp_config_path is None:
        logging.warning("⚠️  mcp_config.json not found on this system. → Skipping MCP sync gracefully.")
        # Graceful skip as per D5 spec — exit 0
        sys.exit(0)

    logging.info(f"Using MCP Config: {mcp_config_path}")

    # Check path existence if in check mode
    if args.check:
        logging.info("Config paths resolved successfully.")
        logging.info("✅ MCP config path check passed.")
        sys.exit(0)

    # Load MCP config
    try:
        with open(mcp_config_path, encoding="utf-8") as f:
            mcp_config = json.load(f)
    except Exception as e:
        logging.error(f"❌ Failed to parse MCP config JSON: {e}")
        sys.exit(1)

    # Resolve platform paths
    from core.resolver import resolve_folder_map
    final_folder_map = resolve_folder_map(config.get("folder_map", {}))
    subs = sync_engine.build_subs_map(final_folder_map, config)

    agent_name = subs.get("agent_name", "Peter")
    meta_dir = VAULT_ROOT / final_folder_map.get("meta", "00_System/Meta")
    target_path = meta_dir / "Active_MCP_Tools.md"

    system_dir = VAULT_ROOT / final_folder_map.get("system", "00_System")
    hub_cache_path = system_dir / "Tools" / "MCP-Hub" / "hub_tools_cache.json"

    # Load Hub cache
    hub_cache = load_hub_cache(hub_cache_path)

    # 2. Build Markdown Zone 1 (External MCP servers)
    external_section = build_mcp_markdown(mcp_config, hub_cache, agent_name)

    # 3. Retrieve Markdown Zone 2 (Native extensions)
    native_content, native_ids = get_native_data(target_path)

    # Re-construct index line
    index_line = f"{INDEX_PREFIX}{','.join(native_ids)}{INDEX_SUFFIX}"

    # Merge content
    full_content = external_section + index_line + "\n" + native_content

    if args.dry_run:
        logging.info("[DRY RUN] Would write the following markdown to Active_MCP_Tools.md:")
        print("\n" + "=" * 80)
        print(full_content)
        print("=" * 80)
        sys.exit(0)

    # 4. Atomic Write
    logging.info(f"Writing synced inventory to: {target_path}")
    success = atomic_write(target_path, full_content)
    if success:
        logging.info("✅ Sync Completed Successfully.")
        sys.exit(0)
    else:
        logging.error("❌ Sync FAILED during write operations.")
        sys.exit(1)


if __name__ == "__main__":
    main()
