# Classification

| Thông tin | Kind | Strength mặc định |
|---|---|---|
| Không chấp nhận / bất biến | constitution / rule | L0–L1 |
| Giới hạn bắt buộc đúng scope | rule | L1 |
| Thường ưu tiên, được lệch nếu có lý do | preference | L2–L3 |
| Cách làm việc lặp lại | skill | L1–L2 |
| Lỗi / thành công có điều kiện | case | L4 |
| Sự thật hệ thống, schema, contract dự án | knowledge | L4 |
| Việc lần này | prompt | — |
| Cần máy kiểm | test / script | — |

Không biến sở thích thành luật. Không biến một lỗi thành chân lý mọi dự án.

## Tạo / cập nhật / hợp nhất / loại bỏ

1. Phân loại bảng trên.
2. Tra `id` / path / overlap trong registry.
3. **Reuse** nếu đã đủ.
4. **Update** nếu cùng id, sai diễn đạt hoặc thiếu điều kiện.
5. **Merge** nếu trùng trách nhiệm — giữ một, `deprecated` cái còn lại.
6. **Create** chỉ khi không có chỗ chứa.
7. **Retire** khi gây false constraint, trùng, hoặc không còn evidence — `deprecated`, chưa xóa.

Rule: hàng rào, ngắn, một concern, có scope + strength.  
Skill: khi nào chạy, bước làm, cấm, tham chiếu. Không nhồi luật nền.  
Case: symptom, expected/actual, root cause, bài học nguyên lý, anti-example.  
Knowledge: sự thật, không phải lệnh.

Nếu AI mắc lỗi vì không nạp/không đọc chỉ dẫn cũ: sửa kích hoạt hoặc diễn đạt, không thêm file song song.
