#!/usr/bin/env python3
"""
validate.py — Platform Full Verification Runner
Wraps all platform checks into a single command.
Supports graceful skip for Phase D scripts not yet created (existence guard).

Usage:
    python scripts/validate.py           # Run all checks
    python scripts/validate.py --all     # Same as above (explicit)
    python scripts/validate.py --schema  # Schema check only
    python scripts/validate.py --paths   # Path audit only
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent
VAULT_ROOT = SCRIPTS.parent

def run(cmd: list, label: str) -> bool:
    """Run a command, print result, return True if passed."""
    print(f"\n{'─'*60}")
    print(f"▶  {label}")
    print(f"   {' '.join(str(c) for c in cmd)}")
    print(f"{'─'*60}")
    result = subprocess.run(cmd, cwd=VAULT_ROOT)
    if result.returncode == 0:
        print(f"✅ PASS: {label}")
        return True
    else:
        print(f"❌ FAIL: {label}")
        return False

def run_if_exists(cmd: list, label: str, script_path: Path) -> bool:
    """
    Run check command only if the script exists.
    If the script is missing, warn and skip (returns True to not block validate --all).
    Consistent with D5 graceful degradation philosophy.
    """
    if not script_path.exists():
        print(f"\n{'─'*60}")
        print(f"⚠️  SKIP: {label}")
        print(f"   {script_path.name} not found — not yet implemented.")
        print(f"   This is expected during incremental Phase D rollout.")
        print(f"{'─'*60}")
        return True  # PASS — not a failure, just not yet created
    return run(cmd, label)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Platform Verification Runner")
    parser.add_argument("--all",    action="store_true", help="Run all checks (default)")
    parser.add_argument("--schema", action="store_true", help="Schema validation only")
    parser.add_argument("--paths",  action="store_true", help="Hardcoded path audit only")
    parser.add_argument("--rules",  action="store_true", help="Rules-only render check (sync_engine.py --rules-only --check)")
    parser.add_argument("--mcp",    action="store_true", help="MCP config check (sync_mcp.py --check). Graceful skip if missing.")
    parser.add_argument("--linter", action="store_true", help="Intent Map and Folder Map consistency linter")
    args = parser.parse_args()

    run_all = args.all or (not args.schema and not args.paths
                           and not args.rules and not args.mcp and not args.linter)

    results = []

    if run_all or args.schema:
        results.append(run(
            [sys.executable, SCRIPTS / "sync_engine.py", "--check"],
            "Config + JSON Schema validation"
        ))

    if run_all or args.paths:
        results.append(run(
            [sys.executable, SCRIPTS / "audit_paths.py"],
            "Hardcoded path audit (engine files only)"
        ))

    if run_all or args.rules:
        results.append(run_if_exists(
            [sys.executable, SCRIPTS / "sync_engine.py", "--rules-only", "--check"],
            "Rules-only render check",
            SCRIPTS / "sync_engine.py"
        ))

    if run_all or args.mcp:
        results.append(run_if_exists(
            [sys.executable, SCRIPTS / "sync_mcp.py", "--check"],
            "MCP config check (graceful if missing)",
            SCRIPTS / "sync_mcp.py"
        ))

    if run_all or args.linter:
        results.append(run_if_exists(
            [sys.executable, SCRIPTS / "linter.py"],
            "Intent Map Linter & Folder Map Validation",
            SCRIPTS / "linter.py"
        ))

    print(f"\n{'='*60}")
    passed = sum(results)
    total  = len(results)
    if passed == total:
        print(f"✅ ALL CHECKS PASSED ({passed}/{total})")
        sys.exit(0)
    else:
        print(f"❌ {total - passed}/{total} CHECK(S) FAILED")
        sys.exit(1)

if __name__ == "__main__":
    main()
