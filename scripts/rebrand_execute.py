import os
from pathlib import Path
import shutil

def backup_file(file_path):
    bak_path = str(file_path) + ".bak_rebrand"
    if not os.path.exists(bak_path):
        shutil.copy2(file_path, bak_path)

def replace_in_file(file_path, replacements):
    path = Path(file_path)
    if not path.exists():
        return
    
    backup_file(path)
    
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
        
    new_content = content
    for old, new in replacements.items():
        new_content = new_content.replace(old, new)
        
    if new_content != content:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        print(f"✅ Đã thay thế trong: {path}")

def main():
    base_dir = Path.cwd()
    
    # 1. core/rules/templates/.ai_action_rules.template.md
    rules_md = base_dir / "core" / "rules" / "templates" / ".ai_action_rules.template.md"
    rules_replacements = {
        "# PETER —": "# [PLATFORM] —",
        "Peter PHẢI": "{agent_name} PHẢI",
        "Peter_Inbox_": "AI_Inbox_",
        "peter_inbox:": "ai_inbox:",
        "Suy nghĩ của Peter": "Suy nghĩ của {agent_name}",
        "hệ thống Peter": "hệ thống {agent_name}",
        "do Peter tạo ra": "do {agent_name} tạo ra",
        "Peter đã làm": "{agent_name} đã làm",
        "Peter đã sẵn sàng": "{agent_name} đã sẵn sàng",
        # Fix missing ones contextually:
        "Peter cần": "{agent_name} cần",
        "Peter không": "{agent_name} không",
        "Peter tự": "{agent_name} tự",
        "Peter được": "{agent_name} được",
        "Peter sẽ": "{agent_name} sẽ",
        "Peter đang": "{agent_name} đang",
        "Peter phải": "{agent_name} phải",
        # The specific cases from ID 24 & 25 where Peter is used:
        "Peter phát hiện": "{agent_name} phát hiện",
        "Peter trả lời": "{agent_name} trả lời",
        "Peter hiểu": "{agent_name} hiểu",
        "Peter gặp": "{agent_name} gặp"
    }
    replace_in_file(rules_md, rules_replacements)
    
    # Let's do a catch-all safe replacement for Persona in rules_md 
    # to catch remaining standalone "Peter" but ignoring "Peter Extractor"
    if rules_md.exists():
        with open(rules_md, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        new_lines = []
        for line in lines:
            if "Peter Extractor" not in line and "Peter_Inbox" not in line and "# PETER" not in line:
                # safe replace Peter with {agent_name}
                line = line.replace("Peter ", "{agent_name} ")
                line = line.replace("Peter,", "{agent_name},")
                line = line.replace("Peter.", "{agent_name}.")
                line = line.replace("Peter:", "{agent_name}:")
            new_lines.append(line)
            
        with open(rules_md, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
    # 2. setup.py
    setup_py = base_dir / "setup.py"
    setup_replacements = {
        "Peter Platform requires": "[PLATFORM] requires",
        "Hệ thống Peter Second Brain": "Hệ thống [PLATFORM] Second Brain"
    }
    replace_in_file(setup_py, setup_replacements)

    print("✅ Hoàn tất script Replace.")

if __name__ == "__main__":
    main()
