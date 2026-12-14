"""Check the calculator against numbers printed in the book and the sample question."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from formulas import compute, suggest, catalog
cases = [
    ("tb", {"v": "500"}, "2 µs"),
    ("ratio", {"l": "600", "eps": "", "v": "500"}, "TS/TB = 1,5"),
    ("csma_cd", {"v": "100", "l": "100"}, "100 bit"),            # book p.64
    ("eff", {"m": "8", "n": "11", "p": "1e-3"}, "0,7193"),       # book p.69: 0,72
    ("eff", {"m": "8", "n": "24", "p": "1e-3"}, "0,3254"),       # book p.69: 0,325
    ("frame", {"bits": "25", "count": "33", "v": "166.6667"}, "4,95 ms"),   # book p.211
    ("crc", {"i": "110101", "g": "1011"}, "R = 111; dãy gửi đi D = 110101111"),  # book p.74
    ("crc_check", {"d": "110101111", "g": "1011"}, "không phát hiện lỗi"),
    ("parity", {"i": "1001101"}, "Parity chẵn: p = 0 (gửi 10011010)"),  # book p.70
    ("stuff", {"i": "0111111", "n": "5"}, "01111101"),            # book p.75
    ("hd", {"k": "1"}, "HD = 2"),
    ("beb", {"i": "12"}, "1023"),
    ("mtbf", {"n": "100", "v": "1200", "r": "1e-6"}, "ngày"),
]
bad = [(i, v, want, compute(i, v)) for i, v, want in cases if want not in compute(i, v)]
assert not bad, bad
q = "Một tuyến cáp dùng Polyethylen (ε = 2,3) dài 600 m, v = 500 kbit/s. Tỷ số giữa thời gian lan truyền TS và chu kỳ bit TB bằng bao nhiêu?"
print("suggest:", suggest(q), suggest("Phần dư R của phương pháp CRC là gì?"), suggest("Khoảng cách Hamming của parity là"))
print("ok", len(cases), "cases,", len(catalog()), "formulas")
