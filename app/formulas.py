"""The textbook's formulas as a hand-operated calculator.

The team member picks a formula (keywords suggest which) and types the numbers; no model is
involved. Page numbers are the printed pages of the textbook.
"""

import math
import re
import unicodedata


def _field(key: str, label: str, default: str = "") -> dict:
    return {"key": key, "label": label, "default": default}


def _bits(text: str, name: str) -> str:
    bits = re.sub(r"\s", "", text)
    if not re.fullmatch(r"[01]+", bits):
        raise ValueError(f"{name} phải là dãy 0/1")
    return bits


def _num(text: str) -> float:
    try:
        return float(str(text).strip().replace(",", "."))
    except ValueError:
        raise ValueError("ô nhập số đang trống hoặc không phải số")


def _fmt(value: float) -> str:
    return f"{value:.4g}".replace(".", ",")


def _time(seconds: float) -> str:
    for scale, unit in ((1, "s"), (1e-3, "ms"), (1e-6, "µs"), (1e-9, "ns")):
        if seconds >= scale:
            return f"{_fmt(seconds / scale)} {unit}"
    return f"{_fmt(seconds / 1e-9)} ns"


def _delay(v: dict) -> float:
    length = _num(v["l"])
    if str(v.get("eps", "")).strip():
        return length * math.sqrt(_num(v["eps"])) / 3e8
    return length / 2e8


def bit_time(v):
    return _time(1 / (_num(v["v"]) * 1000))


def bit_rate(v):
    return f"{_fmt(_num(v['f']) * _num(v['n']) / 1000)} Mbit/s"


def delay(v):
    return _time(_delay(v))


def ratio(v):
    ts, tb = _delay(v), 1 / (_num(v["v"]) * 1000)
    return f"TS/TB = {_fmt(ts / tb)}  (TS = {_time(ts)}, TB = {_time(tb)})"


def csma_ca(v):
    ts = _delay(v)
    return f"tốc độ bit phải nhỏ hơn {_fmt(1 / (2 * ts) / 1000)} kbit/s (TS = {_time(ts)})"


def csma_cd(v):
    minimum = _num(v["v"]) * 1e6 * _num(v["l"]) / 1e8
    return f"bức điện phải dài hơn {_fmt(minimum)} bit (= {_fmt(minimum / 8)} byte)"


def frame_time(v):
    return _time(_num(v["bits"]) * _num(v.get("count") or 1) / (_num(v["v"]) * 1000))


def mtbf(v):
    seconds = _num(v["n"]) / (_num(v["v"]) * _num(v["r"]))
    return f"{_time(seconds)} = {_fmt(seconds / 86400)} ngày = {_fmt(seconds / 31536000)} năm"


def efficiency(v):
    return f"E = {_fmt(_num(v['m']) * (1 - _num(v['p'])) ** _num(v['n']) / _num(v['n']))}"


def hamming(v):
    return f"HD = {int(_num(v['k'])) + 1}"


def crc(v):
    from calc import crc_remainder

    info, gen = _bits(v["i"], "I"), _bits(v["g"], "G")
    r = crc_remainder(info, gen)
    return f"R = {r}; dãy gửi đi D = {info}{r}"


def crc_check(v):
    data, gen = _bits(v["d"], "D'"), _bits(v["g"], "G")
    bits, g = [int(b) for b in data], [int(b) for b in gen]
    for i in range(len(bits) - len(g) + 1):
        if bits[i]:
            for j, x in enumerate(g):
                bits[i + j] ^= x
    rest = "".join(map(str, bits[-(len(g) - 1):]))
    return f"phần dư {rest} -> " + ("không phát hiện lỗi" if set(rest) <= {"0"} else "CÓ LỖI")


def parity(v):
    word = _bits(v["i"], "dãy bit")
    p = word.count("1") % 2
    return f"{word.count('1')} bit 1. Parity chẵn: p = {p} (gửi {word}{p}); lẻ: p = {1 - p} (gửi {word}{1 - p})"


def stuffing(v):
    word, n = _bits(v["i"], "dãy bit"), int(_num(v["n"]))
    out, run = "", 0
    for b in word:
        out += b
        run = run + 1 if b == "1" else 0
        if run == n:
            out, run = out + "0", 0
    return f"gửi đi: {out}"


def nyquist(v):
    return f"{_fmt(2 * _num(v['h']) * math.log2(_num(v['x'])))} bit/s (H tính bằng Hz)"


def ethernet_efficiency(v):
    a = 2 * math.e * _num(v["v"]) * 1e6 * _num(v["l"]) / (_num(v.get("c") or 2e8) * _num(v["n"]))
    return f"hiệu suất tối ưu = {_fmt(1 / (1 + a))}"


def backoff(v):
    i = int(_num(v["i"]))
    if i > 16:
        return "quá 16 lần xung đột: coi là lỗi hệ thống"
    return f"số khe chờ chọn ngẫu nhiên từ 0 tới {2 ** min(i, 10) - 1}"


_CABLE = [_field("l", "Chiều dài dây l (m)"), _field("eps", "Hằng số điện môi ε (bỏ trống = l/2·10⁸)")]

