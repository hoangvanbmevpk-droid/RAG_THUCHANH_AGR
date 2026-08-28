---
id: RR-001
type: RuiRo
verification_status: VERIFIED
data_origin: SYNTHETIC
---

# Giao dịch chuyển tiền bị hạch toán sai

**Name**: Giao dịch chuyển tiền bị hạch toán sai

**Description**: Đối soát giao dịch cuối ngày không đầy đủ

**Category**: Rui ro van hanh

**Cause**: Thiếu đối chiếu giữa hệ thống thanh toán và sổ cái

**Event**: Giao dịch được ghi nhận sai trạng thái

**Impact**: Tổn thất tài chính và khiếu nại khách hàng

**Inherent_level**: Cao

**Residual_level**: Trung binh

**Owner_unit_id**: DV-OPS

## Kiểm soát liên quan
- [[Đối soát tự động giao dịch và sổ cái]] (- Type: `MITIGATES`, Evidence: *"Dữ liệu mô phỏng: đối soát tự động giảm nguy cơ hạch toán sai"*, Status: `VERIFIED`)

## Sự kiện liên quan
- [[SK-001]] (- Type: `OBSERVED_AS`, Evidence: *"Dữ liệu mô phỏng: sự kiện đối soát giao dịch"*, Status: `VERIFIED`)
