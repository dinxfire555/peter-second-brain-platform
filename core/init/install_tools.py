import os
import subprocess
import json
import logging
from pathlib import Path

def install_optional_tools(vault_root_path, setup_mcphub, install_proxima, install_notebooklm):
    """
    Cài đặt và cấu hình các plugins tùy chọn.
    """
    tools_dir = vault_root_path / "tools"
    mcp_hub_dir = tools_dir / "mcp-hub"
    proxima_dir = tools_dir / "Proxima"
    
    if not setup_mcphub and not install_proxima and not install_notebooklm:
        return

    # 1. MCP-Hub
    if setup_mcphub or install_proxima or install_notebooklm:
        if mcp_hub_dir.exists():
            logging.info("\n🔌 Đang cài đặt MCP-Hub (Gateway)...")
            try:
                subprocess.run(["npm", "install"], cwd=str(mcp_hub_dir), check=True, shell=True)
                subprocess.run(["npm", "run", "build"], cwd=str(mcp_hub_dir), check=True, shell=True)
                logging.info("✅ Cài đặt MCP-Hub thành công.")
            except Exception as e:
                logging.error(f"❌ Lỗi cài đặt MCP-Hub: {e}")
        else:
            logging.warning("⚠️ Thư mục mcp-hub không tồn tại. Bỏ qua cài đặt MCP-Hub.")

    # 2. Proxima
    if install_proxima:
        logging.info("\n🤖 Đang tải và cài đặt Proxima (Local AI Gateway)...")
        try:
            if not proxima_dir.exists():
                subprocess.run(["git", "clone", "https://github.com/Zen4-bit/Proxima.git", str(proxima_dir)], check=True)
            subprocess.run(["npm", "install"], cwd=str(proxima_dir), check=True, shell=True)
            logging.info("✅ Cài đặt Proxima thành công.")
        except Exception as e:
            logging.error(f"❌ Lỗi cài đặt Proxima: {e}")

    # 3. Sinh hub_config.json
    if mcp_hub_dir.exists():
        template_path = mcp_hub_dir / "hub_config.template.json"
        config_path = mcp_hub_dir / "hub_config.json"
        
        hub_config = {}
        if template_path.exists():
            try:
                with open(template_path, 'r', encoding='utf-8') as f:
                    hub_config = json.load(f)
            except Exception as e:
                logging.error(f"❌ Lỗi đọc hub_config.template.json: {e}")
                hub_config = {"servers": {}}
        else:
            hub_config = {"servers": {}}
            
        if "servers" not in hub_config:
            hub_config["servers"] = {}
            
        # Thêm cấu hình Proxima
        if install_proxima:
            hub_config["servers"]["proxima"] = {
                "command": "node",
                "args": [str(proxima_dir / "src" / "mcp-server-v3.js").replace('\\', '/')]
            }
            
        # Thêm cấu hình NotebookLM
        if install_notebooklm:
            hub_config["servers"]["notebooklm"] = {
                "command": "uvx",
                "args": [
                    "--from",
                    "notebooklm-mcp-cli",
                    "notebooklm-mcp"
                ]
            }
            
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(hub_config, f, indent=2, ensure_ascii=False)
            logging.info("✅ Đã sinh file hub_config.json thành công.")
            if install_notebooklm:
                logging.info(f"👉 NotebookLM MCP đã được cấu hình qua uvx. Hãy đảm bảo bạn đã cài uv (pip install uv).")
        except Exception as e:
            logging.error(f"❌ Lỗi ghi file hub_config.json: {e}")
