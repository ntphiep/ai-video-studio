"""Measure one video locally: scene cuts, loudness, silences, spectrogram, contact sheet, transcript with word timing.

Usage (a downloaded video is untrusted data: run with -I and keep it in its own folder):
  python -I measure_video.py --selftest
  python -I measure_video.py <video> <out dir> [--model large-v3-turbo|small|none] [--lang vi|en]
                             [--spec <spectrogram.png>] [--sheet <contact.jpg>]
Writes <out>/<id>.json (all numbers) and <out>/<id>-transcript.txt (one line per segment, mm:ss start).
--sheet writes one 6x5 image of 30 evenly spaced frames stamped with their time, to look at a whole video at once.
Use it on your own render before delivery and on reference videos you study; compare the numbers, not impressions.
A Whisper "word" is not always one Vietnamese syllable: "140" is spoken "một trăm bốn mươi" (4) and "AWS" is spoken
"ây đắp bờ liu ét" (5). So for --lang vi, every word is first expanded with spoken() and then counted with syllables().
"""
import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252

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


def ff(args):
    # ffmpeg writes filter logs to stderr
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr


def duration(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                         capture_output=True, text=True).stdout
    return float(out.strip())


def scene_cuts(video):
    # One pass: keep frames whose scene score > 0.1, print the score, then count > 0.3 and > 0.1 from it.
    log = ff(["-i", video, "-an", "-vf", "scale=320:-2,select='gt(scene,0.1)',metadata=print", "-f", "null", "-"])
    times = re.findall(r"pts_time:([0-9.]+)", log)
    scores = re.findall(r"lavfi\.scene_score=([0-9.]+)", log)
    # A "cut" in the first 0.1 s is the first frame differing from nothing (seen at 0.03 s), not a cut.
    pairs = [(float(t), float(s)) for t, s in zip(times, scores) if float(t) >= 0.1]
    return [round(t, 2) for t, s in pairs if s > 0.3], [round(t, 2) for t, s in pairs if s > 0.1]


