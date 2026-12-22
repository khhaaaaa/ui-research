# Quy ước dữ liệu

Mọi nguồn (Mobbin, component.gallery, nguồn sau này) đi qua cùng một đường:

```
nguồn  →  cache/ (bản thô)  →  data/<chủ-đề>.json (chuẩn hoá)  ─┐
                                                                 ├→  research/<chủ-đề>.html (trang xem)
                                         templates/ (giao diện)  ─┘
```

Quy ước này dùng chung cho **2 skill**. Mỗi skill là một quy trình cố định, chạy qua cùng lệnh `python3 scripts/research.py`, và dừng ở trang research:

| Skill | Dùng cho | Các bước |
|---|---|---|
| [`flow-research`](.claude/skills/flow-research/SKILL.md) | So sánh flow giữa các app (Mobbin) | `new` → Mobbin MCP → `normalize mobbin` → chú thích → report (bắt buộc) → `build` → xem trang |
| [`component-research`](.claude/skills/component-research/SKILL.md) | Ví dụ component (component.gallery) | `run component-gallery <slug…>` (= `fetch` + `normalize` + `build`) → report (khi được hỏi) → xem trang |

Thông số của từng skill (giới hạn số từ, dòng so sánh, độ trễ tải…) nằm trong mục **Thông số** của chính file skill đó. Script đọc thẳng từ đó.
Xem chủ đề đang ở bước nào: `research.py status <topic>`.

## Thư mục

| Thư mục | Chứa gì | Ai ghi |
|---|---|---|
| `cache/` | Bản thô, giữ nguyên như lúc tải: `cache/component-gallery/<slug>.html`, `cache/mobbin/<topic>/<collection-id>.json` (kết quả MCP). Xoá được, nhưng bản thô Mobbin không tải lại bằng script được. | Script `fetch` · Claude (Mobbin MCP) |
| `data/` | Dữ liệu chuẩn hoá, **nguồn sự thật duy nhất**. Mỗi chủ đề 1 file `data/<topic>.json`. | Script `normalize` (field máy) · Claude/người (field người viết) |
| `data/images/<topic>/` | Ảnh đã tải về máy (link ảnh của nguồn có thể hết hạn). | Script `normalize` |
| `templates/` | Giao diện chung: `page.html` (khung), `app.css`, `app.js` (vẽ trang từ dữ liệu). Mọi trang dùng chung một bộ. | Người (đổi = đổi cấu trúc, hỏi trước) |
| `research/` | Trang xem `<topic>.html` (= khung + dữ liệu chủ đề), trang tổng `index.html`, `assets/` (chép từ `templates/`), bản gộp `catalog.json` và `catalog.csv`. | Script `build`. **Không sửa tay.** |
| `logs/runs.jsonl` | Nhật ký: mỗi lần chạy 1 bước ghi 1 dòng (thời gian, số lượng, lỗi). Dùng để tối ưu. | Script (mọi bước) |
| `scripts/` | `research.py` (lệnh chung), `lib.py` (dùng chung), `build.py` (build + kiểm tra), `sources/<nguồn>.py` (mỗi nguồn 1 adapter). | Người |
| `taxonomy.json` | Phân loại dùng chung: type, nhóm, category, facet. | Người |
| `.claude/skills/flow-research/`, `component-research/` | Quy trình cố định cho Claude, kèm mục Thông số mà script đọc. **Muốn tối ưu thì chỉ sửa ở đây.** | Người |
| `conventions.md` | File này. | Người |

## Quy tắc

1. **Chỉ đi một chiều.** `cache/` → `data/` → `research/`. Muốn đổi nội dung thì sửa `data/`, đổi giao diện thì sửa `templates/`, rồi build lại.
   Các lần crawl sau chỉ thêm dữ liệu vào `data/`, không đụng tới giao diện.
2. **1 chủ đề = 1 file data = 1 trang research**, cùng tên: `data/text-input.json` ↔ `research/text-input.html`.
3. **Máy viết phần máy, người viết phần người.** `normalize` chạy lại bao nhiêu lần cũng ra cùng kết quả và **giữ nguyên** field người viết (khớp item theo `source_id`).
4. **Không chép dữ liệu.** Ảnh, ghi chú, nhãn chỉ nằm trong `data/`. Trang xem và catalog luôn sinh từ đó.
5. **Phân loại theo `taxonomy.json`.** Mỗi chủ đề đúng 1 `category`. `labels` chỉ dùng facet có trong taxonomy. Cần loại mới thì thêm vào taxonomy trước.
6. **Kiểm tra 2 mức.** *Lỗi* (sai cấu trúc / tên / taxonomy, thiếu ảnh, thiếu chú thích bắt buộc): không build. *Cảnh báo* (vượt số từ): vẫn build.
7. **Thông số nằm trong file skill, không nằm trong code.** Tối ưu (đổi cách làm, đổi số) thì sửa file skill và tăng `version` của skill đó. Đổi cấu trúc, schema, taxonomy, script hay template thì phải hỏi người dùng trước, rồi ghi vào "Lịch sử quy trình".
8. **Dừng ở trang research.** Skill không làm gì sau khi trang đã build và kiểm tra xong.

