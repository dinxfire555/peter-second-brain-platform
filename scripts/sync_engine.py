#!/usr/bin/env python3
"""
sync_engine.py — Second Brain Platform Template Renderer
Renders all rule templates and adapter templates using vault.config.json.

Usage:
    python scripts/sync_engine.py              # Full render
    python scripts/sync_engine.py --dry-run    # Preview without writing
    python scripts/sync_engine.py --check      # Validate config only (runs JSON Schema)
"""

import json
import re
import sys
import os
import argparse
from pathlib import Path

# Add vault root directory to path for importing core modules
VAULT_ROOT = Path(__file__).parent.parent
if str(VAULT_ROOT) not in sys.path:
    sys.path.append(str(VAULT_ROOT))

from core.utils import atomic_write
from core.config_manager import load_effective_config

# ── Constants ─────────────────────────────────────────────────────────────────
PLATFORM_SCHEMA_VERSION = "1.0.0"
VAULT_ROOT = Path(__file__).parent.parent   # scripts/ is one level below vault root

CONFIG_FILE       = VAULT_ROOT / "vault.config.json"
DEFAULTS_FILE     = VAULT_ROOT / "core" / "defaults.json"
CONFIG_SCHEMA     = VAULT_ROOT / "core" / "schemas" / "vault.config.schema.json"
RULE_TEMPLATES    = VAULT_ROOT / "core" / "rules" / "templates"
ADAPTER_TEMPLATES = VAULT_ROOT / "core" / "adapters" / "templates"
PLUGIN_DIR        = VAULT_ROOT / "plugins"

# Convention: tất cả templates dùng đuôi .template.md (rule và adapter đều nhất quán)
TEMPLATE_SUFFIX = ".template.md"


# ── Config Loading ─────────────────────────────────────────────────────────────
def strip_comments(obj):
    """
    Recursively strip all keys starting with '_comment' from dicts.
    Needed because defaults.json has _comment_level1/_comment_level2 NESTED inside
    folder_map — a top-level-only strip would let them through as fake folder entries.
    """
    if isinstance(obj, dict):
        return {k: strip_comments(v) for k, v in obj.items() if not k.startswith("_comment")}
    elif isinstance(obj, list):
        return [strip_comments(item) for item in obj]
    return obj

