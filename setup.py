import sys
import os
import json
import glob
from pathlib import Path
import shutil

# Bước 2: Check phiên bản Python (Yêu cầu >= 3.8)
if sys.version_info < (3, 8):
    sys.exit("Error: [PLATFORM] requires Python 3.8 or higher.")

# Bước 3: Fix lỗi hiển thị tiếng Việt và màu sắc trên Windows
if os.name == 'nt':
    os.system('color')
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Bước 4: Định nghĩa class Colors với mã ANSI
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    CYAN = '\033[96m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

# Bước 5: Hàm print_banner() ASCII Art
def print_banner():
    banner = f"""{Colors.CYAN}{Colors.BOLD}
 ╔═════════════════════════════════════════════════════════════╗
 ║                                                             ║
 ║   P E T E R   S E C O N D   B R A I N   P L A T F O R M     ║
 ║                 Installer & Setup Wizard                    ║
 ║                                                             ║
 ╚═════════════════════════════════════════════════════════════╝{Colors.RESET}
"""
    print(banner)

# Bước 6: Hàm helper prompt_choice(question, options)
def prompt_choice(question, options):
    """
    options: dict (key -> description) hoặc list.
    """
    while True:
        print(f"{Colors.YELLOW}? {question}{Colors.RESET}")
        
        valid_choices = []
        if isinstance(options, dict):
            for key, desc in options.items():
                print(f"   {Colors.GREEN}[{key}]{Colors.RESET} {desc}")
                valid_choices.append(str(key).lower())
                valid_choices.append(str(key).upper())
        else:
            for opt in options:
                print(f"   - {Colors.GREEN}{opt}{Colors.RESET}")
                valid_choices.append(str(opt).lower())
                valid_choices.append(str(opt).upper())
                
        choice = input(f"{Colors.CYAN}> {Colors.RESET}").strip()
        
        # Check against both upper and lower valid keys
        if choice.lower() in valid_choices or choice.upper() in valid_choices:
            # return original key format matching the option if dict
            if isinstance(options, dict):
                for key in options.keys():
                    if str(key).lower() == choice.lower():
                        return key
            return choice
        else:
            print(f"{Colors.RED}❌ Lựa chọn không hợp lệ. Vui lòng nhập lại.{Colors.RESET}\n")

def prompt_text(question, default=""):
    """
    Hàm helper nhập text (cho Bước 3 của Phase 02)
    """
    default_text = f" (Mặc định: {default})" if default else ""
    print(f"{Colors.YELLOW}? {question}{default_text}{Colors.RESET}")
    choice = input(f"{Colors.CYAN}> {Colors.RESET}").strip()
    return choice if choice else default

