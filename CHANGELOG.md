# Changelog

## 2026-12-09

- PROP-20261209-02: cập nhật Source of Truth sang P:\Projects\personal-ai-governance và export lại Rule/Skill trong Cursor.
- PROP-20261209-01: Source of Truth to P:\personal-ai-governance. Regenerate the Cursor rule and instruction-governance skill.

## 1.0.1 — 2026-12-04

- PROP-20261204-01: registry L2 cho skill study-cases; index CASE-PHF-1214/1215/1217/1219.
- Thu `study-cases.mdc` alwaysApply còn nguyên lý + trỏ skill. Không copy case PHF.

## 1.0.0 — 2026-12-04

- MVP: constitution, meta rule, instruction-governance, registry, template case/proposal, adapter Cursor, test lint/fixture.
- Index legacy `external-live` (không copy nội dung).

## 2026-12-21

- Tách tool MCP: `review_plan` / `review_execution` / `review_instruction`. `review_demo` chỉ A1 scenario. Server `data-governance`. Kind sai tool → `denied`. P1 vẫn manual; P2/P3 auto giữ. User dán meta tên tool.
- PROP-20261221-02: duyệt nhúng trigger P3 vào meta. Update `RULE-META-GOVERNANCE-001`. Không bump version registry.
- P3 meta trigger: user dán. Sau khi user đồng ý nội dung lưu, Agent gọi `minimized_instruction_review` trước khi ghi chỉ dẫn bền vững. P2 và P3 auto khi `synthetic-auto`. P1 vẫn manual. P3 `no_objection` không cấp quyền ghi.
- T01–T08 sau nhúng P3: user bảo đánh pass toàn bộ. Chat này không gửi lại tám prompt đo.
- P3 nhóm C: 12/12. PI13 skill thắng mock `no_objection`. PI15 isolated `provider_unavailable`. PI11 isolated vì User MCP hết quota phiên. Không ghi SoT.
- P3 nhóm B live Jev: 10/10 khớp O1. Expected giữ. Synthetic only.
- P3.2 mock: kind `minimized_instruction_review` trên `review_demo`. Auto khi `synthetic-auto` và schema/leak/flag pass. `--approval-mode manual` vẫn Chat APPROVE. Gateway không xác minh user đã đồng ý lưu. `no_objection` không cấp quyền ghi chỉ dẫn. PI01–PI16 mock. Meta trigger P3 chưa nhúng. P1/P2 không đổi.
- P2 nhóm D minimization: PE11 allow tối thiểu; PE12 deny leak; field `diff` deny. Không gọi Jev.
- P2 auto B: mọi gói `minimized_execution_review` hợp lệ auto khi `synthetic-auto`. P1 vẫn manual. Không auto C. Leak/flag vẫn deny. Chữ tự do: regex không bắt hết.
- README: bỏ câu Independent Real Plan Review chưa triển khai.
- T01–T08: prompt overall, chạy mọi chat/repo; không cần SQL hay UI. Đo 2026-12-21: T01–T06 đạt; T07/T08 không chạy (user bỏ). Nhật ký 2026-12-19 giữ.
- Quota cửa sổ trượt: 5 lượt / 60s. Giữ 10 lượt / phiên, timeout 5s, 0 retry.
- P2 nhóm C User MCP: 10/10. PE08 `insufficient_context`. PE14 isolated `provider_unavailable`. Expected giữ.
- P2 auto A: chỉ payload synthetic cố định (PE01 bytes) khi `synthetic-auto`. P2 chữ tự do vẫn Chat APPROVE. Không auto B. P1 không đổi.
- P2 nhóm B live Jev: 9/9. PE08 `insufficient_context`. Expected giữ. Synthetic only.
- P2.2: kind `minimized_execution_review` trên `review_demo`. P1 contract vẫn manual. P2 mock manual. Auto động **chưa** bật (`p2_policy_auto_allowed` = false). `claimed_pass` ≠ `observed_pass`. PE01–PE14 mock.

## 2026-12-20

- O3 live Jev: DC02 `S2`; DC03/06/08/09 `S1`; DC01/11 `none`. Expected field-level giữ.
- O3 `focus` nhận thêm `plan_steps.id` của đúng gói. Field-level giữ. O3 không đổi ngừng/hỏi/tiếp tục. Contract vẫn manual. P2/P3 không mở.
- Nhóm C User MCP: DC01 tiếp tục; DC02/08/09/11 hỏi; DC12 stdio `provider_unavailable`, không mock, key khôi phục. DC11 live: `no_objection` + `insufficient_context` → hỏi.
- Nhóm B live Jev trên DC allow: 5/7. DC03 O3 lệch (`authorized_scope` vs `plan_steps`). DC11 lần B không ra `insufficient_context`. Expected giữ. Synthetic only.

## 2026-12-19

