# UI Research: kho tham khảo UI

Flow từ Mobbin và component từ component.gallery, gom về một chỗ, mỗi lần research đi cùng một quy trình.

- **Quy ước dữ liệu** (thư mục, đặt tên, schema, 6 bước): [conventions.md](conventions.md)
- **2 skill cho Claude:**
  - [flow-research](.claude/skills/flow-research/SKILL.md): so sánh flow giữa các app, vd "research onboarding của 2 app ngân hàng".
  - [component-research](.claude/skills/component-research/SKILL.md): kéo ví dụ component, vd "kéo component tabs".
- **Thông số:** mục "Thông số" trong từng file skill. Muốn tối ưu thì chỉ sửa ở đó. · **Phân loại:** [taxonomy.json](taxonomy.json)

```
nguồn → cache/ (bản thô) → data/<chủ-đề>.json (chuẩn hoá) + templates/ (giao diện) → research/<chủ-đề>.html (trang xem)
```

## Bài nộp: 9 bước

| Bước | Việc | Kết quả trong repo |
|---|---|---|
| 01 | Kết nối Mobbin MCP | Skill [flow-research](.claude/skills/flow-research/SKILL.md) bước 2: gọi `search_flows`, lưu nguyên JSON thô (mỗi item trong `data/` giữ `source_id`, `url` về Mobbin). |
| 02 | Crawl thử một flow | Flow login của 2 app iOS: [research/login-banking-apps.html](research/login-banking-apps.html), Monzo 11 màn vs Revolut 8 màn. Thêm onboarding Todoist 14 vs TickTick 13 và checkout DoorDash 10 vs Uber Eats 6. |
| 03 | Thêm nguồn thứ 2 | component.gallery crawl được. Hạn chế: robots.txt ghi `use=reference`, `ai-train=no`, chặn bot AI → chỉ dùng tham khảo, không train. Ghi ở [conventions.md](conventions.md) (mục Nguồn) và skill [component-research](.claude/skills/component-research/SKILL.md). |
| 04 | Viết hàm crawl | [scripts/sources/component_gallery.py](scripts/sources/component_gallery.py): lấy danh sách component rồi tải trang + ảnh (Python, chỉ thư viện chuẩn), chạy qua [scripts/research.py](scripts/research.py). |
| 05 | Crawl thử một component | Text field: [research/text-input.html](research/text-input.html), 69 example. |
| 06 | Tách template và data | [templates/](templates/) (`page.html`, `app.css`, `app.js`) + [data/](data/) (mỗi chủ đề 1 file JSON) → build ra [research/index.html](research/index.html) và từng trang. |
| 07 | Đóng gói thành skill | 2 skill tách biệt: [component-research](.claude/skills/component-research/SKILL.md) và [flow-research](.claude/skills/flow-research/SKILL.md), dùng chung [conventions.md](conventions.md). Thông số nằm trong mục "Thông số" của từng skill. |
| 08 | Định nghĩa report | Khuôn report 7 mục ([conventions.md](conventions.md) → Report): dùng làm gì, khác nhau ở đâu, states, naming, học được gì, cần tránh, nguồn. Test trên `text-input`. |
| 09 | Đánh giá flow | Report flow cùng khuôn, mỗi ý trỏ về màn làm bằng chứng. Skill flow-research bước 5: brainstorm trước, viết sau. Có ở cả 3 chủ đề flow. |

### Ảnh không có trong repo

`data/images/` và `cache/` (ảnh chụp màn hình, trang gốc) không được đẩy lên vì Mobbin và component.gallery chỉ cho dùng để tham khảo. Trang trong `research/` vẫn có đủ chữ, chú thích và report, chỉ thiếu hình. Tạo lại trên máy:

- Component: `python3 scripts/research.py run component-gallery <slug…>`.
- Flow: chạy lại skill flow-research (cần Mobbin MCP), vd "research checkout của DoorDash và Uber Eats". Chú thích và report đã viết được giữ nguyên.

## Lệnh hay dùng

Kéo vài component (tải bản thô + chuẩn hoá + build):

```bash
python3 scripts/research.py run component-gallery tabs textarea
```

Chủ đề đang ở bước nào, còn thiếu gì:

```bash
python3 scripts/research.py status
```

Build lại trang xem (tự kiểm tra quy ước trước):

```bash
python3 scripts/research.py build
```

Xem thống kê các lần chạy (để tối ưu):

```bash
python3 scripts/research.py stats
```

## Xem trang

Chạy server ở thư mục gốc:

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

rồi mở `http://127.0.0.1:8765/research/`.

## Hiện có

- 3 chủ đề flow, đều có report: `onboarding-todo-apps` (Todoist vs TickTick), `login-banking-apps` (Monzo vs Revolut), `checkout-food-delivery-apps` (DoorDash vs Uber Eats), iOS.
- Report component mẫu: `text-input`.
- 38/60 component của component.gallery. Phần còn lại: `research.py run component-gallery --all`. Những gì đã có sẽ không tải lại.
