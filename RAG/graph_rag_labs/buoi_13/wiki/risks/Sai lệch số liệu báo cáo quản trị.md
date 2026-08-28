---
id: RR-010
type: RuiRo
verification_status: VERIFIED
data_origin: SYNTHETIC
---

# Sai lệch số liệu báo cáo quản trị

**Name**: Sai lệch số liệu báo cáo quản trị

**Description**: Dữ liệu nguồn không được đối chiếu

**Category**: Rui ro bao cao

**Cause**: Thay đổi dữ liệu không có kiểm soát

**Event**: Báo cáo quản trị có số liệu sai

**Impact**: Quyết định quản trị sai lệch

**Inherent_level**: Trung binh

**Residual_level**: Thap

**Owner_unit_id**: DV-FINANCE

## Kiểm soát liên quan
- [[Đối chiếu dữ liệu nguồn trước khi phát hành báo cáo]] (- Type: `MITIGATES`, Evidence: *"Dữ liệu mô phỏng: đối chiếu nguồn giảm sai lệch báo cáo"*, Status: `VERIFIED`)

## Sự kiện liên quan
- [[SK-010]] (- Type: `OBSERVED_AS`, Evidence: *"Dữ liệu mô phỏng: sự kiện sai lệch báo cáo"*, Status: `VERIFIED`)
