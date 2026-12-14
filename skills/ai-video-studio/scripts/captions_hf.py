"""Write word-by-word burned-in captions into a HyperFrames composition.

Usage:
  python captions_hf.py <project dir> [--file index.html] [--gap AT:SECONDS ...] [--max-letters 16] [--color #FFE800]
  python captions_hf.py --selftest

Reads  <dir>/script.json   {"lines": [{"say": caption text, "speak": text sent to the TTS, "lang": optional}],
                            "keep_together": optional ["tiếng việt", ...] word pairs a caption group never splits}
       <dir>/work/voice.json  from make_voice.py: {"duration", "lines": [{"start", "end"}], "words": [{"w", "s", "e"}]}
Writes the caption divs between <!--CAPTIONS--> and <!--/CAPTIONS--> and their GSAP sets between /*CAPTION_TL*/ and
/*/CAPTION_TL*/ in <dir>/<file>. The timeline must be a GSAP timeline named `tl`.

A line with "lang" is a native-speaker clip: it gets no caption (the scene shows the word on its own card).
--gap 56.75:1.3 shifts every caption at or after 56.75 s of the voice by 1.3 s, for a clip played between voice parts.
Each group is one .cap div; the spoken word takes --color, and the group hides at its end, so no caption goes stale.
"""
import argparse, difflib, html, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
TAIL = 0.3  # the video keeps running this long after the last word
# Generic Vietnamese word pairs that read as one unit; a project adds its own in script.json "keep_together".
KEEP_TOGETHER = ("tiếng việt|tiếng anh|người dùng|không phải|vì sao|như vậy|thế kỷ|chữ cái|từ điển|ngày xưa|"
                 "đầu tiên|giải thích|ở đây|cùng lúc|ít nhất|ngược lại|tây ban|ban nha|la tinh")


def norm(s):
    return re.sub(r"[^\w]", "", s.lower())