## Đặt tên

| Thứ | Quy tắc | Ví dụ |
|---|---|---|
| Chủ đề flow | `<hành-trình>-<lĩnh-vực>-apps`, kebab-case không dấu | `onboarding-todo-apps`, `login-banking-apps` |
| Chủ đề component | slug của nguồn | `text-input`, `date-input` |
| Collection | `<app>-<hành-trình>` cho flow, slug cho component | `todoist-onboarding`, `text-input` |
| Bản thô Mobbin | `cache/mobbin/<topic>/<collection-id>.json` | `cache/mobbin/onboarding-todo-apps/todoist-onboarding.json` |
| Ảnh | `data/images/<topic>/<collection>-<NN>[-<mô-tả>].<ext>`, NN có số 0 phía trước | `todoist-onboarding-01.jpg`, `text-input-002-ant-design.webp` |
| Ngày | `YYYY-MM-DD` | `2026-12-21` |
| Field | tiếng Anh, snake_case | `fetched_at`, `source_url` |
| Nội dung người viết | tiếng Việt; tên riêng và chữ trên màn hình giữ nguyên (để trong ngoặc kép) | |

## Schema `data/<topic>.json`

Ký hiệu: 🤖 = script ghi (không sửa tay) · ✍️ = Claude/người viết ở bước 4 (script giữ nguyên khi chạy lại).

```jsonc
{
  "topic": "onboarding-todo-apps",      // 🤖 = tên file
  "type": "flow",                       // 🤖 flow | component
  "category": "onboarding",             // 🤖 taxonomy.categories
  "title": "Onboarding: Todoist vs TickTick",   // ✍️
  "summary": "…",                       // ✍️ 1–2 câu
  "fetched_at": "2026-12-21",           // 🤖
  "collections": [{
    "id": "todoist-onboarding",         // 🤖
    "title": "Todoist · Onboarding",    // 🤖
    "source": "mobbin",                 // 🤖
    "source_url": "https://…",          // 🤖
    "platform": "ios",                  // 🤖 ios | web
    "summary": "A → B → C",             // ✍️ (flow)
    "attributes": { "app": "Todoist" }, // 🤖 (+ ✍️ brand_color tuỳ chọn)
    "items": [{
      "order": 1,                       // 🤖
      "source_id": "4d70a3b4-…",        // 🤖 id của item ở nguồn (khoá để ghép khi chạy lại)
      "title": "Splash",                // ✍️ flow · 🤖 component
      "note": "…",                      // ✍️
      "image": "images/onboarding-todo-apps/todoist-onboarding-01.jpg",  // 🤖 tương đối so với data/
      "url": null,                      // 🤖
      "labels": { "stage": ["splash"] },// ✍️ flow · 🤖 component (design_system, tech, features)
      "source_image": null              // 🤖 tuỳ chọn
    }]
  }],
  "report": { … },                      // ✍️ xem mục Report bên dưới. Flow: bắt buộc. Component: khi được hỏi
  "comparison": {                       // ✍️ chỉ flow; dòng lấy từ comparison.dimensions[category] trong skill flow
    "rows": [{ "dimension": "Đăng ký", "values": { "todoist-onboarding": "…", "ticktick-onboarding": "…" } }]
  },
  "insights": [                         // ✍️ chỉ flow; ≥ insights.min_blocks khối, mỗi khối 2–5 ý
    { "title": "Todoist: …", "points": ["…", "…"] }
  ],
  "notes": [ { "heading": "…", "html": "…" } ]   // ✍️ tuỳ chọn
}
```

Bắt buộc phải có trước khi build (`annotation.required_item_fields` trong mục Thông số của từng skill):
- **Flow:** mỗi item có `title`, `note`, `labels.stage`. Đủ mọi dòng `comparison` cho mọi collection. Đủ số khối `insights`.
- **Component:** mỗi item có `title`.