def main():
    print_banner()
    
    # 1. Guardrail (Pre-check): Quét xem vault.config.json có tồn tại không.
    if os.path.exists("vault.config.json"):
        print(f"{Colors.YELLOW}⚠️  CẢNH BÁO: Tệp vault.config.json đã tồn tại trong thư mục này.{Colors.RESET}")
        override = prompt_choice("Bạn có muốn ghi đè cấu hình hiện tại không?", {"Y": "Ghi đè và tiếp tục", "N": "Thoát an toàn"})
        if override == "N":
            print(f"\n{Colors.GREEN}Đã thoát an toàn. Không có thay đổi nào được thực hiện.{Colors.RESET}")
            sys.exit(0)
        print() # Thêm dòng trống cho đẹp

    # 2. Bước 1 (Persona): Đọc động từ core/personas/*.json
    persona_files = glob.glob(os.path.join("core", "personas", "*.json"))
    persona_options = {}
    if persona_files:
        for file_path in persona_files:
            filename = os.path.basename(file_path)
            persona_id = filename.replace(".json", "")
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    desc = data.get("name", persona_id)
                    persona_options[persona_id] = desc
            except Exception:
                persona_options[persona_id] = persona_id
    else:
        # Edge Case: Fallback về mảng cứng
        persona_options = {"developer": "Developer (Default)"}
    
    print(f"{Colors.BOLD}--- BƯỚC 1: Chọn Persona ---{Colors.RESET}")
    selected_persona = prompt_choice("Bạn muốn sử dụng Persona nào?", persona_options)
    print()

    # 3. Bước 2 (Language): Chọn vi/en
    print(f"{Colors.BOLD}--- BƯỚC 2: Chọn Ngôn ngữ ---{Colors.RESET}")
    language_options = {
        "vi": "Tiếng Việt (Đề xuất)",
        "en": "English"
    }
    selected_language = prompt_choice("Ngôn ngữ giao tiếp của AI?", language_options)
    print()

    # 4. Bước 3 (Agent Name): Nhập text. Mặc định "Peter"
    print(f"{Colors.BOLD}--- BƯỚC 3: Tên Agent ---{Colors.RESET}")
    selected_agent_name = prompt_text("Bạn muốn gọi AI này là gì?", default="Peter")
    print()

    # 5. Bước 4 (AI Adapter): Chọn từ danh sách
    print(f"{Colors.BOLD}--- BƯỚC 4: Chọn AI Adapter ---{Colors.RESET}")
    adapter_options = {
        "antigravity": "Antigravity IDE (Gemini/Claude)",
        "claude": "Claude Code CLI",
        "none": "Không dùng Adapter (Chỉ tạo config)"
    }
    selected_adapter = prompt_choice("Bạn đang sử dụng hệ thống AI nào?", adapter_options)
    print()

    # 6. Bước 5 (Plugins): Cài đặt công cụ mở rộng
    print(f"{Colors.BOLD}--- BƯỚC 5: Công cụ mở rộng (Plugins) ---{Colors.RESET}")
    print(f"{Colors.CYAN}Hệ thống hỗ trợ cài đặt tự động một số công cụ mạnh mẽ:{Colors.RESET}")
    setup_mcphub = prompt_choice("Bạn có muốn cấu hình MCP-Hub (Local Gateway) không?", {"Y": "Có", "N": "Không"}) == "Y"
    
    install_proxima = False
    install_notebooklm = False
    
    if setup_mcphub:
        install_proxima = prompt_choice("Bạn có muốn cài đặt Proxima (Local AI Proxy kết nối GPT/Claude miễn phí) không?", {"Y": "Có", "N": "Không"}) == "Y"
        install_notebooklm = prompt_choice("Bạn có muốn cài đặt NotebookLM MCP (Kết nối Google NotebookLM qua uvx) không?", {"Y": "Có", "N": "Không"}) == "Y"
    else:
        print(f"{Colors.YELLOW}👉 Bỏ qua cài đặt Proxima và NotebookLM vì yêu cầu MCP-Hub.{Colors.RESET}")
    print()

    # 7. Bước 6 (Review & Confirm): In lại summary
    print(f"{Colors.BOLD}--- XÁC NHẬN CẤU HÌNH ---{Colors.RESET}")
    print(f" • {Colors.CYAN}Persona:{Colors.RESET} {selected_persona}")
    print(f" • {Colors.CYAN}Language:{Colors.RESET} {selected_language}")
    print(f" • {Colors.CYAN}Agent Name:{Colors.RESET} {selected_agent_name}")
    print(f" • {Colors.CYAN}AI Adapter:{Colors.RESET} {selected_adapter}")
    print(f" • {Colors.CYAN}Plugins:{Colors.RESET} MCP-Hub: {'Yes' if setup_mcphub else 'No'} | Proxima: {'Yes' if install_proxima else 'No'} | NotebookLM: {'Yes' if install_notebooklm else 'No'}")
    print()
    
    confirm = prompt_choice("Bạn có chắc chắn với cấu hình này không?", {"Y": "Tiến hành cài đặt (Proceed)", "N": "Hủy bỏ"})
    if confirm == "N":
        print(f"\n{Colors.RED}Đã hủy cài đặt.{Colors.RESET}")
        sys.exit(0)

    print(f"\n{Colors.YELLOW}Bắt đầu quá trình tích hợp cốt lõi (Core Integration)...{Colors.RESET}\n")

    args_dict = {
        "persona": selected_persona,
        "language": selected_language,
        "agent_name": selected_agent_name,
        "ai_adapter": selected_adapter,
        "setup_mcphub": setup_mcphub,
        "install_proxima": install_proxima,
        "install_notebooklm": install_notebooklm,
        "vault_root": ".",
        "force": True  # Force = True vì user đã xác nhận đè ở bước Guardrail
    }

    try:
        import init
        init.run_init(args_dict)
        print(f"\n{Colors.GREEN}{Colors.BOLD}======================================================{Colors.RESET}")
        print(f"{Colors.GREEN}{Colors.BOLD}🎉 TÍCH HỢP HOÀN TẤT!{Colors.RESET}")
        print(f"{Colors.GREEN}Hệ thống [PLATFORM] Second Brain đã được cấu hình thành công.{Colors.RESET}")
        print(f"{Colors.GREEN}👉 Vui lòng đọc file {Colors.YELLOW}AGENTS.md{Colors.GREEN} để biết các bước tiếp theo.{Colors.RESET}")
        print(f"{Colors.GREEN}{Colors.BOLD}======================================================{Colors.RESET}\n")
        
        # Cleanup Legacy (IDE-specific)
        if selected_adapter == "antigravity":
            # TODO/FIXME: Di dời logic IDE-specific này vào Adapter Layer (ví dụ: Phase N6)
            legacy_skill_path = Path.home() / ".gemini" / "config" / "skills" / "awf-onboarding"
            if legacy_skill_path.exists():
                try:
                    shutil.rmtree(legacy_skill_path)
                    print(f"{Colors.YELLOW}🧹 Đã dọn dẹp Legacy Onboarding Skill cũ tại: {legacy_skill_path}{Colors.RESET}")
                except Exception as e:
                    print(f"{Colors.YELLOW}🧹 Không thể tự động xóa Legacy Onboarding Skill.{Colors.RESET}")
                    print(f"👉 Vui lòng xóa thủ công thư mục: {legacy_skill_path}")
        
        print(f"\n{Colors.CYAN}Gợi ý: Bạn có thể chạy lệnh sau để kiểm tra chuẩn config:{Colors.RESET}")
        print(f"python scripts/validate.py --all\n")
        
    except Exception as e:
        print(f"\n{Colors.RED}❌ Lỗi nghiêm trọng trong quá trình tích hợp:{Colors.RESET} {e}")
        sys.exit(1)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.RED}Đã hủy cài đặt.{Colors.RESET}")
        sys.exit(0)
