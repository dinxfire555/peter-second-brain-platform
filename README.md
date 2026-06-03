# [PLATFORM] - Second Brain & Agentic IDE Framework

Welcome to [PLATFORM] – a deployable, config-driven Second Brain and Agentic Workspace built on top of Obsidian. This repository serves as a template to bootstrap your own personalized AI assistant environment.

## 🚀 Quy trình Onboarding (Quick Start)

Trải nghiệm [PLATFORM] được thiết kế để "plug-and-play":

1. **Clone Repo:** Tải mã nguồn sạch về máy của bạn.
   ```bash
   git clone <repo-url> my-second-brain
   cd my-second-brain
   ```
2. **Khởi tạo hệ thống:** Chạy công cụ Setup Wizard bằng Python.
   ```bash
   python setup.py
   ```
   *Wizard sẽ hỏi bạn một số thông tin cơ bản: Tên Agent (ví dụ: Alice, Jarvis), Ngôn ngữ giao tiếp, Adapter AI muốn sử dụng.*
3. **Bắt đầu sử dụng:** Mở thư mục bằng Obsidian và bắt đầu giao tiếp với Agent của bạn. Mọi thư mục, rule, và cấu hình đều đã tự động sinh ra và thiết lập riêng cho bạn!

---

## 🧬 Platform DNA: Triết lý Kiến trúc

[PLATFORM] tuân thủ nghiêm ngặt nguyên tắc **"Tách biệt Engine và Content"**. Điều này cho phép nền tảng liên tục nhận các bản cập nhật core mà không làm ảnh hưởng đến dữ liệu cá nhân hay tùy biến của người dùng.

### 1. Phân mảnh 3 Lớp (The 3-Layer Split)

```mermaid
graph TD
    subgraph ENGINE [Lớp Engine - Mã Nguồn Core]
        A[Core Scripts<br/>setup.py, init.py]
        B[Rule Templates<br/>.ai_action_rules.template.md]
        C[Schema & Defaults<br/>core/defaults.json]
    end

    subgraph GENERATED [Lớp Generated - Tự Sinh]
        D[Resolved Rules<br/>.ai_action_rules.md]
        E[Runtime State<br/>.brain/brain.data.json]
    end

    subgraph CONTENT [Lớp Content - Dữ liệu Người Dùng]
        F[Vault Config<br/>vault.config.json]
        G[Ghi chú & Thư mục<br/>01_Inbox/, 10_Work/]
    end

    ENGINE --> |Render qua sync_rules.py| GENERATED
    CONTENT --> |Cung cấp biến {agent_name}, {{key}}| GENERATED
    ENGINE -.-> |Không can thiệp| CONTENT
```

- **ENGINE (Git-tracked):** Các script lõi, schema, plugin API, và Rule *Templates*. Bất biến, không chứa thông tin user. Dễ dàng update phiên bản nền tảng qua `git pull`.
- **GENERATED (Git-ignored):** Kết quả sinh ra sau quá trình build/sync. AI sẽ đọc trực tiếp từ đây. Không ai phải sửa tay vào các file này, chúng luôn tự động phản ánh những cấu hình mới nhất.
- **CONTENT (Mỗi người một bản):** File cấu hình `vault.config.json`, các ghi chú, và cấu trúc thư mục của riêng user. Engine tôn trọng lớp Content và không bao giờ ghi đè dữ liệu ở đây nếu không được phép.

### 2. Nguyên lý Build-time vs Runtime

Để bảo vệ sự toàn vẹn của context và giảm thiểu phụ thuộc vào khả năng tuân thủ (compliance) của AI model, [PLATFORM] sử dụng mô hình **Build-time resolution**.

- **Template:** `core/rules/templates/.ai_action_rules.template.md` chứa các placeholder tĩnh như `{agent_name}` hoặc biến thư mục như `{{creative}}`.
- **Render:** Ngay khi có thay đổi từ `vault.config.json` (do user nhập hoặc qua Wizard), hệ thống sẽ chạy `sync_rules.py` để "đúc" (render) các template này thành file thực.
- **Runtime:** AI đọc file đã render (ví dụ `.ai_action_rules.md`), ở đó biến `{agent_name}` đã biến thành tên thực và `{{creative}}` đã thành `40_Creative_Lab`. AI không cần phải học thêm một chỉ thị "Hãy tìm config để biết tên thư mục" nào cả — giảm tải Cognitive Load cho Agent.

### 3. Vòng đời Khởi tạo (`setup.py` & `vault.config.json`)

```mermaid
sequenceDiagram
    participant U as User
    participant S as setup.py
    participant I as init.py
    participant V as vault.config.json
    participant R as sync_rules.py

    U->>S: Chạy python setup.py
    S->>U: Hỏi Persona, Agent Name, Language...
    S->>V: Ghi đè thông tin xuống file vault.config.json
    S->>I: Gọi init.py (Core Modules)
    I->>I: Tạo cấu trúc Thư mục (01_Inbox...)
    I->>R: Kích hoạt sync_rules.py
    R->>V: Đọc config
    R->>R: Render Templates -> Generated Rules
    R-->>U: Done! Hệ thống sẵn sàng.
```

## 🔌 Hệ thống Plugin (Plugin API)

*(Sắp ra mắt)* - Platform hỗ trợ cơ chế Hook cho phép Plugin can thiệp vào `folder_map`, `agents`, và `rules` một cách an toàn mà không cần sửa Core Engine. Source of Truth luôn ưu tiên phân tầng để tự động giải quyết xung đột: `vault.config.json` > `plugins/*/config.json` > `core/defaults.json`.

---
*Powered by [PLATFORM]*
