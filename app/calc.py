"""Exact answers for the textbook's formula questions (CRC, parity, bit time, propagation delay).

The model only has to pick the question type; arithmetic is done here. Returns None whenever it
is not sure, and the normal RAG path takes over.
"""

import math
import re

C = 3e8  # m/s, speed of light as used in the book
_NUM = r"(\d+(?:[.,]\d+)?)"


def _num(text: str) -> float:
    return float(text.replace(",", "."))


def _the_only(matches: list[str]) -> str | None:
    return matches[0] if len(matches) == 1 else None


# -- CRC ---------------------------------------------------------------------

def crc_remainder(info: str, generator: str) -> str:
    n = len(generator) - 1
    bits = [int(b) for b in info + "0" * n]
    gen = [int(b) for b in generator]
    for i in range(len(info)):
        if bits[i]:
            for j, g in enumerate(gen):
                bits[i + j] ^= g
    return "".join(map(str, bits[-n:]))


def solve_crc(question: str, options: dict[str, str]) -> str | None:
    if "crc" not in question.lower():
        return None
    gen = re.search(r"\bG\s*=\s*([01]{3,})", question)
    info = re.search(r"\bI\s*=\s*([01]{2,})", question)
    if not (gen and info):
        return None
    asks_remainder = re.search(r"(?i)phần dư|\bR\b|checksum|kiểm", question)
    if not asks_remainder:
        return None
    remainder = crc_remainder(info.group(1), gen.group(1))
    hits = [k for k, v in options.items() if re.sub(r"\D", "", v) == remainder]
    return _the_only(hits)


# -- parity ------------------------------------------------------------------

def solve_parity(question: str, options: dict[str, str]) -> str | None:
    if not re.search(r"(?i)parity|chẵn lẻ", question):
        return None
    word = re.search(r"([01]{5,})", question)
    if not word:
        return None
    ones = word.group(1).count("1")
    odd = bool(re.search(r"(?i)parity lẻ|bit lẻ|lẻ\b", question)) and not re.search(
        r"(?i)parity chẵn", question
    )
    p = (1 - ones % 2) if odd else ones % 2
    hits = [k for k, v in options.items() if re.fullmatch(rf"\s*p\s*=\s*{p}\s*", v)]
    if hits:
        return _the_only(hits)
    # options that are full bit strings: the word followed by p
    target = word.group(1) + str(p)
    hits = [k for k, v in options.items() if re.sub(r"\D", "", v) == target]
    return _the_only(hits)


# -- bit time and propagation delay -------------------------------------------

def _rate(text: str) -> float | None:
    m = re.search(_NUM + r"\s*([kKMG]?)\s*(?:bit/s|bps|Bd|baud)", text)
    if not m:
        return None
    scale = {"": 1, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}[m.group(2)]
    return _num(m.group(1)) * scale


def _length(text: str) -> float | None:
    m = re.search(_NUM + r"\s*(km|m)\b", text)
    if not m:
        return None
    return _num(m.group(1)) * (1000 if m.group(2) == "km" else 1)


def _seconds(text: str) -> list[float]:
    out = []
    for m in re.finditer(_NUM + r"\s*(µs|μs|us|ms|ns|s)\b", text):
        scale = {"µs": 1e-6, "μs": 1e-6, "us": 1e-6, "ms": 1e-3, "ns": 1e-9, "s": 1.0}[m.group(2)]
        out.append(_num(m.group(1)) * scale)
    return out


def _closest(value: float, options: dict[str, list[float]], tol: float = 0.03) -> str | None:
    hits = []
    for key, candidates in options.items():
        if any(abs(c - value) <= tol * abs(value) for c in candidates):
            hits.append(key)
    return _the_only(hits)


def solve_timing(question: str, options: dict[str, str]) -> str | None:
    q = question
    rate, length = _rate(q), _length(q)
    eps = re.search(r"[εe]\s*=\s*" + _NUM, q)
    ts = None
    if length is not None:
        if eps:
            ts = length * math.sqrt(_num(eps.group(1))) / C
        else:
            ts = length / 2e8  # the book's rule of thumb (k = 0.67)
    tb = 1 / rate if rate else None
    low = q.lower()
    wants_ratio = re.search(r"(?i)tỷ số|tỉ số|ts\s*/\s*tb", q)
    if wants_ratio and ts and tb:
        value = ts / tb
        numeric = {}
        for key, text in options.items():
            lead = re.match(r"\s*" + _NUM, text)
            numeric[key] = [_num(lead.group(1))] if lead else []
        return _closest(value, numeric)
    target = None
    if re.search(r"(?i)thời gian bit|chu kỳ bit|\btb\b", q) and "lan truyền" not in low and tb:
        target = tb
    elif re.search(r"(?i)lan truyền|\bts\b", q) and ts and "tỷ số" not in low:
        target = ts
    if target is None:
        return None
    return _closest(target, {k: _seconds(v) for k, v in options.items()})


def solve(question: str, options: dict[str, str]) -> tuple[str, str] | None:
    for name, fn in (("crc", solve_crc), ("parity", solve_parity), ("timing", solve_timing)):
        try:
            letter = fn(question, options)
        except (ValueError, ZeroDivisionError):
            letter = None
        if letter:
            return letter, name
    return None
