import json
import logging
from pathlib import Path
from core.utils import atomic_write

# Đường dẫn tĩnh tương đối cho schema file
SCHEMA_FILE = Path(__file__).parent.parent / "schemas" / "vault.config.schema.json"

def validate_config_data(config: dict) -> bool:
    """
    Xác thực dữ liệu config với JSON Schema.
    Hỗ trợ Graceful Degradation: Nếu thiếu thư viện 'jsonschema', bỏ qua bước validation.
    """
    if not SCHEMA_FILE.exists():
        logging.warning(f"⚠️  Không tìm thấy file schema tại: {SCHEMA_FILE} — bỏ qua validation")
        return True

    try:
        import jsonschema
    except ImportError:
        logging.warning("⚠️  Thư viện 'jsonschema' chưa được cài đặt — bỏ qua validation")
        logging.warning("   Anh có thể cài đặt bằng: pip install jsonschema")
        return True

    try:
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            schema = json.load(f)
        
        validator = jsonschema.Draft7Validator(schema)
        errors = list(validator.iter_errors(config))
        
        if errors:
            logging.error(f"❌ Cấu hình không hợp lệ theo Schema ({len(errors)} lỗi):")
            for err in errors:
                path = " → ".join(str(p) for p in err.absolute_path) or "(root)"
                logging.error(f"   [{path}] {err.message}")
            return False
        
        return True
    except Exception as e:
        logging.error(f"❌ Lỗi trong quá trình xác thực schema: {e}")
        return False

def write_vault_config(config: dict, target_path: Path) -> bool:
    """
    Xác thực cấu hình và ghi đè an toàn (atomic write) vào file vault.config.json.
    Trả về True nếu ghi thành công, False nếu thất bại.
    """
    # 1. Xác thực schema trước khi ghi
    if not validate_config_data(config):
        logging.error("❌ Huỷ quá trình ghi file: cấu hình không hợp lệ.")
        return False

    # 2. Định dạng JSON (indent=2, hỗ trợ ký tự UTF-8)
    try:
        json_content = json.dumps(config, indent=2, ensure_ascii=False)
    except Exception as e:
        logging.error(f"❌ Lỗi serialize JSON cấu hình: {e}")
        return False

    # 3. Ghi file an toàn
    logging.info(f"💾 Đang ghi cấu hình vào: {target_path}...")
    success = atomic_write(target_path, json_content)
    
    if success:
        logging.info(f"✅ Ghi cấu hình thành công vào: {target_path}")
    else:
        logging.error(f"❌ Ghi cấu hình thất bại vào: {target_path}")
        
    return success
