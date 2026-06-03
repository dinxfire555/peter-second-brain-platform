---
tags: [system, mcp-hub, guide, documentation]
type: guide
date: 2026-06-03
source: MCP-Hub Gateway v2
---

# 📖 Hướng Dẫn Sử Dụng: MCP-Hub Gateway

> **Phiên bản:** v2.0 — Auto-Cache & Sync Architecture
> **Vị trí code:** `tools/mcp-hub/`  
> **Phạm vi:** Toàn bộ Vault

---

## 🏛️ Kiến Trúc Tổng Quan

MCP-Hub Gateway là một **"Dumb Proxy"** — một cầu nối trung gian duy nhất giữa Antigravity/Claude (AI) và tất cả các dịch vụ bên ngoài (Jira, GitHub...).

```
AI Agent ──→ MCP-Hub Gateway ──→ Jira MCP
                             ──→ GitHub MCP
                             ──→ [Sub-MCP khác...]
```

**Tại sao cần Hub?** AI Agent có giới hạn số lượng tools kết nối trực tiếp. Hub cho phép kết nối hàng trăm tools thông qua chỉ 2 công cụ duy nhất: `hub_list_servers`/`hub_list_tools` và `hub_execute`.

---

## 🚀 Phần 1: Cài Đặt Lần Đầu (One-Time Setup)

### Bước 1: Thiết lập Biến Môi Trường (Bảo mật Token)

Mở **PowerShell** và chạy các lệnh sau (thay thế bằng giá trị thực tế của bạn):

```powershell
# Thiết lập cho tài khoản hiện tại (User-level)
[System.Environment]::SetEnvironmentVariable("JIRA_BASE_URL", "https://your-domain.atlassian.net", "User")
[System.Environment]::SetEnvironmentVariable("JIRA_EMAIL", "your-email@example.com", "User")
[System.Environment]::SetEnvironmentVariable("JIRA_API_TOKEN", "your-api-token", "User")
```

> [!IMPORTANT]
> Sau khi chạy lệnh này, **PHẢI khởi động lại công cụ AI** (hoặc Terminal đang dùng) để nhận biến mới.

### Bước 2: Đăng Ký Task Scheduler (Chạy Ngầm Cùng Windows)

Mở **PowerShell với quyền Administrator** và chạy:

```powershell
# Đăng ký task khởi động Hub cùng Windows (Thay đường dẫn C:\Path\To\Your\Vault bằng đường dẫn thật của bạn)
schtasks /create /sc ONLOGON /tn "Platform-MCP-Hub-Start" /tr "wscript.exe C:\Path\To\Your\Vault\tools\mcp-hub\start_hub_hidden.vbs" /rl HIGHEST /f
```

### Bước 3: Kết Nối Với AI Agent

Thêm cấu hình sau vào cấu hình MCP của AI Agent:

```json
{
  "mcpServers": {
    "mcp-hub": {
      "command": "C:/Path/To/Your/Vault/tools/mcp-hub/run_hub.bat"
    }
  }
}
```

---

## 🔌 Phần 2: Vận Hành Hàng Ngày

### Khởi Động Hub Thủ Công

Nếu Hub chưa tự chạy hoặc bạn cần khởi động lại:

```powershell
# Option 1: Chạy qua Wrapper (Khuyên dùng - Đảm bảo đúng đường dẫn)
C:\Path\To\Your\Vault\tools\mcp-hub\run_hub.bat

# Option 2: Chạy ngầm (không có cửa sổ)
wscript.exe "C:\Path\To\Your\Vault\tools\mcp-hub\start_hub_hidden.vbs"
```

### Dừng Hub

```powershell
# Dừng Hub an toàn (dùng Double Validation, không kill nhầm process)
cd "C:\Path\To\Your\Vault\tools\mcp-hub"
powershell -ExecutionPolicy Bypass -File stop_hub.ps1
```

### Kiểm Tra Hub Có Đang Chạy Không

