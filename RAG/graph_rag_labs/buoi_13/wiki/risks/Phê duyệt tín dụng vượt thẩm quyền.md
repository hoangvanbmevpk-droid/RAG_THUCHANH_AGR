---
id: RR-002
type: RuiRo
verification_status: VERIFIED
data_origin: SYNTHETIC
---

# Phê duyệt tín dụng vượt thẩm quyền

**Name**: Phê duyệt tín dụng vượt thẩm quyền

**Description**: Kiểm tra hạn mức phê duyệt không hiệu lực

**Category**: Rui ro tin dung

**Cause**: Phân quyền trên hệ thống không cập nhật

**Event**: Khoản vay được phê duyệt vượt thẩm quyền

**Impact**: Tăng nợ xấu và vi phạm quy định

**Inherent_level**: Cao

**Residual_level**: Trung binh

**Owner_unit_id**: DV-CREDIT

## Kiểm soát liên quan
- [[Kiểm tra hạn mức phê duyệt trên hệ thống]] (- Type: `MITIGATES`, Evidence: *"Dữ liệu mô phỏng: kiểm tra hạn mức ngăn phê duyệt vượt thẩm quyền"*, Status: `VERIFIED`)

## Sự kiện liên quan
- [[SK-002]] (- Type: `OBSERVED_AS`, Evidence: *"Dữ liệu mô phỏng: sự kiện vượt thẩm quyền"*, Status: `VERIFIED`)
