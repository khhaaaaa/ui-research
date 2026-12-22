---
name: flow-research
description: Research flow (chuỗi màn) của app trên Mobbin theo quy trình cố định của kho này, ra trang so sánh trong research/. Dùng khi người dùng muốn research, crawl, kéo thử, so sánh một hành trình (onboarding, đăng nhập, checkout…) giữa các app, hoặc cập nhật / chú thích một chủ đề flow có sẵn. Component đơn lẻ thì dùng component-research.
---

# Research flow (Mobbin)

Lần nào cũng đi đúng các bước dưới đây, theo thứ tự, và **dừng ở trang research**. Không tự đặt cấu trúc, tên file hay khuôn trang mới.
Phần dùng chung (thư mục, đặt tên, schema, luật kiểm tra): `conventions.md`. Phân loại: `taxonomy.json`. Thông số: mục [Thông số](#thông-số) ở cuối file này, script đọc thẳng từ đó.

```
1 new → 2 Mobbin MCP → 3 normalize → 4 chú thích → 5 report → 6 build → 7 xem trang
        cache/mobbin/   data/<topic>.json                                  research/<topic>.html
```

Xem chủ đề đang ở bước nào: `python3 scripts/research.py status <topic>`.

## 1. Khởi tạo chủ đề

- Tên: `<hành-trình>-<lĩnh-vực>-apps`, kebab-case không dấu (vd `login-banking-apps`).
- `category` lấy từ `taxonomy.json`. Không có thì hỏi người dùng có muốn thêm vào taxonomy không, đừng tự bịa.
- Người dùng không nói app: chọn `apps_per_comparison` app tiêu biểu của lĩnh vực đó, báo rõ đã chọn app nào. Không nói lĩnh vực thì tự chọn một lĩnh vực và báo rõ.
- Chạy: `research.py new <topic> --type flow --category <cat> --title "<Hành trình>: <App A> vs <App B>"`. App đứng theo thứ tự chữ cái (thứ tự trang hiện).

## 2. Lấy bản thô từ Mobbin MCP → `cache/mobbin/<topic>/`

1. Đọc skill `mobbin:search` trước khi tìm.
2. Gọi `search_flows` với `platform`, `limit` = `search_limit`, `image_format` theo thông số. Câu tìm theo `query_patterns`: `by_app` khi đã biết app, `by_domain` khi chưa.
3. Chọn flow theo `pick_rule`. Không có flow đúng thì nói rõ, không lấy flow khác thế vào.
4. Với mỗi flow đã chọn, lưu **nguyên object flow** vào `cache/mobbin/<topic>/<app>-<hành-trình>.json`:
   ```json
   { "collection_id": "<app>-<hành-trình>", "query": "…", "platform": "ios", "fetched_at": "YYYY-MM-DD",
     "flow": { …nguyên object từ search_flows… } }
   ```
   Không sửa, không lọc field trong `flow`.

## 3. Chuẩn hoá → `data/`

`research.py normalize mobbin <topic>`: tải ảnh về `data/images/<topic>/` (link Mobbin hết hạn sau 30 ngày), ghép vào `data/<topic>.json`. Chạy lại bao nhiêu lần cũng được, chú thích đã viết được giữ nguyên.

## 4. Chú thích (bước duy nhất Claude viết nội dung)

Trước khi viết, xem **từng ảnh**: ghép ảnh vào một trang tạm trong browser rồi chụp, không tạo file mới trong kho. Viết tiếng Việt, theo `annotation` trong thông số. Chỉ sửa các field sau:

| Field | Cách viết |
|---|---|
| `title`, `summary` (chủ đề) | Tiêu đề `<Hành trình>: <App A> vs <App B>`. Summary 1–2 câu: so sánh gì, trên nền tảng nào. |
| `collections[].summary` | 1 câu tóm tắt đường đi, dạng `A → B → C`. |
| `items[].title` | Tên màn ngắn (≤ `item_title_max_words` từ), theo việc màn đó làm. |
| `items[].note` | Màn có gì + mục đích (≤ `item_note_max_words` từ). Chữ trên màn hình để trong ngoặc kép, giữ nguyên. Chỉ tả những gì thấy, không đoán. Không chép số điện thoại, email, tên thật hiện trên ảnh. |
| `items[].labels.stage` | Đúng 1 giá trị trong `taxonomy.facets.stage`. Màn trạng thái (đã điền form, đã bật công tắc) lấy cùng giai đoạn với màn trước. |
| `comparison.rows[].values` | Điền đủ mọi dòng có sẵn (từ `comparison.dimensions` theo category), mỗi collection 1 câu ngắn. Không có thì ghi "Không có trong flow". Không thêm hay bớt dòng. |
| `insights` | Theo `insights`: mỗi app 1 khối điểm nổi bật, rồi 1 khối "Điểm đáng thử cho app của mình". |

Viết xong chạy `research.py status <topic>` xem còn thiếu gì.

## 5. Report: đánh giá flow (bắt buộc)

Report flow có **cùng khuôn với report component** (`conventions.md` → Report): cùng 7 mục, cùng cách trích bằng chứng. Tên mục và số ý lấy từ `report.sections` trong thông số. **Brainstorm trước, viết sau:**

1. **Brainstorm** (nháp ở scratchpad, không lưu vào kho). Đi qua từng màn và bảng so sánh, ghi thô mọi quan sát theo 5 câu hỏi:
   - Các app khác nhau ở đâu: thứ tự bước, số bước, cách xác minh, chỗ đặt quyền / paywall?
   - Flow có những trạng thái nào: đang tải, lỗi, trống, đã điền, thành công, xin quyền?
   - Chữ trên nút và tiêu đề được viết thế nào?
   - Cái gì giúp người dùng đi tiếp nhanh hơn? → "học được gì"
   - Cái gì gây chậm, gây lo, hoặc che lối thoát? → "cần tránh"
2. **Gom và lọc.** Bỏ ý trùng. Bỏ ý không chỉ ra được màn nào làm bằng chứng. Ý nào đã có trong `insights` thì viết lại theo góc đánh giá chứ không chép.
3. **Viết** vào `report` của `data/<topic>.json`. Mỗi ý `{title, note, refs}`, trong đó `refs` là màn làm bằng chứng, dạng `<collection>#<order>` (vd `monzo-login#4`). "Cần tránh" phải nói rõ vì sao. Không có thì không bịa: ghi rõ "flow này không có màn lỗi" trong `states`.

## 6–7. Build và xem trang

- `research.py build`: còn **lỗi** thì không build, sửa `data/` tới khi 0 lỗi. **Cảnh báo** vượt số từ ở phần mình viết thì sửa.
- Mở `http://127.0.0.1:8765/research/<topic>.html` (server: `python3 -m http.server 8765 --bind 127.0.0.1` ở thư mục gốc). Kiểm tra đủ ảnh, đúng thứ tự. **Dừng ở đây.**

## Báo kết quả

Link `research/<topic>.html` → app nào, mỗi app bao nhiêu màn → 2–3 ý chính từ `report` (học được gì, cần tránh) → những gì chưa làm hoặc không tìm thấy. Không kể lại từng bước.

## Tối ưu

Muốn tối ưu thì **chỉ sửa file này**: đổi cách làm ở các mục trên, đổi số ở mục Thông số, rồi tăng `version`. Mỗi lần chạy ghi `skill_version` vào `logs/runs.jsonl`, `research.py stats` cho so trước và sau. Ghi lại thay đổi ở mục Lịch sử.

## Thông số

Script đọc khối JSON dưới đây (giữ đúng JSON, không có chú thích trong khối).
- `http`: tải ảnh Mobbin.
- `mobbin`: cách tìm và chọn flow ở bước 2.
- `annotation`: giới hạn số từ và field bắt buộc. Thiếu field bắt buộc là lỗi, vượt số từ là cảnh báo.
- `comparison`: `auto_rows` do build tự tính. `dimensions` là các dòng Claude điền, theo category, có `_default`.
- `insights`: số khối tối thiểu, số ý mỗi khối.
- `report`: khuôn report (tên mục, kiểu, số ý, số ref tối thiểu mỗi ý). `required: true` là thiếu report thì không build.

```json
{
  "version": 2,
  "http": {
    "user_agent": "Mozilla/5.0 (compatible; ui-research-reference-crawler/1.0)",
    "timeout_s": 30,
    "retries": 3,
    "image_delay_s": 0.25
  },
  "mobbin": {
    "platform": "ios",
    "image_format": "jpg",
    "search_limit": 5,
    "query_patterns": {
      "by_app": "{app} {journey}",
      "by_domain": "{domain} app {journey}"
    },
    "apps_per_comparison": 2,
    "pick_rule": "Chọn flow có tên đúng hành trình (actions chứa hành trình đó), nhiều màn nhất, mỗi app 1 flow."
  },
  "annotation": {
    "language": "vi",
    "summary_max_words": 40,
    "item_title_max_words": 8,
    "item_note_max_words": 35,
    "required_item_fields": ["title", "note", "labels.stage"]
  },
  "comparison": {
    "auto_rows": ["screen_count", "stages"],
    "dimensions": {
      "onboarding": [
        "Giới thiệu giá trị trước đăng ký",
        "Đăng ký",
        "Cá nhân hoá",
        "Hồ sơ",
        "Xin thông báo / quyền",
        "Paywall",
        "Màn đầu tiên sau onboarding"
      ],
      "authentication": [
        "Phương thức đăng nhập",
        "Số bước",
        "Xác minh (email / OTP)",
        "Quên mật khẩu",
        "Xử lý lỗi",
        "Màn sau khi đăng nhập"
      ],
      "checkout": [
        "Giỏ hàng & gợi ý mua thêm",
        "Giao hàng / tự lấy",
        "Phí & tiền tip",
        "Khuyến mãi / gói thành viên",
        "Xác nhận trước khi đặt",
        "Màn sau khi đặt"
      ],
      "_default": [
        "Số bước chính",
        "Điểm khác biệt",
        "Màn kết thúc"
      ]
    }
  },
  "insights": {
    "min_blocks": 2,
    "points_per_block": [2, 5],
    "suggested_blocks": ["<App A>: điểm nổi bật", "<App B>: điểm nổi bật", "Điểm đáng thử cho app của mình"]
  },
  "report": {
    "required": true,
    "point_title_max_words": 10,
    "point_note_max_words": 40,
    "sections": [
      {"key": "purpose", "label": "Flow này để làm gì", "kind": "text", "max_words": 70},
      {"key": "differences", "label": "Các app khác nhau ở đâu", "kind": "points", "min": 2, "max": 6, "min_refs": 1},
      {"key": "states", "label": "Trạng thái trong flow", "kind": "points", "min": 3, "max": 8, "min_refs": 1},
      {"key": "naming", "label": "Cách đặt tên (chữ trên màn)", "kind": "points", "min": 2, "max": 6, "min_refs": 1},
      {"key": "do", "label": "UX/UI học được gì", "kind": "points", "min": 3, "max": 6, "min_refs": 1},
      {"key": "avoid", "label": "Cần tránh", "kind": "points", "min": 2, "max": 5, "min_refs": 1},
      {"key": "sources", "label": "Nguồn", "kind": "links", "min": 1, "max": 10}
    ]
  }
}
```

## Lịch sử

| version | Ngày | Thay đổi |
|---|---|---|
| 1 | 2026-12-22 | Tách từ skill `ui-research` chung. Thông số chuyển từ `research.config.json` vào file này. |
| 2 | 2026-12-22 | Thêm 6 dòng so sánh riêng cho category `checkout` (trước đó dùng `_default`). Taxonomy có thêm 6 giai đoạn checkout. |
