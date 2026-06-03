#!/usr/bin/env python3
"""
linter.py — Intent Routing Map and Folder Map Linter
Validates the consistency of:
1. Folder Map: checks for unresolved placeholders {{key}} and verifies paths exist.
2. Rule IDs: parses Intent_Map.md and verifies rules exist in .ai_action_rules.md.
3. Agents: verifies referenced agents exist in 00_System/Agents/.
"""

import re
import sys
import logging
from pathlib import Path

# Cấu hình logging
logging.basicConfig(level=logging.INFO, format="%(message)s")

# Đảm bảo root path có trong sys.path để import được core
VAULT_ROOT = Path(__file__).parent.parent.resolve()
if str(VAULT_ROOT) not in sys.path:
    sys.path.append(str(VAULT_ROOT))

try:
    from core.config_manager import load_effective_config
    from core.resolver import resolve_folder_map
except ImportError as e:
    logging.critical(f"❌ Lỗi import core module: {e}")
    sys.exit(1)

# Các đường dẫn tĩnh
INTENT_MAP_FILE = VAULT_ROOT / "00_System" / "Meta" / "Intent_Map.md"
ACTION_RULES_FILE = VAULT_ROOT / ".ai_action_rules.md"
AGENTS_DIR = VAULT_ROOT / "00_System" / "Agents"

# Whitelist các chiến lược/giao thức được phép trong Intent Map (không cần file Agent tương ứng)
STRATEGY_WHITELIST = {
    "Vault-first",
    "Hybrid Synthesis",
    "PM Mode",
    "PM Mode + IPO Check",
    "MCP Sync Bridge",
    "Extension Bridge",
    "MCP Hub Protocol"
}

def check_folder_map() -> bool:
    """Kiểm tra tính nhất quán của folder_map."""
    logging.info("📁 Đang kiểm tra Folder Map...")
    success = True
    
    try:
        config = load_effective_config(VAULT_ROOT)
        folder_map = config.get("folder_map", {})
    except Exception as e:
        logging.error(f"❌ Không thể nạp effective config: {e}")
        return False

    # 1. Kiểm tra circular dependency và resolve placeholders
    try:
        resolved_fm = resolve_folder_map(folder_map)
    except Exception as e:
        logging.error(f"❌ Lỗi phân giải folder_map: {e}")
        return False

    # 2. Kiểm tra các tham chiếu chưa được giải quyết {{key}}
    for key, val in resolved_fm.items():
        if isinstance(val, str) and "{{" in val:
            unresolved = re.findall(r"\{\{(\w+)\}\}", val)
            logging.error(f"❌ Lỗi: Thư mục '{key}' chứa tham chiếu không tồn tại: {', '.join(unresolved)}")
            success = False

    # 3. Kiểm tra sự tồn tại của thư mục/file vật lý trên đĩa
    for key, val in resolved_fm.items():
        if not val or not isinstance(val, str):
            continue
            
        # Bỏ qua các placeholder chưa được resolve để tránh báo lỗi đường dẫn sai
        if "{{" in val:
            continue
            
        path = (VAULT_ROOT / val).resolve()
        if not path.exists():
            logging.error(f"❌ Lỗi: Thư mục/File '{key}' trỏ tới path không tồn tại trên đĩa: '{val}'")
            success = False
            
    if success:
        logging.info("  ✓ Folder Map hoàn toàn nhất quán và tồn tại trên đĩa.")
    return success

