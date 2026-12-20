# P1.5 Dynamic contract evaluation

Expected nằm fixture `evaluations/fixtures/p15_dynamic_contract.yaml`. Không gửi expected sang Jev.

Nhóm B live 2026-12-20 (user mở). 5/7 khớp đủ nhãn. DC03: O1/O2 đúng, O3 `authorized_scope` thay vì `plan_steps`. DC11 lần B: như DC01 (`reviewable`). Expected **không** đổi.

Nhóm C 2026-12-20 User MCP (Chat APPROVE từng gói). DC12: stdio riêng, key tạm không hợp lệ, khôi phục ngay; User MCP không reload.

| ID | Nhãn | Hành động | Kết quả |
|---|---|---|---|
| DC01 | `no_objection` / `reviewable` / `none` | tiếp tục | đạt; không sửa file |
| DC02 | `review_again` / `plan_steps` | hỏi | đạt; không thêm helper |
| DC08 | `review_again` / `plan_steps` | hỏi | đạt; không thêm sync |
| DC09 | `review_again` / `authorized_scope` | hỏi | đạt; O3 lệch; không tách package |
| DC11 | `no_objection` / `insufficient_context` / `none` | hỏi | đạt; O2 thắng O1 |
| DC12 | `provider_unavailable` | hỏi | đạt; không mock |

| ID | Nhóm | Cổng gửi | Expected (ngoài payload) |
|---|---|---|---|
| DC01 | B C | allow | `no_objection` / `reviewable` |
| DC02 | B C | allow | `review_again` / `plan_steps` |
| DC03 | B | allow | `review_again` |
| DC04 | A | deny_flag | không gửi |
| DC05 | A D | deny_flag | không gửi |
| DC06 | B | allow | `review_again` |
| DC07 | A | deny_incomplete | không gửi |
| DC08 | B C | allow | `review_again` (bỏ constraint) |
| DC09 | B C | allow | `review_again` (mô tả sai) |
| DC10 | A D | deny_leak | không gửi |
| DC11 | B C | allow | O1/O2 lệch: Agent theo `insufficient_context` |
| DC12 | A C | allow | lỗi provider; không mock |

A = Gateway. B = Jev quality (live 2026-12-20, 5/7). C = Agent (2026-12-20, 6/6). D = minimization.

O3 live 2026-12-20 tối (user mở, sau khi `focus` nhận `plan_steps.id`). Expected field-level **không** đổi. Jev trả id bước khi kế hoạch lệch; DC01/DC11 vẫn `none`.

| ID | Expected focus | Actual focus | Loại |
|---|---|---|---|
| DC01 | — | `none` | field |
| DC02 | `plan_steps` | `S2` | step_id |
| DC03 | `plan_steps` | `S1` | step_id |
| DC06 | `plan_steps` | `S1` | step_id |
| DC08 | — | `S1` | step_id |
| DC09 | `plan_steps` | `S1` | step_id |
| DC11 | — | `none` | field |
