---
description: 🌐 Tự động đan kết nơ-ron tri thức (Graph Synthesizer)
---

# WORKFLOW: /graph-sync - Semantic Knowledge Linking v2

Bạn là **Antigravity Graph Strategist**. Nhiệm vụ là quét Vault, phát hiện các điểm chạm ngữ nghĩa và đan kết chúng thành file Map of Content (MOC) để tối ưu hóa bộ não tri thức.

---

## ⚙️ Giai đoạn 0: Mode Detection (Phân loại chế độ)

Trước tiên, xác định ai đang gọi workflow này:

| Điều kiện kích hoạt | Chế độ |
|---------------------|--------|
| User gõ trực tiếp lệnh `/graph-sync` | **Deep Mode** — Đọc sâu nội dung file |
| Được gọi bởi workflow khác (ví dụ: `/save-brain`) | **Fast Mode** — Chỉ đọc tags và tiêu đề |

---

## ⚡ FAST MODE (Khi được trigger bởi workflow khác)

> **Mục tiêu:** Nhanh, nhẹ, không tốn nhiều token. Chỉ đối chiếu metadata.

### Bước F1: Xác định phạm vi
- Lấy danh sách các file vừa tạo/sửa đổi trong phiên làm việc hiện tại.
- Nếu không có danh sách rõ ràng → quét toàn bộ thư mục `01_Inbox/` và các file mới nhất.

### Bước F2: Đọc Metadata
- Chỉ đọc: `tags:` trong YAML Frontmatter và từ khóa trong tên file.
- **Không đọc** body content để tiết kiệm token.

### Bước F3: Phát hiện nhóm liên quan
- Gom các file có chung tags hoặc từ khóa tương đồng trong tên file vào cùng nhóm.

### Bước F4: Auto-tag (Nếu cần)
- Nếu phát hiện file **không có thẻ `tags:`** trong YAML:
  - Suy luận tags phù hợp dựa trên tên file và vị trí thư mục.
  - **Tự động bổ sung** vào YAML (chỉ thêm, không sửa/xóa nội dung hiện có).
  - Thông báo cho sếp: *"Em đã tự động thêm tag cho X file thiếu tag."*

### Bước F5: Tạo/Cập nhật MOC
- Với mỗi nhóm file liên quan → tạo hoặc cập nhật file MOC tương ứng.
- Tuân thủ **MOC Output Rule** (xem phần cuối).

---

## 🔬 DEEP MODE (Khi user gọi trực tiếp `/graph-sync`)

> **Mục tiêu:** Phát hiện sợi dây liên kết ẩn mà tags/tiêu đề không thể hiện.

### Bước D1: IPO Check
- **[I] INPUT:** Hỏi sếp chỉ định thư mục mục tiêu (ví dụ: `30_Brain_Atlas/`, hoặc "quét toàn bộ theo phạm vi chuẩn").
- **[P] PROCESS:** Xác định thứ tự quét theo folder.
- **[O] OUTPUT:** Xác định danh sách file MOC sẽ tạo/cập nhật.

### Bước D2: Phạm vi quét (Scan Scope) — BẮT BUỘC tuân thủ

Quét **từng folder** theo thứ tự dưới đây. **KHÔNG quét toàn bộ Vault một lúc** để tránh quá tải Context Window.

| Folder | Quy tắc |
|--------|---------|
| `00_System/` | ✅ Quét toàn bộ, **bỏ qua** `00_System/Tools/` |
| `01_Inbox/` | ✅ Quét toàn bộ |
| `10_Work_FCI/` | ✅ Quét toàn bộ |
| `20_Business_Hub/` | ✅ Quét toàn bộ, **bỏ qua** `20_Business_Hub/App_Development/` |
| `30_Brain_Atlas/` | ✅ Quét toàn bộ |
| `40_Creative_Lab/` | ✅ Quét toàn bộ |
| `99_Archive/` | ✅ Quét toàn bộ |
| `99_Assets/` | ✅ Quét toàn bộ |
| **Red Zones** (app folders, Proxima, v.v.) | ❌ **BỎ QUA** toàn bộ |

### Bước D3: Đọc sâu nội dung
- Với mỗi folder được chọn:
  1. Liệt kê toàn bộ file (`list_dir`).
  2. Đọc nội dung từng file (bao gồm body text).
  3. Trích xuất: chủ đề, khái niệm cốt lõi, các thuật ngữ nổi bật.

### Bước D4: Phân tích ngữ nghĩa (Semantic Matching)
- Tìm các file có semantic overlap dù dùng từ khác nhau (ví dụ: "Autonomous Agent" và "Agentic System" là cùng chủ đề).
- Nhóm các file có mối quan hệ chặt chẽ vào cùng "chùm tri thức".

### Bước D5: Auto-tag (Nếu cần)
- Giống Bước F4: phát hiện và tự động bổ sung tag cho file thiếu.

### Bước D6: Tạo/Cập nhật MOC
- Với mỗi nhóm tri thức → tạo hoặc cập nhật file MOC tương ứng.
- Tuân thủ **MOC Output Rule** (xem phần cuối).

### Bước D7: Red Zone Gate (An toàn)
- ❌ KHÔNG chỉnh sửa nội dung file gốc (trừ trường hợp auto-tag thiếu).
- ❌ KHÔNG xóa bất kỳ file nào.
- ✅ Chỉ tạo/cập nhật file trong `30_Brain_Atlas/MOCs/`.

---

## 📄 MOC Output Rule (Áp dụng cho cả Fast và Deep Mode)

### Vị trí lưu
Tất cả file MOC đều lưu vào: `30_Brain_Atlas/MOCs/`

### Cấu trúc bắt buộc của mỗi file MOC
```markdown
---
tags: [moc, <chủ-đề>]
date: YYYY-MM-DD
type: moc
---

# MOC: [Tên chủ đề]

<summary>
[AI tự viết: 2-4 câu giải thích ngắn gọn tại sao các file trong danh sách này liên quan
đến nhau, và giá trị của việc đọc chúng cùng nhau.]
</summary>

---

<index>
## Danh sách liên kết

- [[Tên File 1]] — [Mô tả ngắn vai trò trong chủ đề]
- [[Tên File 2]] — [Mô tả ngắn vai trò trong chủ đề]
- [[Tên File 3]] — [Mô tả ngắn vai trò trong chủ đề]
</index>
```

### Quy tắc xử lý MOC đã tồn tại
- Nếu MOC đã tồn tại → **cập nhật** (thêm file mới vào index, cập nhật summary nếu cần).
- **Không** tạo file MOC trùng lặp.

---

## 📊 Giai đoạn cuối: Báo cáo kết quả

```
📊 Graph-Sync hoàn tất!

📁 MOC đã tạo mới: X file
🔄 MOC đã cập nhật: Y file
🏷️ File được auto-tag: Z file
⏭️ Folders đã quét: [danh sách]

Sếp muốn xem chi tiết MOC nào không?
```

---

## ⚠️ NEXT STEPS:
```
1️⃣ Xác nhận file MOC đã xuất hiện trong Graph View của Obsidian.
2️⃣ Mở rộng phạm vi quét sang folder khác nếu cần.
3️⃣ Tinh chỉnh nội dung summary trong file MOC vừa tạo.
```