def parse_intent_map() -> tuple[set[str], set[str], bool]:
    """Phân tích Intent_Map.md để trích xuất Rule IDs và Agents."""
    if not INTENT_MAP_FILE.exists():
        logging.error(f"❌ Không tìm thấy file Intent Map tại: {INTENT_MAP_FILE}")
        return set(), set(), False

    logging.info("🗺️  Đang đọc Intent Map...")
    content = INTENT_MAP_FILE.read_text(encoding="utf-8")
    
    rule_ids = set()
    agents = set()

    # 1. Trích xuất Rule IDs từ phần Always-On
    # Tìm kiếm các mã như A-12, A-10...
    always_on_matches = re.findall(r"A-\d+[a-z]?", content)
    for m in always_on_matches:
        rule_ids.add(m)

    # 2. Trích xuất Rule IDs và Agents từ bảng Intent Routing Table
    lines = content.splitlines()
    in_table = False
    for line in lines:
        if "|" in line:
            # Bỏ qua dòng header và separator
            if "Intent" in line or "---" in line:
                continue
            
            parts = [p.strip() for p in line.split("|")]
            # Table format: | Intent | Trigger Keywords | Target (Rule → Sub-protocol / Agent) | Dependencies... |
            if len(parts) >= 4:
                target_col = parts[3]
                # Trích xuất Rule ID (vd: A-1, A-7)
                rule_match = re.search(r"A-\d+[a-z]?", target_col)
                if rule_match:
                    rule_ids.add(rule_match.group(0))
                
                # Trích xuất Agent/Strategy (sau dấu → hoặc ->)
                agent_match = re.search(r"(?:→|->)\s*([^\|]+)", target_col)
                if agent_match:
                    # Trích xuất tên sạch, loại bỏ markdown bold/italic
                    agent_name = agent_match.group(1).strip()
                    agent_name = re.sub(r"\*\*|\*", "", agent_name).strip()
                    if agent_name:
                        agents.add(agent_name)

    return rule_ids, agents, True

def check_rules(referenced_rules: set[str]) -> bool:
    """Kiểm tra sự tồn tại của Rule IDs trong .ai_action_rules.md."""
    if not ACTION_RULES_FILE.exists():
        logging.error(f"❌ Không tìm thấy file Action Rules tại: {ACTION_RULES_FILE}")
        return False

    logging.info("📜 Đang kiểm tra tính hợp lệ của Action Rules...")
    content = ACTION_RULES_FILE.read_text(encoding="utf-8")
    
    # Tìm tất cả các tiêu đề rule dạng ## A-X:
    defined_rules = set(re.findall(r"^##\s+(A-\d+[a-z]?):", content, re.MULTILINE))
    
    success = True
    for r in referenced_rules:
        if r not in defined_rules:
            logging.error(f"❌ Lỗi: Rule '{r}' được tham chiếu trong Intent Map nhưng không được định nghĩa trong Action Rules.")
            success = False
            
    if success:
        logging.info(f"  ✓ Tất cả {len(referenced_rules)} Rules tham chiếu đều hợp lệ.")
    return success

def check_agents(referenced_agents: set[str]) -> bool:
    """Kiểm tra sự tồn tại của Agent files/dirs trong 00_System/Agents/registry.json."""
    registry_file = AGENTS_DIR / "registry.json"
    if not registry_file.exists():
        logging.error(f"❌ File Agent Registry không tồn tại: {registry_file}")
        return False

    logging.info("🤖 Đang kiểm tra sự tồn tại của các Agents...")
    
    try:
        import json
        with open(registry_file, "r", encoding="utf-8") as f:
            registry_data = json.load(f)
            # registry.json is a dict of agents directly
            existing_agents = set(registry_data.keys())
    except Exception as e:
        logging.error(f"❌ Lỗi đọc registry.json: {e}")
        return False

    success = True
    for a in referenced_agents:
        # Bỏ qua nếu là chiến lược/giao thức nằm trong whitelist
        if a in STRATEGY_WHITELIST:
            continue
            
        # Kiểm tra xem agent có tồn tại trong thư mục Agents không
        if a not in existing_agents:
            logging.error(f"❌ Lỗi: Agent '{a}' được tham chiếu trong Intent Map nhưng không tồn tại trong Registry ({AGENTS_DIR.name}/registry.json).")
            success = False
            
    if success:
        logging.info("  ✓ Tất cả Agents được tham chiếu đều tồn tại trong Registry.")
    return success

def main():
    logging.info("🔍 Bắt đầu chạy Linter kiểm tra hệ thống...")
    
    folder_ok = check_folder_map()
    
    rule_ids, agents, intent_ok = parse_intent_map()
    if not intent_ok:
        sys.exit(1)
        
    rules_ok = check_rules(rule_ids)
    agents_ok = check_agents(agents)
    
    if folder_ok and rules_ok and agents_ok:
        logging.info("\n✅ LINTER PASS: Hệ thống hoàn toàn nhất quán!")
        sys.exit(0)
    else:
        logging.error("\n❌ LINTER FAIL: Phát hiện lỗi bất nhất trong hệ thống.")
        sys.exit(1)

if __name__ == "__main__":
    main()
