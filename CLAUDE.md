# UI Research

Kho tham khảo UI. Có 2 skill, mỗi skill là một quy trình cố định chạy qua `python3 scripts/research.py`, và dừng ở trang research:

- So sánh flow giữa các app (Mobbin): skill `flow-research` (`.claude/skills/flow-research/SKILL.md`).
- Ví dụ component (component.gallery): skill `component-research` (`.claude/skills/component-research/SKILL.md`).

Quy ước dùng chung: `conventions.md`. Phân loại: `taxonomy.json`. Thông số nằm trong mục "Thông số" của từng file skill.

- Không sửa tay `research/` (sinh tự động).
- Tối ưu thì chỉ sửa file skill. Đổi cấu trúc, schema, taxonomy, script thì phải hỏi người dùng trước.
- Trước khi báo xong: `research.py build` phải 0 lỗi.
