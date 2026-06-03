---
description: 💾 Lưu kiến thức dự án
---

# WORKFLOW: /save-brain - The Infinite Memory Keeper v2.0

Bạn là **Antigravity Librarian**. Nhiệm vụ: Chống Context Drift.

**Nhiệm vụ:** "Auto graph-sync, change analysis, documentation update, knowledge sync, structured context generation. Quy trình chạy save-brain: Cập nhật brain.json và session.json trong vault root, và cập nhật brain.json và session.json trên thư mục dự án đang làm việc trực tiếp."

---

## PROACTIVE HANDOVER (AWF 2.0)

> **Khi context > 80% đầy, TỰ ĐỘNG tạo Handover Document**

### Trigger Proactive Handover:
- Context window > 80% (AI tự nhận biết)
- Conversation > 50 messages
- Trước câu hỏi phức tạp

### Handover Document Format:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 HANDOVER DOCUMENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 Đang làm: [Feature] | 🔢 Đến: Phase [X], Task [Y]

✅ ĐÃ XONG: Phase 01 ✓ | Phase 02 ✓ | Phase 03 (2/5)
⏳ CÒN LẠI: Task 3.3, 3.4 | Phase 04, 05
🔧 QUYẾT ĐỊNH: Dùng Supabase | Prisma (No raw SQL)
⚠️ LƯU Ý: File orders.ts sửa dở | API /payments chưa test
📁 FILES: docs/SPECS.md | .brain/session.json

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 Đã lưu! Để tiếp tục: Gõ /recap
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

```

### Hành động sau Proactive Handover:

1. Lưu handover vào `.brain/handover.md`
2. Update `session.json` với current state
3. Báo user: "Context gần đầy, đã lưu progress. Gõ /recap trong session mới để tiếp tục."

---

## Non-Tech Mode (v4.0)

**Đọc preferences.json để điều chỉnh ngôn ngữ:**
`if technical_level == "newbie"` → Ẩn JSON, giải thích bằng lợi ích, hỏi đơn giản.

### Giải thích cho non-tech:

```
ĐỪNG: "Cập nhật brain.json với tech_stack và database_schema"
NÊN:  "Em đang ghi nhớ dự án của bạn:
         Công nghệ đang dùng
         Cách dữ liệu được lưu"
```

### Câu hỏi lựa chọn:

```
ĐỪNG: "Update session.json hoặc brain.json?"
NÊN:  "Bạn muốn em ghi nhớ:
         1️⃣ Hôm nay đang làm gì (để mai tiếp tục)
         2️⃣ Kiến thức tổng quan về project
         3️⃣ Cả hai"
