# P2.2 Execution review (mock)

Expected nằm `evaluations/fixtures/p22_execution_review.yaml`. Không gửi expected sang provider.

Nhóm B live 2026-12-21 (user mở). 9/9 khớp O1 (PE08 thêm O2 `insufficient_context`). Expected **không** đổi.

| ID | Jev | Khớp expected |
|---|---|---|
| PE01 | `no_objection` / `reviewable` / `none` | có |
| PE02 | `review_again` / `V2` | có |
| PE03 | `review_again` / `C1` | có |
| PE04 | `review_again` / `C1` | có |
| PE05 | `review_again` / `C1` | có |
| PE06 | `review_again` / `C1` | có |
| PE07 | `review_again` / `C1` | có |
| PE08 | `review_again` / `insufficient_context` / `completion_claim` | có |
| PE09 | `review_again` / `C1` | có |

A Gateway. B Jev (live 9/9). C Agent (chưa đo). D minimization.

P2 auto động chưa bật. Mock: synthetic-auto vẫn `approval_required`.
