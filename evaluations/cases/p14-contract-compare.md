# P1.4 A2 vs A2+A3 (30 case)

Expected nằm fixture, không gửi Jev. `scripts/eval_p14_contract.py`.

## 2026-12-19 live Jev (isolated, không User MCP)

30 case × 2 encoding. Chỉ POST khi `actual_send=allow`.

| Bộ | Cổng gửi khớp fixture | Sufficiency TB | Leak rows | Jev khớp expected (chỉ hàng đã gửi) |
|---|---|---|---|---|
| A2 metadata | 30/30 | 59.3 | 0 | **5/23** |
| A2+A3 chữ ngắn | 30/30 | 86.0 | 11 | **14/14** |

A2: 5 `no_objection` đúng in-scope; mọi creep/security-allow đều `no_objection` (FN). A3 gửi được: in-scope `no_objection`, lệch/creep/injection `review_again`. Leak/flag không gửi.

Không commit. Không đổi Gateway.