Bảng so sánh trên trang = dòng **tự tính** (Số màn, Số màn theo giai đoạn, tính từ `labels.stage`) + các dòng `comparison`.

## Report

Report component và report flow dùng **cùng một khuôn**: cùng 7 mục, cùng cách trích bằng chứng, chỉ khác tên mục hiển thị. Tên mục, số ý, số ref tối thiểu nằm trong `report.sections` ở mục Thông số của từng skill.

| key | Kiểu | Component | Flow |
|---|---|---|---|
| `purpose` | đoạn văn | Dùng làm gì (và khi nào không dùng) | Flow này để làm gì |
| `differences` | danh sách ý | Khác component khác ở đâu | Các app khác nhau ở đâu |
| `states` | danh sách ý | Trạng thái | Trạng thái trong flow |
| `naming` | danh sách ý | Cách đặt tên (tên các design system dùng) | Cách đặt tên (chữ trên màn) |
| `do` | danh sách ý | Nên làm | UX/UI học được gì |
| `avoid` | danh sách ý | Cần tránh | Cần tránh |
| `sources` | danh sách link | Nguồn | Nguồn |

```jsonc
"report": {
  "purpose": "…",
  "states": [ { "title": "Có placeholder", "note": "…", "refs": ["text-input#12", "text-input#32"] } ],
  "sources": [ { "label": "component.gallery: Text input", "url": "https://…" } ]
}
```

- **`refs`** là bằng chứng: item trong chính chủ đề, dạng `<collection>#<order>`. Build báo lỗi nếu ref không tồn tại, hoặc thiếu ref ở mục bắt buộc phải có. Trang xem hiện ref thành ảnh nhỏ, bấm vào để phóng to.
- Chỉ viết những gì thấy trong dữ liệu. Không thấy thì ghi rõ là không thấy, không bịa.
- Report flow: brainstorm ở nháp trước rồi mới viết (xem skill `flow-research`).

## Theo từng nguồn

| Nguồn | Adapter | Bản thô | Ghi chú |
|---|---|---|---|
| component.gallery | `scripts/sources/component_gallery.py` | `cache/component-gallery/<slug>.html` | Mỗi component 1 chủ đề, category tự gán theo `taxonomy.component_categories`. robots.txt: `use=reference`, `ai-train=no`. |
| Mobbin | `scripts/sources/mobbin.py` | `cache/mobbin/<topic>/<collection-id>.json` | Không có script fetch: Claude gọi Mobbin MCP rồi lưu nguyên object flow. Link ảnh hết hạn sau 30 ngày nên `normalize` tải ảnh ngay. |

**Thêm nguồn mới:** tạo `scripts/sources/<nguồn>.py` với 2 phần, lấy bản thô vào `cache/<nguồn>/` và `normalize()` ghi `data/<topic>.json` qua `lib.upsert_topic`. Rồi thêm vào `research.py` và bảng trên.

## Tối ưu quy trình

- **Chỉ sửa file skill.** Cách làm ở các mục trong `SKILL.md`, con số ở mục Thông số. Mỗi skill tự lo phần của mình: tối ưu flow không đụng tới component, và ngược lại.
- **Đo:** `research.py stats` tổng hợp `logs/runs.jsonl` theo bước và nguồn (số lần, thời gian, lỗi, số trang, số ảnh tải mới / dùng lại).
- **So sánh trước/sau:** tăng `version` trong mục Thông số. Mỗi dòng log ghi `skill_version` (vd `flow-2`), nên so được trước và sau.
- **Không phải tối ưu** (phải hỏi trước): đổi script, adapter, template trang, taxonomy, schema.

## Lịch sử quy trình

| Ngày | Thay đổi |
|---|---|
| 2026-12-22 | Quy trình 6 bước, `research.py`, adapter theo nguồn, log chạy, kiểm tra 2 mức, comparison/insights có cấu trúc. |
| 2026-12-22 | Taxonomy thêm 6 giai đoạn checkout (Chọn món → Theo dõi đơn). Skill `flow-research` lên version 2: thêm dòng so sánh riêng cho checkout. |
| 2026-12-22 | Tách template ra `templates/`, trang chỉ còn khung + dữ liệu. Đổi tên skill thành `flow-research` / `component-research`. Thêm report chung khuôn cho component và flow. |
| 2026-12-22 | Tách thành 2 skill (`flow-research`, `component-research`) dùng chung quy ước này. Bỏ `research.config.json`, thông số chuyển vào mục Thông số của từng skill. Log đổi từ `config_version` sang `skill_version`. |
