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

## 2026-12-17

- PROP-20261217-02: adapter Jev (TypeSafe https) sau Gateway. Mock mặc định. Chọn `--provider jev` lúc chạy. Key file local, không gọi API thật trong test (máy giả).
- PROP-20261217-01: hoãn ranh giới OS của Data Governance Gateway. Giữ mock cùng tài khoản trên checkout. Không tạo Windows user, không copy ProgramData, không đổi ACL/firewall/MCP. Mở lại khi có Jev hoặc secret.

## Data Governance Gateway Mock MVP — 2026-12-09

- PROP-20261209-03 triển khai MCP stdio local, schema enum-only, duyệt CLI, quota và audit metadata cho Mock Provider. Bổ sung kiểm thử security và MCP protocol.