def word_times(line, speak, words):
    """Start time of each caption word of one line, from the Whisper words heard inside that line.
    Caption and TTS text differ (502 / năm trăm lẻ hai), so caption words map to TTS tokens by diff, TTS syllables
    map to Whisper syllables by diff, and unmatched syllables are interpolated inside the line."""
    say, tok = line["say"].split(), speak.split()
    syl = [(ti, s) for ti, t in enumerate(tok) for s in re.split(r"[-\s]+", t) if norm(s)]
    heard = []
    for w in words:
        if line["start"] - 0.2 <= w["s"] <= line["end"] + 0.05:  # Whisper often puts a word ~0.15 s early
            parts = [p for p in re.split(r"[-\s]+", w["w"]) if norm(p)] or [w["w"]]
            step = (w["e"] - w["s"]) / len(parts)
            heard += [(norm(p), w["s"] + i * step) for i, p in enumerate(parts)]
    st = [None] * len(syl)
    sm = difflib.SequenceMatcher(None, [norm(s) for _, s in syl], [h[0] for h in heard], autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == "equal":
            for i in range(a0, a1):
                st[i] = heard[b0 + i - a0][1]
        elif tag == "replace":  # 4 syllables "năm trăm lẻ hai" heard as "502": spread them over its span
            hs, he = heard[b0][1], heard[b1][1] if b1 < len(heard) else line["end"]
            for i in range(a0, a1):
                st[i] = hs + (he - hs) * (i - a0) / (a1 - a0)
    pts = [(-1, line["start"])] + [(i, t) for i, t in enumerate(st) if t is not None] + [(len(st), line["end"])]
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
        for i in range(i0 + 1, i1):
            st[i] = t0 + (t1 - t0) * (i - i0) / (i1 - i0)
    for i in range(1, len(st)):
        st[i] = max(st[i], st[i - 1])
    tok_t = {}
    for (ti, _), t in zip(syl, st):
        tok_t.setdefault(ti, t)
    out = [None] * len(say)
    sm = difflib.SequenceMatcher(None, [norm(x) for x in say], [norm(x) for x in tok], autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        for i in range(a0, a1):
            j = b0 + (i - a0) * max(b1 - b0, 1) // max(a1 - a0, 1)
            out[i] = tok_t.get(min(j, len(tok) - 1), line["start"])
    out[0] = line["start"]  # Whisper often puts a first word early; the line start comes from make_voice.py
    for i in range(1, len(out)):  # a token of only punctuation (–, &) maps nowhere: keep times in order
        out[i] = max(out[i], out[i - 1])
    return out


def chunks(say, keep, max_letters):
    """Split one caption line into groups of 2 or 3 words (1 only when nothing else fits), never inside a keep pair,
    at most max_letters letters, fewest groups, punctuation at a group end where it can be."""
    n, key = len(say), [norm(w) for w in say]
    best = {n: (0, [])}
    for i in range(n - 1, -1, -1):
        cands = []
        for k in (1, 2, 3):
            j = i + k
            if j > n or j not in best or (k > 1 and len(" ".join(say[i:j])) > max_letters):
                continue
            if j < n and (key[j - 1], key[j]) in keep:
                continue
            inner_punct = sum(w[-1] in ",.:?!" for w in say[i:j - 1])
            cost, rest = best[j]
            lone = 40 if k == 1 and n > 1 else 0
            cands.append((cost + 10 + 15 * inner_punct + lone, [list(range(i, j))] + rest))
        if cands:
            best[i] = min(cands, key=lambda c: c[0])
    if 0 not in best:
        raise ValueError(f"cannot split caption line (a keep_together entry longer than --max-letters?): {' '.join(say)}")
    return best[0][1]


def timeline(script, voice, max_letters=16):
    keep = set()
    for c in (KEEP_TOGETHER + "|" + "|".join(script.get("keep_together", []))).split("|"):
        ws = [norm(w) for w in c.split()]
        keep |= set(zip(ws, ws[1:]))  # "tây ban nha" keeps both pairs together
    caps = []
    for li, (line, src) in enumerate(zip(voice["lines"], script["lines"])):
        if src.get("lang"):
            continue
        say, st = src["say"].split(), word_times({**line, "say": src["say"]}, src["speak"], voice["words"])
        nxt = voice["lines"][li + 1]["start"] if li + 1 < len(voice["lines"]) else voice["duration"] + TAIL
        groups = chunks(say, keep, max_letters)
        for ci, ch in enumerate(groups):
            t0 = 0.0 if (li, ci) == (0, 0) else st[ch[0]]  # the hook caption is on the very first frame
            t1 = st[groups[ci + 1][0]] if ci + 1 < len(groups) else nxt
            caps.append({"t0": t0, "t1": t1, "words": [{"text": say[i], "t": t0 if k == 0 else st[i],
                                                         "t1": st[ch[k + 1]] if k + 1 < len(ch) else t1}
                                                        for k, i in enumerate(ch)]})
    return caps


def shifted(t, gaps):
    return t + sum(sec for at, sec in gaps if t >= at)


def build(caps, gaps=(), color="#FFE800"):
    divs, js = [], []
    for i, c in enumerate(caps):
        t0, t1 = shifted(c["t0"], gaps), shifted(c["t1"], gaps)
        for at, _ in gaps:
            if c["t0"] < at <= c["t1"]:  # the group before an inserted clip ends with the voice, not over the clip
                t1 = shifted(at, [g for g in gaps if g[0] < at]) + 0.15
        spans = " ".join(f'<span id="w{i}-{k}">{html.escape(w["text"])}</span>' for k, w in enumerate(c["words"]))
        divs.append(f'        <div id="cap{i}" class="cap"><span class="box">{spans}</span></div>')
        js.append(f'      tl.set("#cap{i}", {{ opacity: 1 }}, {t0:.3f}); tl.set("#cap{i}", {{ opacity: 0 }}, {t1:.3f});')
        for k, w in enumerate(c["words"]):
            js.append(f'      tl.set("#w{i}-{k}", {{ color: "{color}" }}, {shifted(w["t"], gaps):.3f}); '
                      f'tl.set("#w{i}-{k}", {{ color: "" }}, {min(shifted(w["t1"], gaps), t1):.3f});')
    return "\n".join(divs), "\n".join(js)


def inject(page, divs, js):
    for a, b in (("<!--CAPTIONS-->", "<!--/CAPTIONS-->"), ("/*CAPTION_TL*/", "/*/CAPTION_TL*/")):
        if a not in page or b not in page:
            sys.exit(f"marker {a} ... {b} missing in the composition")
    page = re.sub(r"<!--CAPTIONS-->.*?<!--/CAPTIONS-->", lambda m: f"<!--CAPTIONS-->\n{divs}\n<!--/CAPTIONS-->", page, flags=re.S)
    return re.sub(r"/\*CAPTION_TL\*/.*?/\*/CAPTION_TL\*/", lambda m: f"/*CAPTION_TL*/\n{js}\n/*/CAPTION_TL*/", page, flags=re.S)


def selftest():
    script = {"lines": [{"say": "Một hai ba bốn năm.", "speak": "Một hai ba bốn năm."},
                        {"say": "año", "speak": "año", "lang": "es"}]}
    voice = {"duration": 2.0, "lines": [{"start": 0.0, "end": 1.2}, {"start": 1.5, "end": 2.0}],
             "words": [{"w": w, "s": s, "e": s + .2} for w, s in (("Một", 0), ("hai", .25), ("ba", .5), ("bốn", .75), ("năm", 1.0))]}
    caps = timeline(script, voice)
    assert caps[0]["t0"] == 0.0 and caps[-1]["t1"] == 1.5, caps  # last group holds until the native clip
    assert sum(len(c["words"]) for c in caps) == 5 and all(c["words"][0]["t"] == c["t0"] for c in caps)
    assert chunks("tiếng việt rất hay".split(), {("tiếng", "việt")}, 16) in ([[0, 1], [2, 3]],), "keep pair split"
    assert shifted(10, [(56.75, 1.3)]) == 10 and shifted(57, [(56.75, 1.3)]) == 58.3
    divs, js = build(caps, [(1.0, 0.5)])
    page = inject("<!--CAPTIONS--><!--/CAPTIONS-->/*CAPTION_TL*//*/CAPTION_TL*/", divs, js)
    assert page.count('class="cap"') == len(caps) and 'tl.set("#cap0"' in page
    two = [{"t0": 19.5, "t1": 20.5, "words": [{"text": "x", "t": 19.5, "t1": 20.5}]}]
    on, off = [float(x) for x in re.findall(r"opacity: [01] \}, ([\d.]+)", build(two, [(10, 2), (20, 1)])[1])]
    assert on == 21.5 and off == 22.15, (on, off)  # second gap: the hide time also carries the first gap
    sp = {"lines": [{"say": "Giá 502 đô.", "speak": "Giá năm trăm lẻ hai đô."}]}
    vw = {"duration": 3, "lines": [{"start": 1.0, "end": 3.0}], "words": [{"w": w, "s": s, "e": s + .2} for w, s in
          (("Giá", 1.0), ("năm", 1.4), ("trăm", 1.6), ("lẻ", 1.8), ("hai", 2.0), ("đô", 2.5))]}
    st = word_times({**vw["lines"][0], "say": sp["lines"][0]["say"]}, sp["lines"][0]["speak"], vw["words"])
    assert st == sorted(st) and st[0] == 1.0 and 1.3 < st[1] < 1.5 and st[2] >= 2.4, st  # 502 starts at "năm"
    print("captions_hf selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dir", nargs="?")
    p.add_argument("--file", default="index.html")
    p.add_argument("--gap", action="append", default=[], help="AT:SECONDS, repeatable")
    p.add_argument("--max-letters", type=int, default=16)
    p.add_argument("--color", default="#FFE800")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    d = Path(a.dir)
    script = json.loads((d / "script.json").read_text(encoding="utf-8"))
    voice = json.loads((d / "work" / "voice.json").read_text(encoding="utf-8"))
    gaps = sorted(tuple(float(x) for x in g.split(":")) for g in a.gap)
    divs, js = build(timeline(script, voice, a.max_letters), gaps, a.color)
    f = d / a.file
    f.write_text(inject(f.read_text(encoding="utf-8"), divs, js), encoding="utf-8", newline="")
    n = divs.count('class="cap"')
    print(f"{n} caption groups written to {f}")


if __name__ == "__main__":
    main()
