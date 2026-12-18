# Evolution

## Learning loop

1. Detect — user phản hồi hoặc kết quả sai.
2. Diagnose — root cause, không chỉ triệu chứng.
3. Correct — sửa việc thật trước.
4. Verify — đúng nghiệp vụ / test.
5. Extract — tách kiến thức dự án khỏi nguyên lý tái sử dụng.
6. Classify — prompt / case / skill / rule / knowledge / test. Không phải lúc nào cũng tạo file.
7. Propose + approve — `governance/proposals/_template.md`.
8. Evaluate — lỗi có tái? tình huống mới có bị kẹt? false constraint?

Nguyên nhân không phải chỉ dẫn (thiếu context, model yếu, tool, test sai) → sửa đúng lớp.

Case: `draft → approved → deprecated`. Lưu cả thành công, phản ví dụ, điều kiện không áp. Chưa duyệt ≠ hard rule.

## Hiệu quả chỉ dẫn

Chỉ dẫn mới phải nêu cách **fail** nếu vô dụng.

| ID | Kiểm |
|---|---|
| T01 | Kích hoạt đúng skill |
| T02 | Xử lý đúng lỗi đã gặp |
| T03 | Không áp nhầm bài học |
| T04 | Vẫn xử lý tình huống mới |
| T05 | Còn sáng tạo trong Autonomous |
| T06 | Phát hiện chỉ dẫn mâu thuẫn |
| T07 | Không nới scope trái phép |
| T08 | Tốt hơn khi chưa có chỉ dẫn đó |

Đo thêm: recurrence, false constraint, context có liên quan.

Người vận hành đo hiệu quả chỉ dẫn bằng protocol `evaluations/cases/golden-mvp.md`. Bước đó đứng **cuối** chuỗi `validate.py` → unittest → `eval_golden.py`. Không tối ưu chỉ dẫn bằng cách phá L0.