# id: (name, formula, book page, keywords, fields, function)
FORMULAS = {
    "tb": ("Thời gian bit TB", "TB = 1/v", 18, "thời gian bit|chu kỳ bit|tb",
           [_field("v", "Tốc độ v (kbit/s)")], bit_time),
    "rate": ("Tốc độ bit", "v = f·n", 18, "tần số nhịp|bit truyền đi trong một nhịp|tốc độ bit",
             [_field("f", "Tần số nhịp f (kHz)"), _field("n", "Số bit mỗi nhịp n", "1")], bit_rate),
    "ts": ("Thời gian lan truyền TS", "TS = l/(k·c), k = 1/√ε", 19,
           "lan truyền|ts|hằng số điện môi|polyethylen", _CABLE, delay),
    "ratio": ("Tỷ số TS/TB", "TS/TB", 19, "tỷ số|tỉ số|ts/tb|ts và tb",
              [*_CABLE, _field("v", "Tốc độ v (kbit/s)")], ratio),
    "csma_ca": ("CSMA/CA: tốc độ tối đa", "TB > 2·TS", 66, "csma/ca|csma|tốc độ tối đa",
                _CABLE, csma_ca),
    "csma_cd": ("CSMA/CD: bức điện tối thiểu", "l·v < 100.000.000·n", 64,
                "csma/cd|chiều dài bức điện|bức điện tối thiểu|ethernet",
                [_field("v", "Tốc độ v (Mbit/s)"), _field("l", "Chiều dài l (m)")], csma_cd),
    "frame": ("Thời gian truyền bức điện / chu kỳ bus", "t = số bức điện × số bit / v", 211,
              "chu kỳ bus|thời gian truyền|bức điện|uart|as-i|as-interface",
              [_field("bits", "Số bit mỗi bức điện", "11"), _field("count", "Số bức điện", "1"),
               _field("v", "Tốc độ v (kbit/s)")], frame_time),
    "mtbf": ("Thời gian trung bình giữa hai lần lỗi", "T = n/(v·R)", 68,
             "mtbf|giữa hai lần lỗi|tỉ lệ lỗi còn lại",
             [_field("n", "Chiều dài bức điện n (bit)"), _field("v", "Tốc độ v (bit/s)"),
              _field("r", "Tỉ lệ lỗi còn lại R (vd 1e-8)")], mtbf),
    "eff": ("Hiệu suất truyền dữ liệu", "E = m(1−p)ⁿ/n", 69, "hiệu suất truyền dữ liệu|tỉ lệ bit lỗi|hiệu suất",
            [_field("m", "Số bit dữ liệu m"), _field("n", "Chiều dài bức điện n"),
             _field("p", "Tỉ lệ bit lỗi p (vd 1e-3)")], efficiency),
    "hd": ("Khoảng cách Hamming", "HD = k + 1", 69, "hamming|hd|phát hiện chắc chắn",
           [_field("k", "Số bit lỗi chắc chắn phát hiện được k")], hamming),
    "crc": ("CRC: tính phần dư", "chia modulo-2", 73, "crc|phần dư|đa thức|checksum",
            [_field("i", "Thông tin nguồn I"), _field("g", "Đa thức G (dãy bit)")], crc),
    "crc_check": ("CRC: kiểm tra bức điện nhận", "D' : G", 74, "crc|nhận được|phát hiện lỗi",
                  [_field("d", "Dãy bit nhận D'"), _field("g", "Đa thức G (dãy bit)")], crc_check),
    "parity": ("Bit chẵn lẻ", "đếm số bit 1", 70, "parity|chẵn lẻ",
               [_field("i", "Dãy bit")], parity),
    "stuff": ("Nhồi bit", "sau n bit 1 chèn một bit 0", 75, "nhồi bit|bit stuffing|can",
              [_field("i", "Dãy bit"), _field("n", "n", "5")], stuffing),
    "nyquist": ("Nyquist", "C = 2H·log₂X", 102, "nyquist|băng thông|mức trạng thái",
                [_field("h", "Băng thông H (Hz)"), _field("x", "Số mức X", "2")], nyquist),
    "ethernet": ("Hiệu suất tối ưu Ethernet", "1/(1 + 2evl/cn)", 230,
                 "hiệu suất tối ưu|ethernet|hiệu suất đường truyền",
                 [_field("v", "Tốc độ v (Mbit/s)"), _field("l", "Chiều dài l (m)"),
                  _field("n", "Chiều dài khung n (bit)"), _field("c", "c (m/s)", "2e8")],
                 ethernet_efficiency),
    "beb": ("Ethernet: số khe chờ sau xung đột", "0 … 2ⁱ−1 (tối đa 1023)", 230,
            "xung đột|khe thời gian|backoff|beb", [_field("i", "Lần xung đột thứ i")], backoff),
}


def catalog() -> list[dict]:
    return [
        {"id": key, "name": name, "formula": formula, "page": page, "fields": fields}
        for key, (name, formula, page, _, fields, _) in FORMULAS.items()
    ]


def suggest(question: str, limit: int = 3) -> list[str]:
    """Formula ids ranked by how many (and how specific) keywords the question contains."""
    text = unicodedata.normalize("NFC", question).lower()
    scores = {}
    for key, (_, _, _, keywords, _, _) in FORMULAS.items():
        score = sum(
            len(word) for word in keywords.split("|")
            if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text)
        )
        if score:
            scores[key] = score
    return sorted(scores, key=scores.get, reverse=True)[:limit]


def compute(formula_id: str, values: dict) -> str:
    if formula_id not in FORMULAS:
        raise ValueError("không có công thức này")
    try:
        return FORMULAS[formula_id][5](values)
    except (KeyError, ZeroDivisionError, OverflowError):
        raise ValueError("thiếu số liệu hoặc số liệu không hợp lệ")
