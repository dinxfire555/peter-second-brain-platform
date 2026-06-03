import json
import copy
import logging
from pathlib import Path

def strip_comments(obj):
    """
    Đệ quy loại bỏ tất cả các key bắt đầu bằng '_comment' khỏi dicts và lists.
    """
    if isinstance(obj, dict):
        return {k: strip_comments(v) for k, v in obj.items() if not k.startswith("_comment")}
    elif isinstance(obj, list):
        return [strip_comments(item) for item in obj]
    return obj

def load_json(path: Path) -> dict:
    """Nạp file JSON và loại bỏ tất cả comment keys."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return strip_comments(data)

def get_available_personas(vault_root: Path) -> list:
    """Trả về danh sách các personas được hỗ trợ."""
    persona_dir = vault_root / "core" / "personas"
    if persona_dir.exists():
        return [f.stem for f in persona_dir.glob("*.json")]
    return ["developer"]

def deep_merge(base: dict, override: dict) -> dict:
    """
    Hợp nhất đệ quy override vào base.
    Các giá trị dict sẽ được hợp nhất đệ quy (Partial Override).
    Các giá trị list, set, và kiểu nguyên thủy trong override sẽ ghi đè hoàn toàn giá trị tương ứng trong base (Full Override).
    """
    if not isinstance(base, dict) or not isinstance(override, dict):
        return copy.deepcopy(override)
        
    result = copy.deepcopy(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = deep_merge(result[k], v)
        else:
            result[k] = copy.deepcopy(v)
    return result

def load_effective_config(vault_root: Path) -> dict:
    """
    Nạp cấu hình hợp nhất (effective config) theo phân cấp ưu tiên:
    Manifest -> Defaults -> Persona (Macro Defaults) -> Plugins (Reversed) -> Vault Config.
    Đầu ra trả về là dạng pre-resolution (chưa giải quyết {{key}} placeholder).
    """
    # 1. Lớp 1 (Base): Load defaults.json
    defaults_file = vault_root / "core" / "defaults.json"
    if not defaults_file.exists():
        raise FileNotFoundError(f"Không tìm thấy file baseline cấu hình tại: {defaults_file}")
    
    config = load_json(defaults_file)
    
    # Load manifest as Ground Truth cho folder_map
    manifest_file = vault_root / "core" / "structure_manifest.json"
    if manifest_file.exists():
        manifest = load_json(manifest_file)
        config["folder_map"] = manifest
    else:
        config.setdefault("folder_map", {})
    
    # Đọc vault.config.json để lấy thông tin ban đầu (nếu tồn tại)
    vault_config_file = vault_root / "vault.config.json"
    vault_cfg = {}
    if vault_config_file.exists():
        try:
            vault_cfg = load_json(vault_config_file)
        except Exception as e:
            logging.warning(f"⚠️  Không thể đọc vault.config.json: {e}. Sử dụng cấu hình mặc định.")
            
    # 2. Lớp 2 (Persona - Macro Default)
    persona = vault_cfg.get("persona", config.get("persona", "developer"))
    persona_file = vault_root / "core" / "personas" / f"{persona}.json"
    if not persona_file.exists():
        logging.warning(f"⚠️  Persona '{persona}' không hợp lệ. Sử dụng 'developer'.")
        persona = "developer"
        persona_file = vault_root / "core" / "personas" / f"{persona}.json"
        
    if persona_file.exists():
        try:
            mods = load_json(persona_file)
            config = deep_merge(config, mods)
        except Exception as e:
            logging.warning(f"⚠️  Lỗi khi load persona '{persona}': {e}")
            
    config["persona"] = persona

    # 3. Lớp 3 (Plugins)
    plugins = vault_cfg.get("plugins", [])
    if isinstance(plugins, list):
        # Lặp ngược danh sách plugin để plugin đứng đầu ghi đè plugin đứng sau
        for plugin_name in reversed(plugins):
            plugin_cfg_file = vault_root / "plugins" / plugin_name / "plugin.config.json"
            if plugin_cfg_file.exists():
                try:
                    plugin_cfg = load_json(plugin_cfg_file)
                    
                    # Xử lý edge case folder_map_additions (hỗ trợ cả ở root và trong hooks)
                    additions = None
                    if "folder_map_additions" in plugin_cfg:
                        additions = plugin_cfg.pop("folder_map_additions")
                    elif "hooks" in plugin_cfg and isinstance(plugin_cfg["hooks"], dict) and "folder_map_additions" in plugin_cfg["hooks"]:
                        additions = plugin_cfg["hooks"].pop("folder_map_additions")
                        
                    if additions and isinstance(additions, dict):
                        config["folder_map"] = deep_merge(config.get("folder_map", {}), additions)
                            
                    # Deep merge phần cấu hình còn lại của plugin
                    config = deep_merge(config, plugin_cfg)
                except Exception as e:
                    logging.warning(f"⚠️  Lỗi khi load cấu hình cho plugin '{plugin_name}': {e}")
            else:
                logging.info(f"ℹ️  Plugin '{plugin_name}' không có file plugin.config.json.")

    # 4. Lớp 4 (Vault - Winner)
    if vault_cfg:
        config = deep_merge(config, vault_cfg)
        
    return config