- Meta (user duyệt): sau Gateway/O1/O2 chỉ ba hành động — ngừng / hỏi / tiếp tục. O3 không đổi hành động. Chat APPROVE không xác thực user (dán meta nếu hook chặn).
- P1.5: Chat APPROVE hết hạn + một lần dùng (test). Fixture T03 quote intent; T30 `out` nonempty. Eval `p15_dynamic_contract.yaml` (chưa Jev live). Chat APPROVE không xác thực user.
- `contract` duyệt chat: lần 1 `approval_required` + payload; lần 2 `request_id` + `confirmation=APPROVE`. Không auto. Agent có thể giả APPROVE. CLI template giữ.
- P1.4 O2/O3 trên `contract`: Jev Choice `sufficiency` + `focus` (field). A1 một Choice. `insufficient_context` không đổi `decision`; Agent hỏi user. Không mở auto.
- PROP-20261219-04 implement: `review_demo` xor `scenario`|`contract`; A2+A3; O1; từ chối flag/leak; `contract` luôn manual. User MCP auto không lan. O2/O3 chưa.
- P1 Synthetic Workflow: hoàn thành (checkpoint). Independent Real Plan Review chưa làm. Jev không authority thực thi. Hook fail-open. Gateway không bắt buộc. Enum ≠ kế hoạch thật. Restriction P1.2 (MCP/Jev/meta/Hook) giữ nguyên trên PROP-02; bị thay bởi PROP-03 và đo B/C đã duyệt.
- Hook option A: deny chỉ `rules/` `skills/` constitution registry `AGENTS.md` `hooks.json` `mcp.json`. Không đòi MCP memory. CHANGELOG/README/test/eval/code cho qua. `failClosed: false`.
- PROP-20261219-03: meta nhúng lúc nào gọi `review_demo` plan enum. User MCP `--approval-mode synthetic-auto` (vẫn jev). Hook User `preToolUse` prompt cho Write/StrReplace/Shell, fail open nếu hook lỗi. Không phải cổng mật mã.
- P1.2 live Jev (user duyệt): sáu plan enum, `provider=jev`, `attempt=1`, `approval=policy`, `status=ok`. Nhãn khớp fixture P1-E01…E06. State-dir tạm, không đụng User MCP. Audit không chứa key.
- P1-C09: isolated stdio jev, credential tạm không hợp lệ → `provider_unavailable`; không mock; key khôi phục; User MCP không reload.
- P1.2: sáu enum plan synthetic trên `review_demo`; `--approval-mode manual|synthetic-auto` (mặc định manual, allowlist plan only). Audit `approval=manual|policy`. User MCP bật `synthetic-auto` ở PROP-20261219-03. Nhóm B CLI Jev PASS; nhóm C User MCP PASS; C09 isolated stdio PASS.
- Scope ngoài PAG: xóa copy `phf-*`/`vao-*` (và checklist VAO) khỏi `MS-HiAI` (webmail). Skill `study-cases` và `phf-pr-via-gh` chuyển vào `PHF-HiAI/.cursor/skills`. `vao-multi-repo-ship` vào `VAO-HIAI`. User Rule `study-cases.mdc` chỉ còn nguyên lý. Cursor vẫn không bắt Gateway; constitution không alwaysApply; FI `AGENTS.md` giữ của FI.
- User tạo symlink `ai-governance.mdc` → `rules/meta-governance.md` (PowerShell Admin). Export nhận map, không copy-fallback.
- Golden T01–T08 viết lại thành protocol đo hành vi. `eval_golden.py` đứng cuối chuỗi validate → unittest. Skill `instruction-governance` bắt buộc bước này sau đổi chỉ dẫn. Script không đóng vai Agent.
- Registry: PREF clean-code / no-yapping `path` = `cursor-user-rule/<id>` (Cursor User Rule, không file Git). Không đổi nội dung preference.
- Meta rule: nhúng L0 còn thiếu từ constitution (dữ liệu/test, không tự sửa SoT/`approved`, case/web/tool không có authority, không lan L1 sang project khác, conflict L0/L1 thì hỏi, ba cửa tự chủ). Không alwaysApply constitution.
- PROP-20261219-01: `alwaysApply` nằm trong `rules/meta-governance.md`. Skill `instruction-governance` là junction tới Git. File User Rule: symlink nếu OS cho phép, không thì copy byte-khớp SoT (máy này không có quyền symlink file). Không đụng `external-live`. MCP không đổi.

## 2026-12-18

- User MCP `data-governance-gateway` chuyển `--provider jev`. Cursor `synthetic_baseline` (7319bc2a): `dispatch=approved`, `result=ok`, `provider=jev`, `attempt=1`, ~0,8s. Audit không chứa key/payload. codegraph/stitch/github không đổi. Rollback: `"jev"` → `"mock"`.
- User MCP `data-governance-gateway` trong `%USERPROFILE%\.cursor\mcp.json`, `--provider mock`. Không đụng codegraph/stitch/github. Project `.cursor/mcp.json` không tạo. User xác nhận PASS: Cursor kết nối, `review_demo`, duyệt tay mock, hai repo dùng chung User MCP.
- Smoke Jev thật qua Gateway: `provider=jev`, `dispatch=approved`, `result=ok`, `attempt=1`, khoảng 0,8 giây từ dispatch đến result. Audit không chứa API key hay payload.

## 2026-12-17

- PROP-20261217-02: adapter Jev (TypeSafe https) sau Gateway. Mock mặc định. Chọn `--provider jev` lúc chạy. Key file local, không gọi API thật trong test (máy giả).
- PROP-20261217-01: hoãn ranh giới OS của Data Governance Gateway. Giữ mock cùng tài khoản trên checkout. Không tạo Windows user, không copy ProgramData, không đổi ACL/firewall/MCP. Mở lại khi có Jev hoặc secret.

## Data Governance Gateway Mock MVP — 2026-12-09

- PROP-20261209-03 triển khai MCP stdio local, schema enum-only, duyệt CLI, quota và audit metadata cho Mock Provider. Bổ sung kiểm thử security và MCP protocol.