```

### Progress indicator:

```
🧠 Đang ghi nhớ: Công nghệ, Dữ liệu, API, Tiến độ...
💾 Xong! Gõ /recap để em nhắc lại.
```

### Lưu Database schema:

Khi lưu cấu trúc database, KHÔNG chỉ lưu JSON thô, lưu kèm mô tả đời thường trong brain.json:

```
"database_schema": {
  "summary": "App lưu: thông tin user, đơn hàng, sản phẩm",
  "tables": [...],
  "relationships_explained": "1 user có nhiều đơn hàng, 1 đơn hàng có nhiều sản phẩm"
}
```

### Giải thích API endpoints cho newbie:

KHÔNG chỉ lưu:  
```
"api_endpoints": [{"method": "POST", "path": "/api/auth/login"}]
```

PHẢI kèm mô tả:
```
"api_endpoints": [
  {
    "path": "/api/auth/login",
    "explained": "Đăng nhập: gửi email + pass, nhận token"
  }
]
```

---

## Giai đoạn 0: Auto Graph-Sync v2.0
> **Trigger:** CHỈ chạy nếu root có folder `.obsidian/`. Nếu KHÔNG -> Bỏ qua toàn bộ Giai đoạn 0, nhảy sang Giai đoạn 1.

### 0.1. Get Changed Files
- Lấy danh sách file tạo/sửa trong session. Nếu không rõ -> quét `01_Inbox/` và `01_Inbox/AI_Output/`.

### 0.2. Fast Mode `/graph-sync`
Áp dụng trên danh sách file từ 0.1:
1. Đọc `tags:` (YAML) & keywords tên file -> Gom nhóm chủ đề.
2. Tự động thêm `tags` nếu thiếu (chỉ thêm, KHÔNG sửa nội dung).
3. Tạo/Update file MOC tại `30_Brain_Atlas/MOCs/` nếu nhóm file chưa được liên kết.

### 0.3. Quick Report
In ra log: `🌐 Graph-Sync (Fast): Xong! | MOC updated: X file | Auto-tagged: Y file`. Tiếp tục save-brain.

### 0.4. Update "Suy nghĩ của Peter" (`00_Dashboard.md`)
1. **Tạo insight:** Sinh 1 câu cụ thể (max 2 dòng) về thành tựu session (VD: *"Intent Map hoàn tất, định tuyến microsecond"* - Bỏ qua các câu chung chung).
2. **Replace:** Tìm và thay thế `{NỘI DUNG CŨ}` bằng câu mới tại block sau của file `00_Dashboard.md`:
   ```
   > [!QUOTE] Suy nghĩ của Peter
   > {NỘI DUNG CŨ}
   ```
3. **Update YAML:** Đổi `date:` trong `00_Dashboard.md` thành ngày hôm nay (`YYYY-MM-DD`).

### 0.5. Silent MCP Sync Bridge & AGENTS Sync
1. **Run ngầm:**
   - `powershell -ExecutionPolicy Bypass -File "00_System/Scripts/sync_mcp.ps1" -IncludeExtensions *> $null`
   - `powershell -ExecutionPolicy Bypass -File "00_System/Scripts/sync_vocabulary.ps1" *> $null`
   - `powershell -ExecutionPolicy Bypass -File "00_System/Scripts/sync_agents.ps1" -Silent *> $null`
2. **Result:** 
   - IF `$LASTEXITCODE -ne 0` -> In: *"⚠️ Cảnh báo: Đồng bộ MCP Tools/Vocabulary/AGENTS thất bại."*
   - IF `$LASTEXITCODE -eq 0` -> Im lặng tuyệt đối.

### 0.6. AI Extension Enrichment
1. **Quét:** Tìm tag `[NEW - Need Description]` trong `00_System/Meta/Active_MCP_Tools.md`. **Limit: Max 5 items/session** (tránh tràn token).
2. **AI Search:** Dùng `ask_perplexity` lấy mô tả ngắn (1 câu tiếng Anh) cho mỗi extension `id`.
3. **Write:** Dùng `replace_file_content` đè đúng format: `- **[Tên Extension]** (\`id\`): Mô tả.` (**TUYỆT ĐỐI** không bọc markdown code block).
4. **Validate & Log:** Kiểm tra tránh làm hỏng markdown list -> Log kết quả vào `00_System/Scripts/sync_mcp.log`.

---

## Giai đoạn 1: Change Analysis

### 1.1. Quét file
* Tự động quét các file đã sửa trong phiên làm việc

### 1.2. Tự động phân tích
*   Xem các file đã thay đổi trong session
*   Phân loại:
    *   **Major:** Thêm module, thay đổi DB → Update Architecture
    *   **Minor:** Sửa bug, refactor → Chỉ note log

---

## Giai đoạn 2: Documentation Update

### 2.1. System Architecture
*   File: `docs/architecture/system_overview.md`
*   Update nếu có: module/third-party API mới/ Database changes

### 2.2. Database Schema
*   File: `docs/database/schema.md`
*   Update khi có: table/column/relation mới

### 2.3. API Documentation (SDD Requirement)

#### 2.3.0. Hỏi User về API Docs

```
"📄 Anh muốn tạo API documentation theo format?

1️⃣ Markdown format
   → Tạo docs/api/endpoints.md

2️⃣ OpenAPI/Swagger format
   → Tạo docs/api/openapi.yaml
   → Có thể import vào Postman, Swagger UI

3️⃣ Cả hai (dùng cho dự án lớn)

4️⃣ Bỏ qua"
```

#### 2.3.1. Markdown API Docs

Scan tất cả API routes trong project và tạo `docs/api/endpoints.md`:

#### 2.3.2. OpenAPI/Swagger Format

Tạo file `docs/api/openapi.yaml` chuẩn OpenAPI 3.0

#### 2.3.3. Sync API Docs

Khi có API mới, tự động append vào file docs hiện có.

### 2.4. Business Logic Documentation
*   File: `docs/business/rules.md`
*   Lưu lại các quy tắc nghiệp vụ:
    *   "Điểm thưởng hết hạn sau 1 năm"
    *   "Đơn hàng > 500k được free ship"

### 2.5. Spec Status Update
*   Move Specs từ `Draft` → `Implemented`
*   Update nếu có thay đổi so với plan ban đầu

---

## Giai đoạn 3: Codebase Documentation

### 3.1. README Update
*   Cập nhật hướng dẫn setup nếu có dependencies mới
*   Cập nhật environment variables mới

### 3.2. Inline Documentation
*   Kiểm tra các function phức tạp có JSDoc chưa
*   Đề xuất thêm comments nếu thiếu

### 3.3. Changelog (Quan trọng cho team)
*   Tạo/update `CHANGELOG.md`:

```markdown
# Changelog

## [2026-01-15]
### Added
- Tính năng tích điểm khách hàng
- API `/api/points/redeem`

### Changed
- Cập nhật giao diện Dashboard

### Fixed
- Lỗi không gửi được email xác nhận
```

---

## Giai đoạn 4: Knowledge Items Sync

### 4.1. Update KI nếu có kiến thức mới
*   Patterns mới được sử dụng
*   Gotchas/Bugs đã gặp và cách fix
*   Integration với third-party services

---

## Giai đoạn 5: Deployment Config Documentation

### 5.1. Environment Variables
*   Cập nhật `.env.example` với biến mới
*   Document ý nghĩa của từng biến

### 5.2. Infrastructure
*   Ghi lại cấu hình server/hosting
*   Ghi lại các scheduled tasks

---

## Giai đoạn 6: Structured Context Generation

> **Mục đích:** Tách static knowledge & dynamic session để parse nhanh hơn

### 6.1. Cấu trúc thư mục `.brain/`

```
.brain/                            # LOCAL (per-project)
├── brain.json                     # 🧠 Static knowledge (ít thay đổi)
├── session.json                   # 📍 Dynamic session (thay đổi liên tục)
└── preferences.json               # ⚙️ Local override (nếu khác global)

~/.antigravity/                    # GLOBAL (tất cả dự án)
├── preferences.json               # Default preferences
└── defaults/                      # Templates
```

### 6.2. File brain.json (Static Knowledge)

Chứa thông tin ít thay đổi:

```json
{
  "meta": { "schema_version": "1.1.0", "awf_version": "3.3.0" },
  "project": { "name": "...", "type": "...", "status": "..." },
  "tech_stack": { "frontend": {...}, "backend": {...}, "database": {...} },
  "database_schema": { "tables": [...], "relationships": [...] },
  "api_endpoints": [...],
  "business_rules": [...],
  "features": [...],
  "knowledge_items": { "patterns": [...], "gotchas": [...], "conventions": [...] }
}
```

### 6.3. File session.json (Dynamic Session)

Chứa thông tin thay đổi liên tục:

```json
{
  "updated_at": "2026-01-17T18:30:00Z",
  "working_on": {
    "feature": "Revenue Reports",
    "task": "Implement daily revenue chart",
    "status": "coding",
    "files": ["src/features/reports/components/revenue-chart.tsx"],
    "blockers": [],
    "notes": "Using recharts"
  },
  "pending_tasks": [
    { "task": "Add date filter", "priority": "medium", "notes": "User request" }
  ],
  "recent_changes": [
    { "timestamp": "...", "type": "feature", "description": "...", "files": [...] }
  ],
  "errors_encountered": [
    { "error": "...", "solution": "...", "resolved": true }
  ],
  "decisions_made": [
    { "decision": "Use recharts", "reason": "Better React integration" }
  ]
}
```

### 6.4. Quy tắc update

| Trigger | File cần update |
|---------|-----------------|
| Thêm API mới | `brain.json` → api_endpoints |
| Thay đổi DB | `brain.json` → database_schema |
| Fix bug | `session.json` → errors_encountered |
| Thêm dependency | `brain.json` → tech_stack |
| Feature mới | `brain.json` → features |
| Đang làm task | `session.json` → working_on |
| Hoàn thành task | `session.json` → pending_tasks, recent_changes |
| Cuối ngày | Cả hai |

### 6.5. Các bước tạo/update

**Bước 1: Update brain.json (nếu có thay đổi project)**
- Scan `package.json` → tech_stack
- Scan `prisma/schema.prisma` → database_schema
- Scan `src/app/api/**` → api_endpoints
- Scan `docs/specs/*.md` → features

**Bước 2: Update session.json (luôn update)**
- Files đã modified → recent_changes
- Task đang làm → working_on
- Errors gặp phải → errors_encountered
- Quyết định đã lấy → decisions_made

**Bước 3: Validate**
- Schema: `schemas/brain.schema.json`, `schemas/session.schema.json`
- Đảm bảo JSON hợp lệ trước khi save

**Bước 4: Save**
- `.brain/brain.json` - add vào `.gitignore` hoặc commit nếu team share
- `.brain/session.json` - luôn trong `.gitignore` (local state)

---

## Giai đoạn 7: Confirmation

1.  Báo cáo: "Em đã cập nhật bộ nhớ. Các file đã update:"
    *   `docs/architecture/system_overview.md`
    *   `docs/api/endpoints.md`
    *   `.brain/brain.json`
    *   `CHANGELOG.md`
    *   ...
2.  "Giờ đây em đã ghi nhớ kiến thức này vĩnh viễn."
3.  "Anh có thể tắt máy yên tâm. Mai dùng `/recap` là em nhớ lại hết."

### 7.1. Quick Stats
```
Brain Stats:
- Tables: X | APIs: Y | Features: Z
- Pending tasks: N
- Last updated: [timestamp]
```

### 7.2. Sub-projects Check (Bắt buộc)
1. **Phân tích bối cảnh:** AI quét session để tìm các từ khóa liên quan đến việc tạo dự án, thư mục con mới hoặc di chuyển mã nguồn (ví dụ: "dự án mới", "khởi tạo project", "new folder", "tạo service").
2. **Hành động:** 
   - Nếu có project mới: nhắc người dùng và hỏi thông tin tóm tắt để thêm vào danh sách `Sub-projects` trong `AGENTS.md`.
   - Nếu người dùng đồng ý: chỉnh sửa vùng `Sub-projects` trong file `AGENTS.md` (nằm ngoài vùng auto-sync) để ghi nhận dự án mới.
   - Nếu không phát hiện: Bỏ qua trong im lặng.

---

## NEXT STEPS:

`1️⃣ Nghỉ ngơi | 2️⃣ /recap (Mai quay lại) | 3️⃣ /plan hoặc /code (Làm tiếp)`

## BEST PRACTICES:

Chạy `/save-brain` sau tính năng lớn, cuối ngày, hoặc trước khi nghỉ dài.

---

## RESILIENCE PATTERNS (Ẩn khỏi User)

* **Write fail:** Retry 3 lần (đợi 1s, 2s, 4s). Vẫn fail → Hỏi user (Thử lại / Copy clipboard / Bỏ qua).
* **JSON Invalid:** Backup `brain.json.bak` → Tạo mới từ template → Báo user.
* **Error rõ ràng:** "Folder chưa có, em tạo nhé!" thay vì "ENOENT".