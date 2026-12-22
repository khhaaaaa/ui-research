---
name: component-research
description: Kéo component UI (text field, button, modal, tabs…) từ component.gallery theo quy trình cố định của kho này, ra trang xem trong research/. Dùng khi người dùng muốn research, crawl, kéo thử, xem ví dụ của một hay nhiều component, hoặc kéo tiếp phần component còn thiếu. So sánh flow giữa các app thì dùng flow-research.
---

# Research component (component.gallery)

Lần nào cũng đi đúng các bước dưới đây, theo thứ tự, và **dừng ở trang research**. Không tự đặt cấu trúc, tên file hay khuôn trang mới.
Phần dùng chung (thư mục, đặt tên, schema, luật kiểm tra): `conventions.md`. Phân loại: `taxonomy.json`. Thông số: mục [Thông số](#thông-số) ở cuối file này, script đọc thẳng từ đó.

```
1 fetch → 2 normalize → 3 build → (4 report) → 5 xem trang
cache/component-gallery/   data/<slug>.json            research/<slug>.html
```

Xem component nào đã có: `python3 scripts/research.py status`.

## 0. Xác định component

- Đổi tên người dùng nói sang slug của nguồn: "text field" → `text-input`, "dropdown" → `dropdown-menu`. Danh sách slug ở `taxonomy.json` → `component_categories`.
- Không có trong danh sách thì nói rõ, không lấy component khác thế vào.
- **Chỉ kéo phần được hỏi.** Chỉ dùng `--all` khi người dùng nói rõ là kéo hết.

## 1–3. Tải, chuẩn hoá, build

Một lệnh làm cả 3 bước:

```
python3 scripts/research.py run component-gallery <slug …>
```

- **fetch:** kiểm tra `robots.txt` trước, rồi lưu trang gốc vào `cache/component-gallery/<slug>.html`. Có sẵn thì không tải lại (`--refresh` để tải lại).
- **normalize:** mỗi component 1 chủ đề `data/<slug>.json`. Category tự gán theo taxonomy. Ảnh tải về `data/images/<slug>/` (`--no-images` để bỏ qua).
- **build:** còn **lỗi** thì không build. Báo lại nguyên văn và sửa nguyên nhân (thường là adapter hoặc taxonomy), không sửa tay `data/`.

Component **không cần chú thích**: title, mô tả, design system, tech, features đều lấy từ nguồn. Mô tả giữ nguyên tiếng Anh như nguồn. Cảnh báo vượt số từ ở mô tả gốc thì để nguyên.

## 4. Report component (khi người dùng hỏi "report", "phân tích", "nên dùng thế nào")

Report có cùng khuôn với report flow (`conventions.md` → Report). Tên mục và số ý lấy từ `report.sections` trong thông số. Viết vào `report` của `data/<slug>.json`, tiếng Việt, rồi build lại.

| Mục | Lấy từ đâu |
|---|---|
| `purpose`: dùng làm gì | Mô tả của nguồn + xem các example. Nói rõ khi nào dùng, khi nào **không** dùng. |
| `differences`: khác component khác ở đâu | So với các component gần nhất trong **cùng category** của taxonomy (vd text input vs textarea, combobox, search input). Mỗi ý: dùng cái kia khi nào. |
| `states`: trạng thái | **Xem ảnh example**, mỗi trạng thái kèm ≥1 ref tới example thể hiện nó (dạng `<slug>#<order>`). Trạng thái không thấy trong ảnh thì không ghi. |
| `naming`: cách đặt tên | Đếm `title` của các item (tên design system đặt cho component). Mỗi ý là một tên: bao nhiêu design system dùng, kèm ref. Thêm tên khác từ nguồn (`other_names`). |
| `do` / `avoid`: nên làm / cần tránh | Rút từ example: cách làm nhiều design system cùng chọn → nên làm. Có ref thì ghi, đừng viết lời khuyên chung chung. |
| `sources`: nguồn | Trang component.gallery + trang tài liệu của các design system đã dẫn (lấy từ `url` của item). |

Xem ảnh theo nhóm: ghép 12–16 ảnh vào một trang tạm trong browser rồi chụp, không tạo file mới trong kho.

## 5. Xem trang

Mở `http://127.0.0.1:8765/research/<slug>.html` (server: `python3 -m http.server 8765 --bind 127.0.0.1` ở thư mục gốc). Kiểm tra số example khớp với lúc chạy, ảnh hiện đủ. **Dừng ở đây.**

## Báo kết quả

Link `research/<slug>.html` cho từng component → số example, số design system → example nào thiếu ảnh (nếu có). Có report thì thêm 2–3 ý chính (trạng thái hay thiếu, tên phổ biến nhất). Không kể lại từng bước.

## Không được

- Bỏ qua `robots.txt`.
- Dùng dữ liệu component.gallery để train AI. Nguồn chỉ cho phép dùng tham khảo (`ai-train=no, use=reference`).

## Tối ưu

Muốn tối ưu thì **chỉ sửa file này**: đổi cách làm ở các mục trên, đổi số ở mục Thông số, rồi tăng `version`. Mỗi lần chạy ghi `skill_version` vào `logs/runs.jsonl`, `research.py stats` cho so trước và sau. Ghi lại thay đổi ở mục Lịch sử.

## Thông số

Script đọc khối JSON dưới đây (giữ đúng JSON, không có chú thích trong khối).
- `http`: tải trang và ảnh. `page_delay_s` là thời gian chờ giữa 2 trang, `image_delay_s` giữa 2 ảnh.
- `component-gallery`: địa chỉ nguồn, có tải ảnh mặc định hay không.
- `annotation`: giới hạn số từ và field bắt buộc khi kiểm tra.
- `report`: khuôn report (tên mục, kiểu, số ý, số ref tối thiểu mỗi ý). `required: false` là report chỉ viết khi được hỏi.

```json
{
  "version": 1,
  "http": {
    "user_agent": "Mozilla/5.0 (compatible; ui-research-reference-crawler/1.0)",
    "timeout_s": 30,
    "retries": 3,
    "page_delay_s": 1.0,
    "image_delay_s": 0.25
  },
  "component-gallery": {
    "base_url": "https://component.gallery",
    "download_images": true
  },
  "annotation": {
    "summary_max_words": 40,
    "required_item_fields": ["title"]
  },
  "report": {
    "required": false,
    "point_title_max_words": 10,
    "point_note_max_words": 40,
    "sections": [
      {"key": "purpose", "label": "Dùng làm gì", "kind": "text", "max_words": 70},
      {"key": "differences", "label": "Khác component khác ở đâu", "kind": "points", "min": 2, "max": 6},
      {"key": "states", "label": "Trạng thái", "kind": "points", "min": 4, "max": 10, "min_refs": 1},
      {"key": "naming", "label": "Cách đặt tên", "kind": "points", "min": 2, "max": 8, "min_refs": 1},
      {"key": "do", "label": "Nên làm", "kind": "points", "min": 3, "max": 6},
      {"key": "avoid", "label": "Cần tránh", "kind": "points", "min": 2, "max": 5},
      {"key": "sources", "label": "Nguồn", "kind": "links", "min": 2, "max": 12}
    ]
  }
}
```

## Lịch sử

| version | Ngày | Thay đổi |
|---|---|---|
| 1 | 2026-12-22 | Tách từ skill `ui-research` chung. Thông số chuyển từ `research.config.json` vào file này. |
