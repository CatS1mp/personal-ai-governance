# P1.5 Dynamic contract evaluation (chuẩn bị)

Expected nằm fixture `evaluations/fixtures/p15_dynamic_contract.yaml`. Không gửi expected sang Jev. **Chưa** gọi TypeSafe trong bước này.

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

A = Gateway. B = Jev quality (NOT RUN live P1.5). C = Agent. D = minimization.
