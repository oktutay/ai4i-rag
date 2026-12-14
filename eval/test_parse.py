"""The paste box must split the organisers' sample questions correctly."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from main import parse_block

q, o, k = parse_block("Câu 2. (Chọn nhiều đáp án) Hệ nào là bus trường?\nA. PROFIBUS, CAN\nB. AS-i\nC. ATM\nD. FDDI")
assert (k, len(o), o["B"], q) == ("multi", 4, "AS-i", "Hệ nào là bus trường?")
q, o, k = parse_block("Câu 9. (Đúng/sai) Mạng công nghiệp truyền bit nối tiếp.\nA. Đúng          B. Sai")
assert (k, o) == ("truefalse", {"A": "Đúng", "B": "Sai"})
q, o, k = parse_block("Thời gian bit là gì?\nA. 1/v B. v C. 2v D. v2")
assert (k, len(o)) == (None, 4)
q, o, k = parse_block("(Chọn 1 đáp án) OSI có mấy lớp?\nA) 7\nB) 4")
assert (k, o["A"]) == ("single", "7")
print("parse ok")
for block in ("Câu 60. FSK chỉ dùng cho tốc độ thấp.\nĐúng\n Sai", "(Đúng/sai) FSK chỉ dùng cho tốc độ thấp.\n○ Đúng\n○ Sai"):
    q, o, k = parse_block(block)
    assert (q, o) == ("FSK chỉ dùng cho tốc độ thấp.", {"A": "Đúng", "B": "Sai"}), (q, o)
try:
    parse_block("Câu hỏi không có đáp án\nxyz")
    raise AssertionError("phải báo lỗi")
except ValueError:
    pass
print("unlettered true/false ok")
