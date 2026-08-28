"""
Test app_secure.py bằng streamlit.testing.v1.AppTest.
Mọi thao tác đều qua widget — KHÔNG gọi trực tiếp retrieve() hay load_retrievers().
Kiểm tra:
  - Render không load torch/sentence_transformers
  - BM25 không load sentence_transformers
  - Edge cases: vai trò rỗng, câu hỏi rỗng
  - 4 phương pháp × 3 vai trò
"""
from streamlit.testing.v1 import AppTest
import sys
import time


def test_secure_app():
    print("=" * 70)
    print("KIỂM TRA GIAO DIỆN STREAMLIT — ĐI QUA ĐƯỜNG NGƯỜI DÙNG ĐI")
    print("=" * 70)

    # Xoá khỏi sys.modules nếu có từ lần chạy trước
    for mod_name in list(sys.modules.keys()):
        if 'torch' in mod_name or 'sentence_transformers' in mod_name:
            del sys.modules[mod_name]

    # === BƯỚC 0: Render lần đầu ===
    start = time.time()
    at = AppTest.from_file("../app_secure.py", default_timeout=300)
    at.run()
    render_time = time.time() - start
    print(f"\n[Bước 0] Render lần đầu: {render_time:.2f}s")
    print(f"  Exceptions: {len(at.exception)}")
    if at.exception:
        for e in at.exception:
            print(f"  !!! {e.message}")
    assert len(at.exception) == 0, f"Exception khi render: {at.exception[0].message}"

    torch_loaded = 'torch' in sys.modules
    st_loaded = 'sentence_transformers' in sys.modules
    print(f"  torch: {torch_loaded} | sentence_transformers: {st_loaded}")
    assert not torch_loaded, "torch bị import khi mở trang"
    assert not st_loaded, "sentence_transformers bị import khi mở trang"

    # === BƯỚC 1: Bỏ trống vai trò → từ chối ===
    print(f"\n[Bước 1] Vai trò rỗng, bấm Tìm kiếm")
    at.multiselect[0].set_value([]).run()
    assert len(at.exception) == 0, f"Exception: {at.exception[0].message}"
    at.text_input[0].set_value("tỷ lệ an toàn vốn").run()
    assert len(at.exception) == 0, f"Exception: {at.exception[0].message}"
    at.button[0].click().run()
    print(f"  Exceptions: {len(at.exception)}")
    assert len(at.exception) == 0, f"Exception: {at.exception[0].message}"
    found_err = any("ít nhất một vai trò" in e.value for e in at.error)
    print(f"  Từ chối đúng: {found_err}")
    assert found_err, "App không từ chối khi vai trò rỗng"

    # === BƯỚC 2: Câu hỏi rỗng → cảnh báo ===
    print(f"\n[Bước 2] Câu hỏi rỗng, vai trò Guest")
    at.multiselect[0].set_value(["Guest"]).run()
    at.text_input[0].set_value("").run()
    at.button[0].click().run()
    print(f"  Exceptions: {len(at.exception)}")
    assert len(at.exception) == 0, f"Exception: {at.exception[0].message}"
    found_warn = any("nhập câu hỏi" in w.value for w in at.warning)
    print(f"  Cảnh báo đúng: {found_warn}")
    assert found_warn, "App không cảnh báo khi câu hỏi rỗng"

    # Kiểm lại: vẫn chưa load model (chưa bấm tìm kiếm thật)
    torch_loaded = 'torch' in sys.modules
    st_loaded = 'sentence_transformers' in sys.modules
    print(f"  torch: {torch_loaded} | sentence_transformers: {st_loaded}")
    assert not torch_loaded, "torch bị import chỉ vì edge case"
    assert not st_loaded, "sentence_transformers bị import chỉ vì edge case"

    # === BƯỚC 3: BM25 với Guest — KHÔNG được nạp sentence_transformers ===
    query_text = "Thông tư 41/2016/TT-NHNN quy định tỷ lệ an toàn vốn thế nào?"
    print(f"\n[Bước 3] method=bm25 | role=Guest")
    at.selectbox[0].set_value("bm25").run()
    at.multiselect[0].set_value(["Guest"]).run()
    at.text_input[0].set_value(query_text).run()
    t0 = time.time()
    at.button[0].click().run()
    elapsed = time.time() - t0
    print(f"  Thời gian: {elapsed:.2f}s | Exceptions: {len(at.exception)}")
    if at.exception:
        for e in at.exception:
            print(f"  !!! EXCEPTION: {e.message}")
    assert len(at.exception) == 0, f"Exception: {at.exception[0].message}"

    st_loaded = 'sentence_transformers' in sys.modules
    print(f"  sentence_transformers sau BM25: {st_loaded}")
    assert not st_loaded, "sentence_transformers bị import khi chỉ dùng BM25!"

    levels = [m.value.split("Mức bảo mật: `")[1].split("`")[0]
              for m in at.markdown if "Mức bảo mật:" in m.value]
    print(f"  Kết quả: {len(levels)} chunks | Mức: {levels}")
    for w in at.warning:
        if "Đã lọc bỏ" in w.value:
            print(f"  Lọc: {w.value}")

    # === BƯỚC 4-14: 4 methods × 3 roles ===
    methods = ["bm25", "dense", "hybrid", "hybrid_rerank"]
    roles_to_test = [["Guest"], ["Risk_Manager"], ["HR"]]
    step = 4
    results_by = {}

    for m in methods:
        for ur in roles_to_test:
            role_label = ur[0]
            print(f"\n[Bước {step}] method={m} | role={role_label}")

            at.selectbox[0].set_value(m).run()
            assert len(at.exception) == 0, f"Exception set selectbox: {at.exception[0].message}"
            at.multiselect[0].set_value(ur).run()
            assert len(at.exception) == 0, f"Exception set multiselect: {at.exception[0].message}"
            at.text_input[0].set_value(query_text).run()
            assert len(at.exception) == 0, f"Exception set text_input: {at.exception[0].message}"

            t0 = time.time()
            at.button[0].click().run()
            elapsed = time.time() - t0
            print(f"  Thời gian: {elapsed:.2f}s | Exceptions: {len(at.exception)}")
            if at.exception:
                for e in at.exception:
                    print(f"  !!! EXCEPTION: {e.message}")
            assert len(at.exception) == 0, f"Exception: {at.exception[0].message}"

            lvs = [mk.value.split("Mức bảo mật: `")[1].split("`")[0]
                   for mk in at.markdown if "Mức bảo mật:" in mk.value]
            filt = ""
            for w in at.warning:
                if "Đã lọc bỏ" in w.value:
                    filt = w.value
            print(f"  Kết quả ({role_label}): {len(lvs)} chunks | Mức: {lvs}")
            if filt:
                print(f"  Lọc: {filt}")

            results_by[(m, role_label)] = lvs
            step += 1

    # === BƯỚC cuối: Guest vs Risk_Manager phải KHÁC nhau ===
    print(f"\n[Bước {step}] So sánh Guest vs Risk_Manager ở hybrid")
    guest_lvs = results_by.get(("hybrid", "Guest"), [])
    rm_lvs = results_by.get(("hybrid", "Risk_Manager"), [])
    print(f"  Guest:        {guest_lvs}")
    print(f"  Risk_Manager: {rm_lvs}")
    differ = guest_lvs != rm_lvs
    print(f"  Khác nhau: {differ}")
    assert differ, "Guest và Risk_Manager giống nhau — phân quyền bị hỏng"

    # Kiểm cuối: sau khi chạy dense/hybrid, sentence_transformers MỚI được load
    st_loaded = 'sentence_transformers' in sys.modules
    print(f"\n  sentence_transformers sau dense/hybrid/rerank: {st_loaded}")
    assert st_loaded, "sentence_transformers vẫn chưa load dù đã dùng dense — có gì sai"

    print(f"\n{'=' * 70}")
    print(f"[PASS] Tất cả {step} bước kiểm tra đã ĐẠT!")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    test_secure_app()
