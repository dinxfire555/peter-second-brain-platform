# scripts/audit_paths.py
# Cross-platform hardcoded path auditor — ENGINE FILES ONLY
# Usage: python scripts/audit_paths.py
#
# Chiến lược: Whitelist (chỉ scan engine dirs) thay vì blacklist (scan tất cả rồi loại trừ)
# Lý do: Vault content (notes, 30_Knowledge, 00_System docs...) chứa tên "Kyu", "Dropbox"
#        hợp lệ trong ngữ cảnh ghi chú cá nhân → false positive nếu scan toàn vault.
#        Generated files (AGENTS.md, .ai_action_rules.md) là OUTPUT hợp lệ → cũng exclude.

import re, sys
from pathlib import Path

VAULT_ROOT = Path(".").resolve()

# ── Whitelist: CHỈ scan những thư mục này (engine files) ──────────────────────
ENGINE_DIRS = [
    "core",       # templates, schemas, defaults, migrations
    "scripts",    # sync_engine.py, audit_paths.py, validate.py...
    "plugins",    # plugin.config.json và rule templates
    "tools",      # MCP-Hub, etc.
    "ai_workflows", # workflows and skills
]

# Engine files đơn lẻ nằm ngoài ENGINE_DIRS
ENGINE_FILES = [
    "00_System/Meta/Intent_Map.md",
    "init.py",
    "setup.py",
]

# ── Generated files (output của sync_engine.py — KHÔNG phải source) ────────────
GENERATED_FILES = {
    "AGENTS.md", "GEMINI.md", "CLAUDE.md",
    ".ai_action_rules.md", ".ai_rules.md",
    ".brain/brain.data.json",
}

INCLUDE_EXT = {".md", ".json", ".py", ".bat", ".ps1", ".vbs"}

# ── Patterns ────────────────────────────────────────────────────────────────────
PATTERNS = {
    "absolute_win_path" : re.compile(r"[A-Z]:\\|[A-Z]:/"),
    "username_hardcoded": re.compile(r"\bKyu\b"),
    "dropbox_path"      : re.compile(r"\bDropbox\b"),
    "hardcoded_folders" : re.compile(
        r"\b(40_Creative_Lab|30_Brain_Atlas|10_Work_FCI|01_Inbox|00_System)\b"
    ),
}

# hardcoded_folders chỉ sai trong TEMPLATE files (phải dùng {placeholder})
TEMPLATE_ONLY_PATTERNS = {"hardcoded_folders"}
TEMPLATE_DIRS = {"core/rules/templates", "core/adapters/templates"}

findings = []

def audit_file(fpath: Path):
    rel_path = str(fpath.relative_to(VAULT_ROOT)).replace("\\", "/")
    if rel_path == "scripts/audit_paths.py":
        return  # Bỏ qua chính nó để tránh false positive từ định nghĩa regex
    if fpath.name in GENERATED_FILES or rel_path in GENERATED_FILES:
        return  # Generated output — bỏ qua
    if fpath.suffix not in INCLUDE_EXT:
        return
    try:
        content = fpath.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return
    for pname, pattern in PATTERNS.items():
        if pname == "absolute_win_path" and fpath.suffix == ".md":
            continue  # Bỏ qua check đường dẫn tuyệt đối trong tài liệu markdown
        if pname in TEMPLATE_ONLY_PATTERNS:
            if not any(rel_path.startswith(td) for td in TEMPLATE_DIRS):
                continue
        for i, line in enumerate(content.splitlines(), 1):
            if pattern.search(line):
                findings.append((pname, rel_path, i, line.strip()))

# Scan engine dirs (whitelist)
for dir_name in ENGINE_DIRS:
    dir_path = VAULT_ROOT / dir_name
    if not dir_path.exists():
        continue
    for fpath in dir_path.rglob("*"):
        if fpath.is_file():
            audit_file(fpath)

# Scan engine files nằm ngoài ENGINE_DIRS
for file_rel in ENGINE_FILES:
    fpath = VAULT_ROOT / file_rel
    if fpath.exists():
        audit_file(fpath)

# Report
if not findings:
    print("✅ No hardcoded paths found in engine files.")
else:
    print(f"⚠️  Found {len(findings)} issue(s) in engine files:\n")
    for pname, fpath, lineno, text in findings:
        print(f"  [{pname}] {fpath}:{lineno}")
        print(f"           → {text[:120]}")
    sys.exit(1)
