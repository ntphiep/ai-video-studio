"""Vietnamese text as it is spoken: numbers in words, abbreviations letter by letter, and a syllable count.

Usage:
  python spoken_vi.py --selftest
Shared by make_voice.py (a Whisper transcript says "384.400" where the script line says "ba trăm tám mươi tư nghìn bốn
trăm": both sides go through spoken_text() before they are compared) and measure_video.py (syllables per minute).
"""
import re
import sys
import unicodedata

DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()
# English letter names as Vietnamese IT speakers say them; every one is 1 syllable except W.
LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz",
                   "ây bi xi đi i ép gi ếch ai giây cây eo em en âu pi kiu a ét ti iu vi đắp-bờ-liu ích quai dét".split()))


def number_vi(n):
    """Spoken Vietnamese for 0 <= n < 10**12."""
    if n < 10:
        return DIGITS[n]
    if n < 100:
        t, u = divmod(n, 10)
        head = "mười" if t == 1 else DIGITS[t] + " mươi"
        if u == 0:
            return head
        return head + " " + ("lăm" if u == 5 else "mốt" if u == 1 and t > 1 else "tư" if u == 4 and t > 1 else DIGITS[u])
    if n < 1000:
        h, r = divmod(n, 100)
        return DIGITS[h] + " trăm" + ("" if r == 0 else " lẻ " + DIGITS[r] if r < 10 else " " + number_vi(r))
    for base, name in ((10 ** 9, "tỷ"), (10 ** 6, "triệu"), (1000, "nghìn")):
        if n >= base:
            q, r = divmod(n, base)
            rest = "" if r == 0 else " " + number_vi(r) if r >= 100 else " không trăm " + (
                "lẻ " + DIGITS[r] if r < 10 else number_vi(r))
            return number_vi(q) + " " + name + rest
    raise ValueError(n)


def spoken(tok):
    """One Whisper word as it is spoken: numbers in Vietnamese words, abbreviations letter by letter."""
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", tok)              # 3.389 -> 3389 (Vietnamese thousands dot)
    t = re.sub(r"(?<=\d)[,.](?=\d)", " phẩy ", t).replace("%", " phần trăm ")
    t = re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", t)  # C02H -> C 02 H
    t = re.sub(r"(?<=[a-zà-ỹ])(?=[A-ZĐ])", " ", t)               # PipBak -> Pip Bak
    out = []
    for part in re.findall(r"[^\W_]+", t):
        if part.isdigit():
            out.append(" ".join(DIGITS[int(c)] for c in part) if part[0] == "0" and len(part) > 1
                       else number_vi(int(part)))
        elif part.isupper() and (len(part) > 1 or part in "BCDFGHJKLMNPQRSTVWXZ") and part.isascii():
            out.append(" ".join(LETTERS[c].replace("-", " ") for c in part.lower()))
        else:
            out.append(part)
    return " ".join(out)


def syllables(text):
    """Vietnamese syllables have exactly one vowel run; English words get one per vowel run, minus a silent final e."""
    n = 0
    for w in text.split():
        base = "".join(c for c in unicodedata.normalize("NFD", w.lower()) if not unicodedata.combining(c))
        runs = len(re.findall(r"[aeiouy]+", base))
        # ponytail: vowel-run count for English words is a heuristic (off by one on words like "fire"); fine for a rate.
        if runs > 1 and re.search(r"[^aeiouyl]e$", base):
            runs -= 1
        n += max(runs, 1)
    return n


def spoken_text(text):
    """A whole line as it is spoken, token by token (punctuation kept around the expanded tokens)."""
    return " ".join(spoken(t) if re.search(r"\d|[A-Z]{2}", t) else t for t in text.split())


def selftest():
    assert spoken("140") == "một trăm bốn mươi" and spoken("502,") == "năm trăm lẻ hai"
    assert spoken("169") == "một trăm sáu mươi chín" and spoken("25") == "hai mươi lăm" and spoken("21") == "hai mươi mốt"
    assert spoken("2026") == "hai nghìn không trăm hai mươi sáu" and spoken("12,9") == "mười hai phẩy chín"
    assert spoken("AWS,") == "ây đắp bờ liu ét" and spoken("C02H") == "xi không hai ếch" and spoken("DP-700") == "đi pi bảy trăm"
    assert spoken("384.400") == "ba trăm tám mươi tư nghìn bốn trăm"
    assert [syllables(spoken(w)) for w in ("AWS", "140", "C02H", "nghiêng", "khuya", "website", "category", "PipBak")] \
        == [5, 4, 4, 1, 1, 2, 4, 2]
    assert spoken_text("Cách 384.400 km, Apollo 11.") == "Cách ba trăm tám mươi tư nghìn bốn trăm km, Apollo mười một"
    print("spoken_vi selftest ok")


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else print(__doc__))
