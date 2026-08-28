import pandas as pd
import os
import sys

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, 'data')
output_dir = os.path.join(base_dir, 'outputs')

# Tạo thư mục outputs nếu chưa có
os.makedirs(output_dir, exist_ok=True)

# 1. Đọc các file dữ liệu gốc
try:
    df_risk = pd.read_csv(os.path.join(data_dir, 'risk_profiles_seed.csv'))
    df_control = pd.read_csv(os.path.join(data_dir, 'controls_seed.csv'))
    df_event = pd.read_csv(os.path.join(data_dir, 'risk_events_seed.csv'))
    df_rel = pd.read_csv(os.path.join(data_dir, 'relationships_seed.csv'))
except Exception as e:
    print(f"Lỗi khi đọc file: {e}")
    sys.exit(1)

# 2. & 3. Chuẩn hóa và Mapping type
# risk_profiles
df_risk['type'] = 'RuiRo'
df_risk['source_file'] = 'risk_profiles_seed.csv'

# controls
df_control['type'] = 'KiemSoat'
df_control['source_file'] = 'controls_seed.csv'
if 'description' not in df_control.columns:
    df_control['description'] = ''

# risk_events
df_event['type'] = 'SuKienRuiRo'
df_event['source_file'] = 'risk_events_seed.csv'
if 'name' not in df_event.columns:
    df_event['name'] = ''

# 4. Gộp toàn bộ entity (giữ lại các thuộc tính nghiệp vụ thông qua việc merge, pandas tự điền NaN cho cột thiếu)
df_entities = pd.concat([df_risk, df_control, df_event], ignore_index=True)

# Đảm bảo schema tối thiểu (schema core) nằm đầu tiên
min_schema = ['id', 'type', 'name', 'description', 'source_file', 'data_origin', 'verification_status']
for col in min_schema:
    if col not in df_entities.columns:
        df_entities[col] = ''

other_cols = [c for c in df_entities.columns if c not in min_schema]
df_entities = df_entities[min_schema + other_cols]

# 5. Tạo relations.csv
df_rel_out = df_rel.copy()
required_rel_cols = ['source_id', 'relationship_type', 'target_id', 'source', 'evidence_quote', 'confidence', 'verification_status', 'data_origin']
for col in required_rel_cols:
    if col not in df_rel_out.columns:
        df_rel_out[col] = ''

# Đưa các cột bắt buộc lên đầu, các cột thừa (nếu có) ra sau
df_rel_out = df_rel_out[required_rel_cols + [c for c in df_rel_out.columns if c not in required_rel_cols]]

# 6. Kiểm tra source_id và target_id có tồn tại trong entities.csv
valid_ids = set(df_entities['id'].astype(str))
orphan_source = df_rel_out[~df_rel_out['source_id'].astype(str).isin(valid_ids)]
orphan_target = df_rel_out[~df_rel_out['target_id'].astype(str).isin(valid_ids)]

# Lưu các file ra thư mục outputs
df_entities.to_csv(os.path.join(output_dir, 'entities.csv'), index=False, encoding='utf-8')
df_rel_out.to_csv(os.path.join(output_dir, 'relations.csv'), index=False, encoding='utf-8')

# In báo cáo kết quả như yêu cầu
print("--- KẾT QUẢ BUILD ENTITIES ---")
print("\nSố lượng entity theo type:")
print(df_entities['type'].value_counts().to_string())

print("\nSố lượng relation theo relationship_type:")
print(df_rel_out['relationship_type'].value_counts().to_string())

print("\n--- KIỂM TRA ORPHAN REFERENCE ---")
if len(orphan_source) > 0 or len(orphan_target) > 0:
    print(f"PHÁT HIỆN LỖI: Có {len(orphan_source)} relation chứa source_id mồ côi (không nằm trong entities).")
    print(f"PHÁT HIỆN LỖI: Có {len(orphan_target)} relation chứa target_id mồ côi (không nằm trong entities).")
else:
    print("Tuyệt vời: Không có orphan reference (Tất cả source_id và target_id đều tồn tại trong entities.csv).")
