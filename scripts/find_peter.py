import os
import re
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Scan for the word 'Peter' and categorize occurrences.")
    parser.add_argument("--engine-only", action="store_true", help="Only scan engine files")
    args = parser.parse_args()

    # Base path
    base_dir = Path.cwd()

    # Exclude logic
    exclude_dirs = [
        "01_Inbox", "notes", "99_Archive", ".git", "core/rules/generated", ".brain"
    ]
    
    # Files to include explicitly (glob patterns)
    if args.engine_only:
        include_patterns = [
            "core/rules/templates/*.md",
            "core/personas/*.json",
            "scripts/*.py",
            "setup.py",
            "init.py",
            "plugins/**/plugin.config.json",
            "*.env",
            "*.env.example"
        ]
    else:
        # Fallback to scanning everything not excluded
        include_patterns = ["**/*"]

    # Gather files
    files_to_scan = set()
    for pattern in include_patterns:
        # Use rglob for deep patterns, glob for flat
        if "**" in pattern:
            matches = base_dir.rglob(pattern.replace("**/", ""))
        elif "/" in pattern:
            # simple sub-dir pattern
            parts = pattern.split("/")
            if len(parts) == 3 and parts[0] == "core" and parts[1] == "rules" and parts[2] == "templates":
                matches = (base_dir / "core" / "rules" / "templates").glob("*.md")
            elif len(parts) == 3 and parts[0] == "core" and parts[1] == "personas":
                matches = (base_dir / "core" / "personas").glob("*.json")
            elif len(parts) == 2 and parts[0] == "scripts":
                matches = (base_dir / "scripts").glob("*.py")
            else:
                matches = base_dir.glob(pattern)
        else:
            matches = base_dir.glob(pattern)
            
        for match in matches:
            if match.is_file():
                # check exclusions
                rel_path = match.relative_to(base_dir).as_posix()
                excluded = False
                for ex in exclude_dirs:
                    if rel_path.startswith(ex) or ("/" + ex + "/") in rel_path:
                        excluded = True
                        break
                if not excluded:
                    files_to_scan.add(match)
                    
    # Regexes
    tech_regex = re.compile(r"(?i)(peter_|\.peter|peter\.config|PETER_)")
    persona_regex = re.compile(r"(?i)(hỏi|ask|tell|nhờ|gọi|contact|let|Peter\s+(sẽ|đang|will|should|can|is|to)|mình là Peter|I am Peter)")
    word_peter_regex = re.compile(r"(?i)peter")

    # Storage
    results = {
        "Technical": [],
        "Persona": [],
        "Contextual": []
    }

    # ID counter
    item_id = 1

    for file_path in files_to_scan:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for line_num, line in enumerate(lines, 1):
                if word_peter_regex.search(line):
                    rel_path = file_path.relative_to(base_dir).as_posix()
                    snippet = line.strip()
                    
                    if tech_regex.search(line):
                        cat = "Technical"
                    elif persona_regex.search(line):
                        cat = "Persona"
                    else:
                        cat = "Contextual"
                        
                    results[cat].append({
                        "id": item_id,
                        "file": rel_path,
                        "line_num": line_num,
                        "snippet": snippet
                    })
                    item_id += 1
        except Exception as e:
            # Ignore binary or unreadable files
            pass

    # Generate Markdown Report
    report_path = base_dir / "rebrand_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Rebrand Scan Report\n\n")
        
        for cat in ["Persona", "Technical", "Contextual"]:
            f.write(f"## {cat}\n")
            if not results[cat]:
                f.write("*Không tìm thấy kết quả nào.*\n\n")
            else:
                f.write("| ID | File | Line | Snippet |\n")
                f.write("|---|---|---|---|\n")
                for item in results[cat]:
                    # limit snippet length for table readability
                    snip = item["snippet"][:100] + ("..." if len(item["snippet"]) > 100 else "")
                    snip = snip.replace("|", "\\|") # escape markdown tables
                    f.write(f"| {item['id']} | `{item['file']}` | {item['line_num']} | `{snip}` |\n")
            f.write("\n")
            
    print(f"✅ Đã quét xong. Báo cáo được lưu tại: {report_path.as_posix()}")

if __name__ == "__main__":
    main()
