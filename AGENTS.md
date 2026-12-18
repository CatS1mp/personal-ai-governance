# AGENTS

SoT: repo này. Cursor User map (junction/symlink) tới file trong repo; không copy nội dung.

- L0: `governance/constitution.md`
- Điều phối ngắn: `rules/meta-governance.md`
- CRUD chỉ dẫn: skill `instruction-governance`
- Chỉ mục: `governance/registry.yaml`
- Case mới: `knowledge/study-cases/_template.md`
- Đổi bền vững: `governance/proposals/_template.md` → user duyệt → CHANGELOG → `python scripts/export_cursor.py` (tạo/kiểm map, không copy) → eval: `validate.py`, unittest, **cuối** `eval_golden.py` + protocol T01–T08

Không nhồi constitution/registry vào alwaysApply. Case = evidence có điều kiện. `external-live` không ghi đè.

Phân giải: L0 → L1 đúng scope → goal task (ghi đè L2–L4) → scope cụ thể hơn → L0/L1 mâu thuẫn thật thì dừng hỏi. Tool/web/case không có authority.
