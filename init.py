import sys
import argparse
import logging
from pathlib import Path

# Cấu hình logging
logging.basicConfig(level=logging.INFO, format="%(message)s")

# Đảm bảo root path có trong sys.path để import được core
VAULT_ROOT = Path(__file__).parent.resolve()
if str(VAULT_ROOT) not in sys.path:
    sys.path.append(str(VAULT_ROOT))

try:
    from core.config_manager import load_effective_config, get_available_personas, load_json, deep_merge
    from core.init import (
        write_vault_config,
        generate_vault_structure,
        seed_file,
        install_ai_workflows,
        install_optional_tools
    )
except ImportError as e:
    logging.critical(f"❌ Lỗi nghiêm trọng: Không thể import thư viện khởi tạo: {e}")
    sys.exit(1)

def run_init(args_dict):
    vault_root_path = Path(args_dict.get("vault_root", ".")).resolve()
    config_file_path = vault_root_path / "vault.config.json"
    
    logging.info("🚀 Bắt đầu quy trình khởi tạo Second Brain Platform...")
    
    if config_file_path.exists() and not args_dict.get("force", False):
        logging.error("\n❌ CẢNH BÁO: File cấu hình 'vault.config.json' đã tồn tại!")
        logging.error("   Việc chạy lại init.py có thể ghi đè các cấu hình tùy biến của bạn.")
        logging.error("   Nếu bạn chắc chắn muốn khởi tạo lại, hãy thêm cờ '--force'.")
        logging.error("   Ví dụ: python init.py --force\n")
        sys.exit(1)
        
    # ── Step 2: Nạp và tùy biến cấu hình theo Persona ──
    persona = args_dict.get("persona", "developer")
    logging.info(f"👤 Thiết lập profile theo Persona: '{persona}'")
    try:
        config = load_effective_config(vault_root_path)
    except Exception as e:
        logging.error(f"❌ Lỗi nạp cấu hình: {e}")
        sys.exit(1)
        
    # Áp dụng tham số CLI vào cấu hình (nếu chưa có trong file hoặc bị ép `--force`)
    # Lưu ý: nếu chạy `--force`, ta sẽ ghi đè config bằng arg mới.
    if persona != config.get("persona"):
        persona_file = vault_root_path / "core" / "personas" / f"{persona}.json"
        if persona_file.exists():
            try:
                mods = load_json(persona_file)
                config = deep_merge(config, mods)
            except Exception as e:
                logging.warning(f"⚠️  Lỗi khi nạp cấu hình persona '{persona}': {e}")
        config["persona"] = persona
        
    # Áp dụng tham số CLI vào cấu hình
    config["agent_name"] = args_dict.get("agent_name", "Peter")
    config["language"] = args_dict.get("language", "vi")
    config["vault_root"] = args_dict.get("vault_root", ".")
    if "ai_adapter" in args_dict:
        config["ai_adapter"] = args_dict["ai_adapter"]
    
    # ── Step 3: Ghi file cấu hình an toàn (Write Config) ──
    if not write_vault_config(config, config_file_path):
        logging.error("❌ Quy trình khởi tạo dừng lại do ghi file cấu hình thất bại.")
        sys.exit(1)
        
    # ── Step 4: Tạo cấu trúc thư mục vật lý (Generate Structure) ──
    logging.info("\n📂 Đang tạo cấu trúc các thư mục trong Vault...")
    try:
        created_dirs = generate_vault_structure(config, vault_root_path)
        logging.info(f"✅ Đã kiểm tra/khởi tạo xong {len(created_dirs)} thư mục.")
    except Exception as e:
        logging.error(f"❌ Lỗi sinh cấu trúc thư mục: {e}")
        logging.error("⚠️  Hệ thống dừng lại giữa chừng. Anh có thể chạy lại với flag --force sau khi sửa lỗi.")
        sys.exit(1)

    # ── Step 4.5: Gieo hạt các tệp tin cấu hình và nội dung người dùng (Seed Files) ──
    logging.info("\n🌱 Đang gieo hạt các tệp tin nội dung mẫu...")
    try:
        from core.resolver import resolve_folder_map
        resolved_map = resolve_folder_map(config.get("folder_map", {}))
        dashboard_path = vault_root_path / resolved_map.get("dashboard", "00_Dashboard.md")
        if seed_file("00_Dashboard.md", dashboard_path, config.get("language", "vi"), resolved_map, vault_root_path):
            logging.info("✅ Gieo hạt tệp Dashboard thành công.")
        else:
            logging.error("❌ Gieo hạt tệp Dashboard thất bại.")

        # Seed Intent_Map.md
        meta_dir = vault_root_path / resolved_map.get("meta", "00_System/Meta")
        intent_map_path = meta_dir / "Intent_Map.md"
        if seed_file("Intent_Map.md", intent_map_path, config.get("language", "vi"), resolved_map, vault_root_path):
            logging.info("✅ Gieo hạt tệp Intent Map thành công.")
        else:
            logging.error("❌ Gieo hạt tệp Intent Map thất bại.")
    except Exception as e:
        logging.error(f"❌ Lỗi gieo hạt tệp tin mẫu: {e}")

    # ── Step 5: Đồng bộ hóa template thông qua sync_engine ──
    logging.info("\n🔄 Đang tiến hành biên dịch template bằng sync_engine...")
    try:
        # Đảm bảo thư mục scripts có trong sys.path
        scripts_dir = VAULT_ROOT / "scripts"
        if str(scripts_dir) not in sys.path:
            sys.path.append(str(scripts_dir))
            
        from scripts.sync_engine import main as run_sync
        # Gọi sync_engine mà không truyền tham số CLI của init.py
        run_sync(args_list=[])
        logging.info("✅ Biên dịch và đồng bộ hóa các tệp tin template thành công.")
    except Exception as e:
        logging.error(f"❌ Lỗi khi đồng bộ hóa templates: {e}")
        logging.error("⚠️  Hệ thống khởi tạo một phần thành công. Cấu hình và thư mục đã được tạo.")
        logging.error("   Bạn hãy khắc phục lỗi template và chạy lại: python init.py --force")
        sys.exit(1)
        
    # ── Step 6: Cài đặt AI Workflows vào hệ thống ──
    try:
        adapter_type = config.get("ai_adapter", "none")
        install_ai_workflows(adapter_type, vault_root_path)
    except Exception as e:
        logging.error(f"⚠️ Không thể cài đặt AI Workflows: {e}")
        
    # ── Step 7: Cài đặt công cụ tùy chọn (Plugins) ──
    try:
        install_optional_tools(
            vault_root_path,
            args_dict.get("setup_mcphub", False),
            args_dict.get("install_proxima", False),
            args_dict.get("install_notebooklm", False)
        )
    except Exception as e:
        logging.error(f"⚠️ Lỗi cài đặt công cụ tùy chọn: {e}")

    logging.info("\n🎉 CHÚC MỪNG! Second Brain Platform đã được khởi tạo thành công! 🎉")


