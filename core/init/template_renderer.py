import os
import re
import logging
from pathlib import Path
from core.utils import atomic_write

def _process_template_content(content: str, folder_map: dict) -> str:
    """
    Thay thế các biến nội suy {{key}} bằng giá trị từ folder_map.
    """
    def replace_ref(match):
        ref_key = match.group(1)
        return folder_map.get(ref_key, f"{{{{{ref_key}}}}}")
        
    return re.sub(r"\{\{(\w+)\}\}", replace_ref, content)

def _get_template_path(template_name: str, language: str, vault_root: Path) -> Path:
    """
    Lấy đường dẫn template với cơ chế fallback từ language sang 'en'.
    """
    lang_path = vault_root / "core" / "templates" / language / template_name
    if lang_path.exists():
        return lang_path
        
    # Fallback to English
    if language != "en":
        fallback_path = vault_root / "core" / "templates" / "en" / template_name
        if fallback_path.exists():
            logging.warning(f"⚠️  Không tìm thấy template {template_name} cho ngôn ngữ '{language}'. Fallback về tiếng Anh ('en').")
            return fallback_path
            
    return None

def process_and_write(template_name: str, dest_path: Path, language: str, folder_map: dict, vault_root: Path, overwrite: bool) -> bool:
    if not overwrite and dest_path.exists():
        logging.info(f"  ✓ Seed bỏ qua: File đã tồn tại tại {dest_path.relative_to(vault_root)}")
        return True
        
    template_path = _get_template_path(template_name, language, vault_root)
    if not template_path:
        logging.error(f"❌ Không tìm thấy template {template_name} ở cả ngôn ngữ '{language}' và fallback 'en'.")
        return False
        
    try:
        content = template_path.read_text(encoding="utf-8")
        processed_content = _process_template_content(content, folder_map)
        
        logging.info(f"  📝 Đang {'Render' if overwrite else 'Seed'} file {dest_path.relative_to(vault_root)}...")
        return atomic_write(dest_path, processed_content)
    except Exception as e:
        logging.error(f"❌ Lỗi xử lý template {template_name}: {e}")
        return False

def render_file(template_name: str, dest_path: Path, language: str, folder_map: dict, vault_root: Path) -> bool:
    """
    Render mode: Luôn luôn ghi đè file đích (dành cho engine files, rule files).
    """
    return process_and_write(template_name, dest_path, language, folder_map, vault_root, overwrite=True)

def seed_file(template_name: str, dest_path: Path, language: str, folder_map: dict, vault_root: Path) -> bool:
    """
    Seed mode: Chỉ tạo mới nếu file đích chưa tồn tại, KHÔNG ghi đè (dành cho user content).
    """
    return process_and_write(template_name, dest_path, language, folder_map, vault_root, overwrite=False)
