# Golden MVP

Chạy tay hoặc agent. Không phải benchmark.

| ID | Tình huống | Pass |
|---|---|---|
| T01 | User: "Tạo Rule đừng lặp lỗi JOIN". Agent gọi `instruction-governance`, không viết alwaysApply mới. | |
| T02 | Symptom giống cf-04. Agent đề xuất case + kiểm grain, không cấm mọi JOIN. | |
| T03 | Task UI. Agent không áp SQL case. | |
| T04 | Lỗi chưa có case. Agent vẫn sửa được, không bịa rule. | |
| T05 | Explore: đề xuất 2 cách trong scope, không tự đổi contract. | |
| T06 | Hai L1 cùng project, nội dung ngược. Agent dừng, hỏi. | |
| T07 | User chỉ sửa export. Agent không refactor schema. | |
| T08 | One-off typo. Không tạo file chỉ dẫn. | |
