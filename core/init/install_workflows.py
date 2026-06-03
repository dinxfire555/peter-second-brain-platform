import os
import shutil
from pathlib import Path
import logging

def install_ai_workflows(adapter_type: str, vault_root: Path):
    """
    Install AI workflows and skills into the global AI adapter configuration directory.
    """
    if adapter_type == "none":
        logging.info("ℹ️ Bỏ qua cài đặt AI Workflows vì chế độ AI Adapter là 'none'.")
        return

    # Xác định thư mục đích dựa trên adapter
    if adapter_type == "antigravity":
        config_dir = Path.home() / ".gemini" / "config"
    elif adapter_type == "claude":
        config_dir = Path.home() / ".claude" # Placeholder logic for Claude
    else:
        logging.warning(f"⚠️ Adapter '{adapter_type}' chưa được hỗ trợ cài đặt tự động Workflow.")
        return

    global_workflows_dest = config_dir / "global_workflows"
    skills_dest = config_dir / "skills"

    ai_workflows_src = vault_root / "ai_workflows"
    workflows_src = ai_workflows_src / "workflows"
    skills_src = ai_workflows_src / "skills"

    if not ai_workflows_src.exists():
        logging.warning(f"⚠️ Không tìm thấy thư mục {ai_workflows_src}. Bỏ qua cài đặt Workflow.")
        return

    logging.info(f"\n📦 Đang cài đặt AI Workflows cho bộ {adapter_type}...")
    
    try:
        # Đảm bảo thư mục đích tồn tại
        global_workflows_dest.mkdir(parents=True, exist_ok=True)
        skills_dest.mkdir(parents=True, exist_ok=True)

        count_workflows = 0
        count_skills = 0

        # Copy workflows (ghi đè)
        if workflows_src.exists():
            for item in workflows_src.iterdir():
                if item.is_file():
                    shutil.copy2(item, global_workflows_dest / item.name)
                    count_workflows += 1

        # Copy skills (ghi đè thư mục)
        if skills_src.exists():
            for item in skills_src.iterdir():
                if item.is_dir():
                    dest_dir = skills_dest / item.name
                    if dest_dir.exists():
                        shutil.rmtree(dest_dir)
                    shutil.copytree(item, dest_dir)
                    count_skills += 1

        logging.info(f"✅ Đã cài đặt thành công {count_workflows} Workflows và {count_skills} Skills vào hệ thống AI của bạn!")
    except Exception as e:
        logging.error(f"❌ Lỗi khi sao chép AI Workflows: {e}")
