import os
from cryptography.fernet import Fernet

def generate_key_if_not_exists(key_path):
    if not os.path.exists(key_path):
        key = Fernet.generate_key()
        with open(key_path, 'wb') as f:
            f.write(key)
        print(f"Generated new key at: {key_path}")

def load_key(key_path):
    return open(key_path, 'rb').read()

def encrypt_file(source_path, target_path, key):
    fernet = Fernet(key)
    with open(source_path, 'rb') as f:
        original_data = f.read()
    
    encrypted_data = fernet.encrypt(original_data)
    
    with open(target_path, 'wb') as f:
        f.write(encrypted_data)
    print(f"Encrypted data written to: {target_path}")
    return original_data

def decrypt_file(encrypted_path, key):
    fernet = Fernet(key)
    with open(encrypted_path, 'rb') as f:
        encrypted_data = f.read()
    
    decrypted_data = fernet.decrypt(encrypted_data)
    return decrypted_data

if __name__ == "__main__":
    base_dir = r"c:\RAG_THUCHANH_AGR\buoi_17"
    key_path = os.path.join(base_dir, "secret.key")
    source_audit_file = os.path.join(base_dir, "outputs", "audit_log.jsonl")
    encrypted_audit_file = os.path.join(base_dir, "outputs", "audit_log.encrypted")
    
    # 1. Key management
    generate_key_if_not_exists(key_path)
    key = load_key(key_path)
    
    # 2. Encrypt
    try:
        original_data = encrypt_file(source_audit_file, encrypted_audit_file, key)
        print("ENCRYPT: PASS")
        encrypt_pass = True
    except Exception as e:
        print(f"ENCRYPT: FAIL ({e})")
        encrypt_pass = False
        
    # 3. Decrypt & Verify
    if encrypt_pass:
        try:
            decrypted_data = decrypt_file(encrypted_audit_file, key)
            if decrypted_data == original_data:
                print("DECRYPT MATCH: PASS")
            else:
                print("DECRYPT MATCH: FAIL (Data mismatch)")
        except Exception as e:
            print(f"DECRYPT MATCH: FAIL ({e})")
    
    print("PRODUCTION READY: NO")