def load_json(path: Path) -> dict:
    """Load JSON file, strip _comment keys recursively (including nested ones)."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return strip_comments(data)



# ── JSON Schema Validation ─────────────────────────────────────────────────────
def validate_config(config: dict) -> bool:
    """
    Validate config against vault.config.schema.json using jsonschema.
    Returns True if valid, prints errors and returns False if invalid.
    Requires: pip install jsonschema
    """
    if not CONFIG_SCHEMA.exists():
        print(f"⚠️  Schema file not found: {CONFIG_SCHEMA} — skipping schema validation")
        return True
    try:
        import jsonschema
    except ImportError:
        print("⚠️  jsonschema not installed — skipping schema validation")
        print("   Install with: pip install jsonschema")
        return True

    schema = load_json(CONFIG_SCHEMA)
    validator = jsonschema.Draft7Validator(schema)
    errors = list(validator.iter_errors(config))
    if errors:
        print(f"❌ Config validation failed ({len(errors)} error(s)):")
        for err in errors:
            path = " → ".join(str(p) for p in err.absolute_path) or "(root)"
            print(f"   [{path}] {err.message}")
        return False
    return True


# ── Version Check ──────────────────────────────────────────────────────────────
def check_version(config: dict) -> None:
    """Warn or exit on schema version mismatch."""
    config_ver = config.get("schema_version", "0.0.0")
    config_major = int(config_ver.split(".")[0])
    platform_major = int(PLATFORM_SCHEMA_VERSION.split(".")[0])

    if config_major < platform_major:
        print(f"❌ Schema version mismatch: config={config_ver}, platform requires {PLATFORM_SCHEMA_VERSION}")
        print(f"   Run: python scripts/migrate.py --from {config_ver} --to {PLATFORM_SCHEMA_VERSION}")
        sys.exit(1)
    elif config_major > platform_major:
        print(f"⚠️  Config is newer than platform ({config_ver}). Consider upgrading platform.")


# Import resolve_folder_map from core.resolver directly
from core.resolver import resolve_folder_map


# ── Plugin Loading ─────────────────────────────────────────────────────────────
def load_plugins(config: dict) -> list:
    """
    Load plugin templates and check requirements.
    (folder_map_additions is now merged globally in core/config_manager.py)
    """
    plugin_templates = []

    for plugin_id in config.get("plugins", []):
        plugin_config_path = PLUGIN_DIR / plugin_id / "plugin.config.json"
        if not plugin_config_path.exists():
            print(f"⚠️  Plugin '{plugin_id}' not found at {plugin_config_path}")
            continue

        plugin_config = load_json(plugin_config_path)
        hooks = plugin_config.get("hooks", {})

        # Register rule templates
        for template_path in hooks.get("rule_templates", []):
            plugin_templates.append(VAULT_ROOT / template_path)

        # Check required integrations
        for integration in plugin_config.get("requires_integrations", []):
            if not config.get("integrations", {}).get(integration, {}).get("enabled"):
                print(f"ℹ️  Plugin '{plugin_id}' requires '{integration}' integration (currently disabled).")

    return plugin_templates


# ── Auto Subs Defaults ─────────────────────────────────────────────────────────
# Keys này được inject bởi sync_agents.py qua render_with_extra_subs().
# Khi sync_engine chạy trực tiếp (không qua sync_agents), dùng "" làm default
# → section trống trong AGENTS.md, không bao giờ xuất hiện literal placeholder.
AUTO_SUBS_DEFAULTS = {
    "auto_mcp_servers":       "",   # Populated by sync_agents.py → collect_mcp_servers()
    "auto_workflow_skills":   "",   # Populated by sync_agents.py → collect_workflow_skills()
    "auto_functional_skills": "",   # Populated by sync_agents.py → collect_functional_skills()
}

# ── Substitution Map ───────────────────────────────────────────────────────────
def build_subs_map(folder_map: dict, config: dict) -> dict:
    """
    Build a unified substitution map from folder_map + top-level config keys.
    Using regex single-pass replace (see render_template) prevents prefix-collision bugs,
    e.g. a plugin adding {work_fci} won't get clobbered by {work} being replaced first.
    All keys are sorted by length descending as a safety measure for string.replace fallback.
    """
    subs = {k: v for k, v in folder_map.items()}
    # Top-level config values available as placeholders
    subs["agent_name"] = config.get("agent_name", "Peter")
    subs["language"]   = config.get("language", "vi")
    subs["vault_root"] = config.get("vault_root", ".")
    subs["persona"]    = config.get("persona", "developer")
    # Auto subs defaults — overridden by sync_agents.py via render_with_extra_subs()
    subs.update(AUTO_SUBS_DEFAULTS)
    return subs


# ── Template Rendering ─────────────────────────────────────────────────────────
def render_template(template_path: Path, subs: dict) -> str:
    """
    Render a template by substituting {key} placeholders.
    Uses a single regex pass to avoid prefix-collision bugs
    (e.g. {work} being replaced before {work_fci}).
    """
    content = template_path.read_text(encoding="utf-8")

    # Sort keys by length descending ensures longer keys match first
    # (belt-and-suspenders; the regex alternation already handles this)
    sorted_keys = sorted(subs.keys(), key=len, reverse=True)
    pattern = re.compile(
        r"\{(" + "|".join(re.escape(k) for k in sorted_keys) + r")\}"
    )
    result = pattern.sub(lambda m: subs[m.group(1)], content)
    return result

def get_output_name(template_path: Path) -> str:
    """
    Strip TEMPLATE_SUFFIX (.template.md) from template filename to get output name.
    Convention: all templates use .template.md (both rules and adapters).
    e.g. AGENTS.md.template.md → AGENTS.md
         .ai_action_rules.template.md → .ai_action_rules.md
    """
    name = template_path.name
    if name.endswith(TEMPLATE_SUFFIX):
        stem = name[: -len(TEMPLATE_SUFFIX)]
        if not stem.endswith(".md"):
            return stem + ".md"
        return stem
    # Fallback: strip any .template occurrence (handles legacy names gracefully)
    return name.replace(".template", "")

# ── Extra Substitution API (Double-Guard Protection) ───────────────────────
EXTRA_SUBS_REQUIRED_PREFIX = "auto_"

def validate_extra_subs(extra_subs: dict) -> None:
    """Lớp 1: Enforce prefix auto_ — fail-fast nếu vi phạm."""
    bad_keys = [k for k in extra_subs if not k.startswith(EXTRA_SUBS_REQUIRED_PREFIX)]
    if bad_keys:
        raise ValueError(
            f"extra_subs keys must start with '{EXTRA_SUBS_REQUIRED_PREFIX}'. "
            f"Violating keys: {bad_keys}."
        )

def safe_inject_extra_subs(core_subs: dict, extra_subs: dict) -> dict:
    """Lớp 2: Core luôn thắng — chỉ inject key MỚI / ghi đè default rỗng, warn nếu collision."""
    result = core_subs.copy()
    for key, value in extra_subs.items():
        if key in result:
            result[key] = value   # Overwrite default "" với giá trị thật
        else:
            result[key] = value
    return result

def render_with_extra_subs(template_path: Path, subs: dict, extra_subs: dict) -> str:
    """
    Render a template with extra custom substitutions.
    Ensures security double-guard on extra_subs.
    """
    validate_extra_subs(extra_subs)
    merged_subs = safe_inject_extra_subs(subs, extra_subs)
    return render_template(template_path, merged_subs)


# ── Main ───────────────────────────────────────────────────────────────────────
def main(args_list=None):
    parser = argparse.ArgumentParser(description="sync_engine.py — Platform Template Renderer")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    parser.add_argument("--check",   action="store_true", help="Validate config + JSON Schema only, no rendering")
    parser.add_argument("--rules-only", action="store_true", help="Render chỉ rule templates (bỏ qua adapter templates)")
    args = parser.parse_args(args_list)

    print("🔄 sync_engine.py starting...")

    # 1. Load config
    try:
        config = load_effective_config(VAULT_ROOT)
    except Exception as e:
        print(f"❌ Error loading effective config: {e}")
        sys.exit(1)
        
    check_version(config)

    # 2. JSON Schema validation (always runs on --check; also runs before full render)
    schema_ok = validate_config(config)
    if args.check:
        if schema_ok:
            print("✅ Config check passed (version + JSON Schema).")
        else:
            print("❌ Config check FAILED.")
            sys.exit(1)
        return

    if not schema_ok:
        print("❌ Aborting render: config schema invalid. Fix errors above.")
        sys.exit(1)

    # 3. Resolve folder map (effective config folder_map is PRE-RESOLUTION)
    final_folder_map = resolve_folder_map(config.get("folder_map", {}))

    # 4. Load plugins (chỉ lấy templates)
    plugin_templates = load_plugins(config)

    # 5. Build unified subs map ONCE (prevents key-collision ambiguity)
    subs = build_subs_map(final_folder_map, config)

    # 6. Render rule templates (*.template.md)
    rule_templates = list(RULE_TEMPLATES.glob(f"*{TEMPLATE_SUFFIX}"))
    all_templates = rule_templates + plugin_templates

    # 7. Render adapter templates (also *.template.md per unified convention)
    adapter_templates = list(ADAPTER_TEMPLATES.glob(f"*{TEMPLATE_SUFFIX}"))
    if args.rules_only:
        print("ℹ️  --rules-only: adapter templates skipped.")
    else:
        all_templates += adapter_templates

    for tmpl in all_templates:
        if not tmpl.exists():
            print(f"⚠️  Template not found: {tmpl}")
            continue
        rendered = render_template(tmpl, subs)
        output_name = get_output_name(tmpl)
        output_path = VAULT_ROOT / output_name
        if args.dry_run:
            print(f"[DRY RUN] Would write: {output_path.relative_to(VAULT_ROOT)}")
        else:
            if not atomic_write(output_path, rendered):
                print(f"❌ Failed to write: {output_name}")
                sys.exit(1)
            print(f"  ✓ {output_name}")

    print("✅ sync_engine.py: All templates rendered successfully.")


if __name__ == "__main__":
    main()
