import os
import logging
from pathlib import Path
from core.resolver import resolve_folder_map

def generate_vault_structure(config: dict, vault_root_path: Path) -> list:
    """
    Sinh ra cấu trúc thư mục vật lý dựa trên cấu hình folder_map.
    Bỏ qua việc tạo thư mục cho các đường dẫn đại diện cho file (ví dụ kết thúc bằng .md, .json).
    Tự động tạo file .gitkeep ẩn trong mỗi thư mục mới được sinh ra để Git có thể theo dõi.
    Trả về danh sách các thư mục (dưới dạng đường dẫn tương đối) đã được tạo hoặc xác nhận tồn tại.
    """
    folder_map = config.get("folder_map", {})
    if not folder_map:
        logging.error("❌ Không tìm thấy 'folder_map' trong cấu hình.")
        return []

    # 1. Giải quyết biến nội suy {{key}} trong bộ nhớ
    resolved_map = resolve_folder_map(folder_map)
    
    # 2. Xác định danh sách các thư mục cần tạo
    dirs_to_create = set()
    for key, path_val in resolved_map.items():
        if not path_val or path_val == ".":
            continue
            
        full_path = vault_root_path / path_val
        
        # Kiểm tra nếu đường dẫn kết thúc bằng phần mở rộng file
        if full_path.suffix in [".md", ".json", ".txt", ".xml", ".bak", ".tmp"]:
            # Chỉ tạo thư mục cha chứa file này
            dirs_to_create.add(full_path.parent)
        else:
            dirs_to_create.add(full_path)

    # Sắp xếp các thư mục theo thứ tự độ dài đường dẫn để tạo từ cha đến con
    sorted_dirs = sorted(list(dirs_to_create), key=lambda p: len(p.parts))
    
    created_dirs = []
    
    # 3. Tạo các thư mục vật lý và file .gitkeep
    for dir_path in sorted_dirs:
        # Chuyển đổi thành absolute path để thao tác an toàn
        abs_dir_path = dir_path.resolve()
        
        # Chỉ hiển thị log đường dẫn tương đối so với Vault Root cho sạch
        try:
            rel_path = dir_path.relative_to(vault_root_path)
            rel_path_str = str(rel_path)
        except ValueError:
            rel_path_str = str(dir_path)

        if not abs_dir_path.exists():
            try:
                abs_dir_path.mkdir(parents=True, exist_ok=True)
                logging.info(f"  📁 Đang tạo thư mục: {rel_path_str}")
            except OSError as e:
                logging.error(f"❌ Không thể tạo thư mục {rel_path_str}: {e}")
                continue
        else:
            logging.info(f"  ✓ Thư mục đã tồn tại: {rel_path_str}")

        # Tạo file .gitkeep để Git track (nếu là thư mục rỗng và chưa có file nào)
        # hoặc đơn giản là luôn tạo .gitkeep nếu chưa có
        gitkeep_file = abs_dir_path / ".gitkeep"
        if not gitkeep_file.exists():
            try:
                gitkeep_file.touch()
            except OSError as e:
                logging.warning(f"⚠️  Không thể tạo .gitkeep trong {rel_path_str}: {e}")

        created_dirs.append(rel_path_str)

    return created_dirs
