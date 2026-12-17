---
name: instruction-governance
description: >
  Classifies, creates, updates, merges, and retires persistent AI instructions
  (Rule, Skill, Preference, Knowledge, Study Case). Detects conflicts, binding
  level, autonomy, and approval. Use when the user says tạo Rule, tạo Skill,
  đừng lặp, review Rule, tại sao vẫn mắc lỗi, quá phức tạp, lưu bài học,
  đề xuất cải tiến, retire/merge instruction, or when converting feedback into
  a lasting instruction.
---

# Instruction governance

Chạy khi đụng **chỉ dẫn bền vững**. Không chạy mỗi lần sửa một dòng code.

SoT: `P:\Projects\personal-ai-governance`. Cursor file là bản xuất.

## Quy trình

1. **Intent** — người dùng muốn lưu gì, một lần hay lâu dài.
2. **Classify** — đọc `references/classification.md`. One-off → dừng, ghi vào prompt/task.
3. **Tra registry** — `governance/registry.yaml`. Reuse / update / merge / create.
4. **Policy** — strength, scope, conflict, autonomy: `references/policy.md`. L0/L1 mâu thuẫn thật → dừng, hỏi.
5. **Sửa việc thật trước** nếu đây là hậu quả lỗi (learning loop: `references/evolution.md`).
6. **Proposal** — copy `governance/proposals/_template.md`. Không ghi SoT trước khi duyệt.
7. **Sau duyệt** — file + registry + `CHANGELOG.md`. Case: `knowledge/study-cases/_template.md`.
8. **Export** — `python scripts/export_cursor.py`. Không đụng `external-live`.
9. **Eval** — `python scripts/validate.py` + fixture/golden liên quan.

## Cấm

- Tự nâng case/draft thành Rule.
- AlwaysApply cho constitution, registry, hay toàn bộ case.
- Sửa Rule/Skill hiện có (`external-live`) trừ khi user yêu cầu rõ.
- Tạo file chỉ để đủ hình kiến trúc.
- Khóa cứng phương pháp trong Autonomous zone.

## Tham chiếu

- `references/classification.md`
- `references/policy.md`
- `references/evolution.md`