```powershell
# Kiểm tra file cache để lấy PID và xem danh sách tool đã kết nối
Get-Content "C:\Path\To\Your\Vault\tools\mcp-hub\hub_tools_cache.json" | ConvertFrom-Json

# Kiểm tra xem tiến trình Node (PID đó) còn sống không
Get-Process node -ErrorAction SilentlyContinue
```

---

## 🛠️ Phần 3: Sử Dụng Với AI Agent

Khi Hub đang chạy và đã kết nối với AI Agent, hệ thống sẽ tự động định tuyến các công cụ từ Hub.

### Các Trigger gợi ý để gọi Hub

| Hành động | Ví dụ yêu cầu |
| :--- | :--- |
| `tạo task`, `tạo issue` | "Tạo task mới trên Jira..." |
| `sync jira`, `lấy data jira` | "Lấy thông tin task OMNI-42 cho tôi" |
| `update ticket`, `đổi trạng thái` | "Đổi trạng thái OMNI-42 sang Done" |
| `push lên github` | "Tạo issue trên GitHub repo..." |

---

## ➕ Phần 4: Thêm Sub-MCP Mới

Để tích hợp thêm một dịch vụ mới (ví dụ: GitHub), chỉ cần làm các bước sau:

### Bước 1: Thêm config vào `hub_config.json`

```json
{
  "servers": {
    "obsidian": { ... },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  }
}
```

### Bước 2: Thiết lập biến môi trường mới (nếu cần)

```powershell
[System.Environment]::SetEnvironmentVariable("GITHUB_TOKEN", "your-token-here", "User")
```

### Bước 3: Đồng bộ danh sách Tools

Sau khi sửa file config và khởi động lại Hub, chạy lệnh `/save_brain` hoặc script đồng bộ để nạp các tools mới vào file `Active_MCP_Tools.md` của Vault.

---

## 🚨 Phần 5: Xử Lý Sự Cố (Troubleshooting)

### Hub không khởi động

```powershell
# Chạy trực tiếp để xem log lỗi
cd "C:\Path\To\Your\Vault\tools\mcp-hub"
node dist/index.js
```
- **Lỗi `Missing hub_config.json`:** File config bị thiếu, kiểm tra thư mục `tools/mcp-hub/`.
- **Lỗi `Missing command`:** Kiểm tra cú pháp trong `hub_config.json`.

### Tìm Thấy Tiến Trình Zombie (Node Process dư thừa)

```powershell
# Xem tất cả process node đang chạy
Get-Process node | Select-Object Id, StartTime, CPU

# Kiểm tra cache file xem PID nào thực sự được Hub đăng ký
Get-Content "C:\Path\To\Your\Vault\tools\mcp-hub\hub_tools_cache.json"

# Dừng an toàn qua script
powershell -File "C:\Path\To\Your\Vault\tools\mcp-hub\stop_hub.ps1"
```

---

## 📂 Phần 6: Cấu Trúc File Tham Khảo

```
<vault_root>/
├── tools/
│   ├── mcp-hub/
│   │   ├── src/
│   │   │   ├── index.ts          # Entry point, quản lý lifecycle
│   │   │   ├── hub_manager.ts    # Kết nối Sub-MCP (Client role)
│   │   │   ├── tools.ts          # Meta-tools: list & execute
│   │   │   ├── config_validator.ts  # Kiểm tra config khi startup
│   │   │   └── error_handler.ts  # Định dạng lỗi chuẩn
│   │   ├── hub_config.json       # 🔧 Cấu hình Sub-MCP (CHỈNH SỬA ĐỂ THÊM SERVER)
│   │   ├── hub_tools_cache.json  # ⚡ Cache tự động sinh (Chứa PID & tools)
│   │   ├── run_hub.bat           # 🚀 Wrapper script để chạy Hub chuẩn xác trên Windows
│   │   ├── stop_hub.ps1          # ⏹️ Script dừng Hub an toàn
│   │   └── start_hub_hidden.vbs  # ▶️ Script khởi động ngầm
```
