import json
import os
import uuid
from datetime import datetime, timezone

class AuditLogger:
    def __init__(self, log_file_path):
        self.log_file_path = log_file_path
        os.makedirs(os.path.dirname(self.log_file_path), exist_ok=True)

    def log_request(self, user_id_demo, user_role, action, query, 
                    retrieval_method, retrieved_document_ids, 
                    retrieved_chunk_ids, citation_ids, 
                    candidates_filtered_count, status):
        
        # Security: DO NOT log passwords, API keys, or secrets.
        # Ensure we only log expected fields.
        log_entry = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "request_id": str(uuid.uuid4()),
            "user_id_demo": user_id_demo,
            "user_role": user_role,
            "action": action,
            "query": query,
            "retrieval_method": retrieval_method,
            "retrieved_document_ids": retrieved_document_ids,
            "retrieved_chunk_ids": retrieved_chunk_ids,
            "citation_ids": citation_ids,
            "candidates_filtered_by_rbac": candidates_filtered_count,
            "status": status
        }
        
        with open(self.log_file_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
