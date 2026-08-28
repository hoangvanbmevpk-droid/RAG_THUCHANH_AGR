---
id: RR-008
type: RuiRo
verification_status: VERIFIED
data_origin: SYNTHETIC
---

# Định giá tài sản bảo đảm không chính xác

**Name**: Định giá tài sản bảo đảm không chính xác

**Description**: Dữ liệu định giá không độc lập hoặc hết hạn

**Category**: Rui ro tin dung

**Cause**: Thiếu rà soát lại giá trị tài sản

**Event**: Tài sản bảo đảm được định giá cao hơn thực tế

**Impact**: Tăng tổn thất khi xử lý nợ

**Inherent_level**: Cao

**Residual_level**: Trung binh

**Owner_unit_id**: DV-CREDIT

## Kiểm soát liên quan
- [[Rà soát độc lập định giá tài sản bảo đảm]] (- Type: `MITIGATES`, Evidence: *"Dữ liệu mô phỏng: rà soát độc lập giảm sai định giá"*, Status: `VERIFIED`)

## Sự kiện liên quan
- [[SK-008]] (- Type: `OBSERVED_AS`, Evidence: *"Dữ liệu mô phỏng: sự kiện sai định giá tài sản"*, Status: `VERIFIED`)
