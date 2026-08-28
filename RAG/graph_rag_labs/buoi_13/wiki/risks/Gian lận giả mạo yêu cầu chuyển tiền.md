---
id: RR-006
type: RuiRo
verification_status: VERIFIED
data_origin: SYNTHETIC
---

# Gian lận giả mạo yêu cầu chuyển tiền

**Name**: Gian lận giả mạo yêu cầu chuyển tiền

**Description**: Nhận diện và xác thực yêu cầu chưa đủ mạnh

**Category**: Rui ro gian lan

**Cause**: Nhân viên không xác minh kênh liên lạc

**Event**: Yêu cầu chuyển tiền giả mạo được xử lý

**Impact**: Tổn thất tài chính

**Inherent_level**: Cao

**Residual_level**: Trung binh

**Owner_unit_id**: DV-OPS

## Kiểm soát liên quan
- [[Xác thực hai kênh với lệnh chuyển tiền ngoại lệ]] (- Type: `MITIGATES`, Evidence: *"Dữ liệu mô phỏng: xác thực hai kênh giảm gian lận chuyển tiền"*, Status: `VERIFIED`)

## Sự kiện liên quan
- [[SK-006]] (- Type: `OBSERVED_AS`, Evidence: *"Dữ liệu mô phỏng: sự kiện giả mạo chuyển tiền"*, Status: `VERIFIED`)
