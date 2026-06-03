import unittest
import json
import tempfile
import shutil
from pathlib import Path
import sys

# Đảm bảo root path có trong sys.path để import được core
ROOT_DIR = Path(__file__).parent.parent.resolve()
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.config_manager import load_effective_config, deep_merge

class TestConfigHierarchy(unittest.TestCase):
    def setUp(self):
        # Tạo thư mục tạm để giả lập vault root độc lập (không ảnh hưởng tới vault thật)
        self.test_dir = Path(tempfile.mkdtemp())
        self.core_dir = self.test_dir / "core"
        self.core_dir.mkdir(parents=True)
        self.plugins_dir = self.test_dir / "plugins"
        self.plugins_dir.mkdir(parents=True)
        
        # Tạo file defaults.json giả lập (Layer 1)
        self.defaults_data = {
            "schema_version": "1.0.0",
            "platform_version": "1.0.0",
            "agent_name": "Peter",
            "language": "vi",
            "persona": "developer",
            "folder_map": {
                "system": "00_System",
                "inbox": "01_Inbox",
                "work": "10_Work",
                "business": "20_Business",
                "knowledge": "30_Knowledge",
                "creative": "40_Creative"
            },
            "plugins": []
        }
        with open(self.core_dir / "defaults.json", "w", encoding="utf-8") as f:
            json.dump(self.defaults_data, f)

        # Tạo thư mục core/personas và các file persona giả lập (Layer 2)
        self.personas_dir = self.core_dir / "personas"
        self.personas_dir.mkdir(parents=True)
        
        # developer.json
        self.developer_persona = {
            "folder_map": {
                "work": "10_Projects",
                "knowledge": "30_Snippets"
            },
            "plugins": ["github-sync"]
        }
        with open(self.personas_dir / "developer.json", "w", encoding="utf-8") as f:
            json.dump(self.developer_persona, f)
            
        # writer.json
        self.writer_persona = {
            "folder_map": {
                "work": "10_Manuscripts",
                "creative": "40_Drafts"
            },
            "plugins": ["grammarly-sync"]
        }
        with open(self.personas_dir / "writer.json", "w", encoding="utf-8") as f:
            json.dump(self.writer_persona, f)

    def tearDown(self):
        # Dọn dẹp thư mục tạm sau khi chạy test xong
        shutil.rmtree(self.test_dir)

    def test_layer1_defaults(self):
        """Kiểm tra cấu hình cơ sở (Layer 1 - Defaults) khi chưa có custom config."""
        config = load_effective_config(self.test_dir)
        self.assertEqual(config["agent_name"], "Peter")
        self.assertEqual(config["persona"], "developer")
        self.assertEqual(config["folder_map"]["work"], "10_Projects")

    def test_layer2_persona(self):
        """Kiểm tra gộp Persona (Layer 2), ví dụ 'writer' cập nhật các folder tương ứng."""
        # Tạo vault.config.json giả lập chỉ định persona="writer"
        vault_config = {
            "persona": "writer"
        }
        with open(self.test_dir / "vault.config.json", "w", encoding="utf-8") as f:
            json.dump(vault_config, f)
            
        config = load_effective_config(self.test_dir)
        self.assertEqual(config["persona"], "writer")
        self.assertEqual(config["folder_map"]["work"], "10_Manuscripts")
        self.assertEqual(config["folder_map"]["creative"], "40_Drafts")
        self.assertEqual(config["folder_map"]["business"], "20_Business")
        self.assertEqual(config["folder_map"]["knowledge"], "30_Knowledge")

    def test_layer3_plugins(self):
        """Kiểm tra gộp cấu hình Plugin (Layer 3) và đặc biệt là folder_map_additions."""
        # Tạo plugin_a
        plugin_a_dir = self.plugins_dir / "plugin_a"
        plugin_a_dir.mkdir()
        plugin_a_config = {
            "name": "plugin_a",
            "hooks": {
                "folder_map_additions": {
                    "my_folder": "{{work}}/MyFolder"
                }
            },
            "custom_setting": "plugin_value"
        }
        with open(plugin_a_dir / "plugin.config.json", "w", encoding="utf-8") as f:
            json.dump(plugin_a_config, f)
            
        # Kích hoạt plugin_a trong vault.config.json
        vault_config = {
            "plugins": ["plugin_a"]
        }
        with open(self.test_dir / "vault.config.json", "w", encoding="utf-8") as f:
            json.dump(vault_config, f)
            
        config = load_effective_config(self.test_dir)
        # my_folder phải được merge vào folder_map
        self.assertIn("my_folder", config["folder_map"])
        self.assertEqual(config["folder_map"]["my_folder"], "{{work}}/MyFolder")
        self.assertEqual(config["custom_setting"], "plugin_value")
        # key folder_map_additions phải bị xóa khỏi config gốc để tránh root-level pollution
        self.assertNotIn("folder_map_additions", config)

    def test_layer3_plugin_priority(self):
        """Kiểm tra thứ tự ưu tiên của Plugins (Lọc ngược: plugin khai báo trước sẽ đè plugin sau)."""
        # Tạo plugin_a
        plugin_a_dir = self.plugins_dir / "plugin_a"
        plugin_a_dir.mkdir()
        with open(plugin_a_dir / "plugin.config.json", "w", encoding="utf-8") as f:
            json.dump({"custom_setting": "a_value"}, f)
            
        # Tạo plugin_b
        plugin_b_dir = self.plugins_dir / "plugin_b"
        plugin_b_dir.mkdir()
        with open(plugin_b_dir / "plugin.config.json", "w", encoding="utf-8") as f:
            json.dump({"custom_setting": "b_value"}, f)
            
        # Khai báo plugins: ["plugin_a", "plugin_b"] -> plugin_a thắng plugin_b
        vault_config = {
            "plugins": ["plugin_a", "plugin_b"]
        }
        with open(self.test_dir / "vault.config.json", "w", encoding="utf-8") as f:
            json.dump(vault_config, f)
            
        config = load_effective_config(self.test_dir)
        self.assertEqual(config["custom_setting"], "a_value")

    def test_layer4_vault_winner(self):
        """Kiểm tra cấu hình Vault (Layer 4) có quyền ưu tiên cao nhất, đè lên Persona và Plugins."""
        # Tạo plugin_a có custom_setting="plugin_value"
        plugin_a_dir = self.plugins_dir / "plugin_a"
        plugin_a_dir.mkdir()
        with open(plugin_a_dir / "plugin.config.json", "w", encoding="utf-8") as f:
            json.dump({"custom_setting": "plugin_value"}, f)
            
        # vault.config.json cấu hình persona="writer", kích hoạt plugin_a, ghi đè custom_setting
        vault_config = {
            "agent_name": "Jarvis",
            "persona": "writer",
            "plugins": ["plugin_a"],
            "custom_setting": "user_value",
            "folder_map": {
                "creative": "CustomCreativeFolder"
            }
        }
        with open(self.test_dir / "vault.config.json", "w", encoding="utf-8") as f:
            json.dump(vault_config, f)
            
        config = load_effective_config(self.test_dir)
        self.assertEqual(config["agent_name"], "Jarvis")
        self.assertEqual(config["custom_setting"], "user_value")
        # Ghi đè thành công folder_map của persona
        self.assertEqual(config["folder_map"]["creative"], "CustomCreativeFolder")

    def test_init_orchestrator(self):
        """Kiểm tra quy trình khởi tạo End-to-End của init.py trong thư mục tạm."""
        import subprocess
        # Sao chép các tệp tin và thư mục cốt lõi vào thư mục tạm để giả lập clone sạch
        shutil.copy(ROOT_DIR / "init.py", self.test_dir / "init.py")
        shutil.copytree(ROOT_DIR / "core", self.test_dir / "core", dirs_exist_ok=True)
        shutil.copytree(ROOT_DIR / "scripts", self.test_dir / "scripts", dirs_exist_ok=True)
        shutil.copytree(ROOT_DIR / "plugins", self.test_dir / "plugins", dirs_exist_ok=True)
        
        # Chạy init.py từ thư mục tạm
        cmd = [
            sys.executable,
            "init.py",
            "--persona", "researcher",
            "--agent-name", "Nova",
            "--lang", "vi",
            "--vault-root", ".",
            "--force"
        ]
        result = subprocess.run(cmd, cwd=self.test_dir, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, f"init.py failed with: {result.stderr}\nOutput: {result.stdout}")
        
        # 1. Kiểm tra vault.config.json được sinh ra
        vault_config_file = self.test_dir / "vault.config.json"
        self.assertTrue(vault_config_file.exists())
        with open(vault_config_file, encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual(cfg["persona"], "researcher")
        self.assertEqual(cfg["agent_name"], "Nova")
        self.assertEqual(cfg["language"], "vi")
        
        # 2. Kiểm tra các thư mục vật lý của persona researcher được tạo ra
        self.assertTrue((self.test_dir / "30_Literature").exists())
        self.assertTrue((self.test_dir / "10_Research").exists())
        self.assertTrue((self.test_dir / "00_System").exists())
        self.assertTrue((self.test_dir / "01_Inbox").exists())
        
        # 3. Kiểm tra các file template được render ra thư mục tạm
        self.assertTrue((self.test_dir / ".ai_action_rules.md").exists())
        self.assertTrue((self.test_dir / "AGENTS.md").exists())
        with open(self.test_dir / ".ai_action_rules.md", encoding="utf-8") as f:
            rules_content = f.read()
        # Đảm bảo các folder placeholder của persona researcher đã được resolve chính xác
        self.assertIn("10_Research", rules_content)
        self.assertIn("30_Literature", rules_content)
        self.assertNotIn("{creative}", rules_content)
        self.assertNotIn("{knowledge}", rules_content)

if __name__ == "__main__":
    unittest.main()