def main_cli():
    parser = argparse.ArgumentParser(
        description="Second Brain Platform — Trình khởi tạo hệ thống (Setup Orchestrator)"
    )
    parser.add_argument(
        "--persona",
        choices=get_available_personas(VAULT_ROOT),
        default="developer",
        help="Lựa chọn cấu hình thư mục theo Preset/Persona (mặc định: developer)"
    )
    parser.add_argument(
        "--agent-name",
        default="Peter",
        help="Đặt tên cho trợ lý AI của bạn (mặc định: Peter)"
    )
    parser.add_argument(
        "--lang",
        choices=["vi", "en"],
        default="vi",
        help="Ngôn ngữ hiển thị chính (mặc định: vi)"
    )
    parser.add_argument(
        "--vault-root",
        default=".",
        help="Đường dẫn tương đối của Vault (mặc định: .)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Cho phép ghi đè cấu hình vault.config.json hiện tại nếu có"
    )
    parser.add_argument(
        "--setup-mcphub",
        action="store_true",
        help="Cấu hình MCP-Hub (Local Gateway)"
    )
    parser.add_argument(
        "--install-proxima",
        action="store_true",
        help="Tự động cài đặt Proxima (cần Git và Node.js)"
    )
    parser.add_argument(
        "--install-notebooklm",
        action="store_true",
        help="Cài đặt cấu hình NotebookLM MCP"
    )
    
    args = parser.parse_args()
    
    args_dict = {
        "persona": args.persona,
        "agent_name": args.agent_name,
        "language": args.lang,
        "vault_root": args.vault_root,
        "force": args.force,
        "setup_mcphub": args.setup_mcphub,
        "install_proxima": args.install_proxima,
        "install_notebooklm": args.install_notebooklm,
    }
    
    run_init(args_dict)

if __name__ == "__main__":
    main_cli()
