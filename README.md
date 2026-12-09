# Personal AI Governance

Kho tri thức và quản trị AI cá nhân, độc lập model/nhà cung cấp.

Nguồn chuẩn: repo này. File Cursor là bản xuất. Không sửa Rule/Skill `external-live` từ đây.

## Dùng

```text
py -3 -m pip install -r requirements.txt
py -3 scripts/validate.py
py -3 -m unittest tests.test_governance
py -3 scripts/export_cursor.py
```

Khi tạo/sửa/gỡ chỉ dẫn bền vững: skill `instruction-governance`, rồi proposal → duyệt → registry + CHANGELOG → export.

## Chưa làm (V2, cố ý bỏ MVP)

Không tạo file/module cho các mục này cho đến khi có nhu cầu thật.

| Mục | Là gì | Làm khi |
|---|---|---|
| Client 2 | Adapter host khác (Claude Code, Codex, ChatGPT…) | Dùng thêm một AI và cần đồng bộ chỉ dẫn |
| Promptfoo | Eval tự chạy, so sánh có/không rule | Có 10–30 task thật để đo rule có ích |
| Compiler | Chọn Rule/Skill/Case theo task, cắt context | Chỉ dẫn nhiều, nhồi hết vào context |
| Server | API/SQLite/MCP query kho | Nhiều máy/app, không chỉ mở Git repo |

Cùng nhóm sau: Rulesync, model gateway, multi-agent, vector DB.

## Cấu trúc

| Path | Việc |
|---|---|
| `governance/constitution.md` | Invariant L0 |
| `rules/meta-governance.md` | Meta rule (xuất alwaysApply) |
| `skills/instruction-governance/` | Meta skill |
| `governance/registry.yaml` | Chỉ mục SoT |
| `governance/proposals/` | Đề xuất chưa hiệu lực |
