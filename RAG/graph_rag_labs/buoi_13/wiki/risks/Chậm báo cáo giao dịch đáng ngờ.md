---
id: RR-007
type: RuiRo
verification_status: VERIFIED
data_origin: SYNTHETIC
---

# Chậm báo cáo giao dịch đáng ngờ

**Name**: Chậm báo cáo giao dịch đáng ngờ

**Description**: Theo dõi cảnh báo AML không kịp thời

**Category**: Rui ro tuan thu

**Cause**: Khối lượng cảnh báo vượt năng lực xử lý

**Event**: Báo cáo giao dịch đáng ngờ nộp muộn

**Impact**: Chế tài và rủi ro pháp lý

**Inherent_level**: Cao

**Residual_level**: Trung binh

**Owner_unit_id**: DV-COMPLIANCE

## Kiểm soát liên quan
- [[Theo dõi SLA xử lý cảnh báo AML]] (- Type: `MITIGATES`, Evidence: *"Dữ liệu mô phỏng: theo dõi SLA giảm nguy cơ báo cáo muộn"*, Status: `VERIFIED`)

## Sự kiện liên quan
- [[SK-007]] (- Type: `OBSERVED_AS`, Evidence: *"Dữ liệu mô phỏng: sự kiện báo cáo AML muộn"*, Status: `VERIFIED`)
