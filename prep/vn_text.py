"""Repair Vietnamese OCR output where two syllables were glued together."""

import re
import unicodedata

_VOWELS = (
    "aàáảãạăằắẳẵặâầấẩẫậeèéẻẽẹêềếểễệiìíỉĩị"
    "oòóỏõọôồốổỗộơờớởỡợuùúủũụưừứửữựyỳýỷỹỵ"
)
_MARKED = re.compile(
    "[%s]" % "".join(c for c in _VOWELS if unicodedata.normalize("NFD", c) != c) + "|đ",
    re.IGNORECASE,
)
_ONSETS = sorted(
    "b c ch d đ g gh gi h k kh l m n ng ngh nh p ph q r s t th tr v x".split(),
    key=len,
    reverse=True,
)
_CODAS = {"", "c", "ch", "m", "n", "ng", "nh", "p", "t"}
# vowel group, consonants, then another vowel: impossible inside one syllable
_BOUNDARY = re.compile(
    rf"(?<=[{_VOWELS}])([^\W\d_{_VOWELS}]+)(?=[{_VOWELS}])", re.IGNORECASE
)
_WORD = re.compile(r"[^\W\d_]+")


def _split_word(word: str) -> str:
    # Only touch words that are clearly Vietnamese, so English terms survive.
    if not _MARKED.search(word):
        return word

    def cut(match: re.Match) -> str:
        cluster = match.group(1)
        low = cluster.lower()
        for onset in _ONSETS:
            if low.endswith(onset) and low[: -len(onset)] in _CODAS:
                i = len(cluster) - len(onset)
                return cluster[:i] + " " + cluster[i:]
        return cluster

    return _BOUNDARY.sub(cut, word)


def repair(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    return _WORD.sub(lambda m: _split_word(m.group(0)), text)


if __name__ == "__main__":
    cases = {
        "sởkỹthuật": "sở kỹ thuật",
        "hệthống": "hệ thống",
        "dữliệu": "dữ liệu",
        "chỉquan": "chỉ quan",
        "phụtrợcần": "phụ trợ cần",
        "ngữtruyền": "ngữ truyền",
        "nghiêng giải quyết người": "nghiêng giải quyết người",
        "Profibus Cyclic Redundancy Check": "Profibus Cyclic Redundancy Check",
    }
    for raw, want in cases.items():
        got = repair(raw)
        assert got == want, (raw, got, want)
    print("ok", len(cases))