def loudness(video):
    log = ff(["-i", video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = log[log.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[0-9.]+) LUFS", summary)
    lra = re.search(r"LRA:\s+([0-9.]+) LU", summary)
    peak = re.search(r"Peak:\s+(-?[0-9.]+|-inf) dBFS", summary)
    return {"lufs": float(i.group(1)) if i else None, "lra": float(lra.group(1)) if lra else None,
            "true_peak_dbfs": peak.group(1) if peak else None}


def silences(video, noise, dur):
    log = ff(["-i", video, "-vn", "-af", f"silencedetect=n={noise}:d={dur}", "-f", "null", "-"])
    ends = re.findall(r"silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+)", log)
    return [(round(float(e) - float(d), 2), round(float(d), 2)) for e, d in ends]


def transcribe(video, model_name, lang):
    import numpy as np
    from faster_whisper import WhisperModel
    # Decode with ffmpeg: faster-whisper 1.2.1 passes metadata_errors= to av.open, which PyAV 19.0.2 rejects.
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    model = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    segs, info = model.transcribe(audio, language=lang, condition_on_previous_text=False, word_timestamps=True,
                                  vad_filter=True)
    lines, words = [], []
    for s in segs:
        lines.append(f"{int(s.start // 60):02d}:{s.start % 60:05.2f} {s.text.strip()}")
        words += [(float(w.start), float(w.end), w.word.strip()) for w in (s.words or []) if w.word.strip()]
    return lines, words


def speech_stats(words, dur, lang="vi"):
    if not words:
        return {}
    gaps = [(round(b[0] - a[1], 2), round(a[1], 2)) for a, b in zip(words, words[1:])]
    longest = max(gaps, default=(0, 0))
    span = words[-1][1] - words[0][0]
    r = {
        "words": len(words),
        "words_per_min_video": round(len(words) / dur * 60),
        "words_per_min_speaking_span": round(len(words) / span * 60) if span > 0 else None,
        "first_word_s": round(words[0][0], 2),
        "last_word_end_s": round(words[-1][1], 2),
        "tail_after_last_word_s": round(dur - words[-1][1], 2),
        "gaps_over_0_3s": int(sum(g > 0.3 for g, _ in gaps)),
        "gaps_over_1s": int(sum(g > 1.0 for g, _ in gaps)),
        "longest_gap_s": longest[0],
        "longest_gap_at_s": longest[1],
        "gaps_over_0_5s_at": [[at, g] for g, at in gaps if g > 0.5],
    }
    if lang == "vi":
        said = [spoken(w) for _, _, w in words]
        syl = sum(syllables(x) for x in said)
        r.update({
            "syllables": syl,
            "syllables_per_min_video": round(syl / dur * 60),
            "syllables_per_min_speaking_span": round(syl / span * 60) if span > 0 else None,
            "words_expanded": sum(bool(re.search(r"\d|[A-Z]{2}", w)) for _, _, w in words),
        })
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("out")
    p.add_argument("--model", default="large-v3-turbo")
    p.add_argument("--spec")
    p.add_argument("--lang", default="vi")
    p.add_argument("--sheet")
    a = p.parse_args()
    vid = Path(a.video)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dur = duration(str(vid))
    cuts3, cuts1 = scene_cuts(str(vid))
    shots = [b - a_ for a_, b in zip([0.0] + cuts3, cuts3 + [dur])]
    r = {
        "id": vid.stem,
        "duration_s": round(dur, 2),
        "cuts_scene_0_3": len(cuts3),
        "cuts_per_min_0_3": round(len(cuts3) / dur * 60, 1),
        "avg_shot_s_0_3": round(dur / (len(cuts3) + 1), 2),
        "longest_shot_s_0_3": round(max(shots), 2),
        "longest_shot_start_s": round(([0.0] + cuts3)[shots.index(max(shots))], 2),
        "changes_scene_0_1": len(cuts1),
        "changes_per_min_0_1": round(len(cuts1) / dur * 60, 1),
        "cut_times_0_3": cuts3,
        **loudness(str(vid)),
    }
    s40 = silences(str(vid), "-40dB", 0.3)
    s50 = silences(str(vid), "-50dB", 1.5)
    r["silences_40db_0_3s"] = len(s40)
    r["silences_40db_total_s"] = round(sum(d for _, d in s40), 2)
    r["silences_50db_1_5s"] = s50
    # Below -80 dB is digital silence: a real mic always records room tone above that.
    s80 = silences(str(vid), "-80dB", 0.2)
    r["digital_silence_80db_0_2s"] = len(s80)
    r["digital_silence_80db_total_s"] = round(sum(d for _, d in s80), 2)
    if a.sheet:
        step = max(dur / 30, 0.1)
        ff(["-y", "-i", str(vid), "-vf", f"fps=1/{step:.3f},scale=320:-1,drawtext=text='%{{pts\\:hms}}':x=4:y=4:"
            "fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=6x5", "-frames:v", "1", a.sheet])
    if a.spec:
        ff(["-y", "-i", str(vid), "-lavfi", "showspectrumpic=s=1200x300:legend=1:scale=log", a.spec])
    if a.model != "none":
        lines, words = transcribe(str(vid), a.model, a.lang)
        r["whisper_model"] = a.model
        r.update(speech_stats(words, dur, a.lang))
        (out / f"{vid.stem}-transcript.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / f"{vid.stem}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "cut_times_0_3"}, ensure_ascii=False))


def selftest():
    # Self-check of the pause math on a tiny fake word list.
    st = speech_stats([(0.0, 0.5, "a"), (0.6, 1.0, "b"), (2.5, 3.0, "c")], 6.0)
    assert st["longest_gap_s"] == 1.5 and st["gaps_over_0_3s"] == 1 and st["tail_after_last_word_s"] == 3.0
    # Self-check of the syllable count on words seen in real Vietnamese transcripts.
    assert spoken("140") == "một trăm bốn mươi" and spoken("502,") == "năm trăm lẻ hai"
    assert spoken("169") == "một trăm sáu mươi chín" and spoken("25") == "hai mươi lăm" and spoken("21") == "hai mươi mốt"
    assert spoken("2026") == "hai nghìn không trăm hai mươi sáu" and spoken("12,9") == "mười hai phẩy chín"
    assert spoken("AWS,") == "ây đắp bờ liu ét" and spoken("C02H") == "xi không hai ếch" and spoken("DP-700") == "đi pi bảy trăm"
    assert [syllables(spoken(w)) for w in ("AWS", "140", "C02H", "nghiêng", "khuya", "website", "category", "PipBak")] \
        == [5, 4, 4, 1, 1, 2, 4, 2]
    assert speech_stats([(0.0, 0.5, "140"), (0.5, 1.0, "câu")], 60.0)["syllables"] == 5
    print("measure_video selftest ok")


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main())
