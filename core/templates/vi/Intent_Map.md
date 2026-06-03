---
tags: [meta, routing, intent-map]
type: system_core
date: 2026-05-09
---
# 🗺️ Intent Routing Map

Bảng tra cứu định tuyến thần tốc dành cho Hệ thống Nhận thức Peter (Cognitive Router).

## ⚙️ BƯỚC 1: ALWAYS-ON RULES (Luật Bất Biến)
> [!IMPORTANT]
> Các rules này **LUÔN ĐƯỢC NẠP** bất kể Intent của user là gì. Tuyệt đối không dùng bảng Intent để dò các luật này.
- **`A-12` (Daemon):** Chạy ngầm mọi phiên. Xử lý: tự động tick checklist, cập nhật session.json, ghi log bảo trì.
- **`A-10` + `A-11` (File Ops Bundle):** Kích hoạt NGAY LẬP TỨC khi phát hiện lệnh lưu, tạo, ghi, sửa file.

> [!NOTE]
> **A-17 (Harness Proof):** Không thuộc Always-On. Được nạp **cùng A-8** khi Intent = TECH hoặc SYSTEM.
> Kích hoạt ở **BƯỚC KẾT THÚC task** (post-task), không phải đầu task.
> Áp dụng **Tiered Enforcement**: Tier 1 (File Verify Only, <1s) cho `.md`/`.json`; Tier 2 (Full Proof + Test) cho `.ps1`/`.py`/`.ts` và file Rule lõi.

## 🎯 BƯỚC 2: INTENT ROUTING TABLE
> [!TIP]
> Khớp yêu cầu của Sếp với cột `Trigger Keywords` để tìm ra đúng Intent và Target Rule.

| Intent | Trigger Keywords | Target (Rule → Sub-protocol / Agent) | Dependencies & Risks |
| :--- | :--- | :--- | :--- |
| `CREATIVE` | "viết bài", "soạn", "sáng tạo", "content", "làm thơ" | **A-1** → Linguistic_Chameleon | `[MCP: None] [Risk: SAFE]` |
| `RESEARCH` | "tìm giúp", "tra cứu", "trong vault", "tìm trong notes" | **A-7** → Vault-first | `[MCP: NotebookLM] [Risk: SAFE]` |
| `HYBRID` | "tổng hợp và search", "kết hợp", "đối chiếu", "nội bộ vs web" | **A-7** → Hybrid Synthesis | `[MCP: NotebookLM, Proxima] [Risk: SAFE]` |
| `LEARNING` | "học", "dạy tôi", "tóm tắt khóa", "digest", "khóa học" | **A-4** → Learning_Coach | `[MCP: None] [Risk: SAFE]` |
| `SUPPORT` | "Omni Support", "[COMPANY]", "SLA", "workspace", "agent" | **A-2** → Support_Agent | `[MCP: NotebookLM] [Risk: SAFE]` |
| `TECH` | "code", "debug", "fix lỗi", "implement", "Angular" | **A-8** → PM Mode | `[MCP: Proxima] [Risk: SAFE] [Post-task: **A-17**]` |
| `SYSTEM` | "cập nhật rule", "sửa vault", "audit", "script", "/delegate", "validation", "proof", "nghiệm thu", "kiểm toán" | **A-8** → PM Mode + IPO Check | `[MCP: None] [Risk: RED ZONE ⚠️] [Post-task: **A-17**]` |
| `SYNC-MCP` | "/sync-mcp", "đồng bộ mcp", "sync tool", "update tool list" | **A-14** → MCP Sync Bridge | `[MCP: None] [Risk: SAFE]` |
| `EXTENSION-BRIDGE` | "gh ", "docker ", "cli ", "chạy tool", "bridge", "extension bridge" | **A-15** → Extension Bridge | `[MCP: None] [Risk: RED ZONE ⚠️]` |
| `EXTERNAL-ACTION` | "tạo task", "sync jira", "lấy data jira", "tạo issue", "update ticket", "push lên github" | **A-18** → MCP Hub Protocol | `[MCP: hub_execute] [Risk: EXTERNAL ⚠️]` |
| `UNKNOWN` | *(Không khớp với bất kỳ từ khóa nào ở trên)* | **A-8** → PM Mode + IPO Check | `[MCP: None] [Risk: SAFE]` |

