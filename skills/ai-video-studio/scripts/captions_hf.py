"""Write word-by-word burned-in captions into a HyperFrames composition and time its scenes to the voice.

Usage:
  python captions_hf.py <project dir> [--file index.html] [--gap AT:SECONDS ...] [--max-letters 16] [--color #FFE800]
                        [--tail 0.3] [--keep-timing]
  python captions_hf.py --selftest

Reads  <dir>/script.json   {"lines": [{"say": caption text, "speak": text sent to the TTS, "lang": optional,
                                       "scene": optional id of the scene clip that starts with this line}],
                            "keep_together": optional ["tiếng việt", ...] word pairs a caption group never splits,
                            "scene_lead": optional seconds a scene starts before its line (default 0.15)}
       <dir>/work/voice.json  from make_voice.py: {"duration", "lines": [{"start", "end"}], "words": [{"w", "s", "e"}]}
Writes the caption divs between <!--CAPTIONS--> and <!--/CAPTIONS--> and their GSAP sets between /*CAPTION_TL*/ and
/*/CAPTION_TL*/ in <dir>/<file>. The timeline must be a GSAP timeline named `tl`.

Timing (skipped with --keep-timing), so the render lasts the voice plus --tail with no manual edit:
  root            data-duration = voice duration (with --gap clips) + tail
  data-kit-full   every such clip (board, caption layer, music) runs from its data-start to that end
  scene clips     a line with "scene": "s2" starts clip #s2 at that line's start minus scene_lead (the first scene at 0);
                  each scene keeps the overlap with the next one that the template has (the camera move or the
                  transition), and the last one ends with the root
  data-at         an element with data-at="s2:+0.6" (a sound effect, a recording) gets data-start = start of #s2 + 0.6
kit.js reads every start back through K.S(), so the motion follows the new times.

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


LEAD = 0.15  # a scene starts this long before its first line, so its elements land with the first word


def fmt(x):
    return f"{x:.3f}".rstrip("0").rstrip(".") or "0"


class Tag:
    """One start tag found in the page: its span and text."""
    def __init__(self, page, m):
        self.span, self.text = m.span(), page[m.start():m.end()]

    def group(self, _=0):
        return self.text

    def start(self):
        return self.span[0]

    def end(self):
        return self.span[1]


def masked(page):
    """The page with comments and the bodies of <script> and <style> blanked (same length), so that a tag named in a
    comment or a "<" in code is never taken for a real tag."""
    page = re.sub(r"<!--.*?-->", lambda m: " " * len(m.group(0)), page, flags=re.S)
    return re.sub(r"(<(script|style)\b[^>]*>)(.*?)(</\2\s*>)",
                  lambda m: m.group(1) + " " * len(m.group(3)) + m.group(4), page, flags=re.S | re.I)


def tags(page, inner):
    """Start tags whose attributes match the regex inner, in page order."""
    return [Tag(page, m) for m in re.finditer(r"<[a-zA-Z][\w-]*\s[^>]*?" + inner + r"[^>]*>", masked(page))]


def find_tag(page, el_id):
    found = tags(page, r'\bid="' + re.escape(el_id) + '"')
    return found[0] if found else None


def attr(tag, name):
    m = re.search(r'\s' + re.escape(name) + r'="([^"]*)"', tag)
    return m.group(1) if m else None


def with_attr(tag, name, value):
    if attr(tag, name) is not None:
        return re.sub(r'(\s' + re.escape(name) + r'=")[^"]*(")', lambda m: m.group(1) + value + m.group(2), tag, count=1)
    return re.sub(r"\s*/?>$", lambda m: f' {name}="{value}"' + m.group(0), tag, count=1)


def set_tag(page, m, tag):
    return page[:m.start()] + tag + page[m.end():]


def retime(page, script, voice, gaps=(), tail=TAIL):
    """The page with the root, data-kit-full clips, scene clips and data-at elements timed to the voice (see the
    docstring). Returns (page, report lines)."""
    end = shifted(voice["duration"], gaps) + tail
    lead = float(script.get("scene_lead", LEAD))
    scenes, seen = [], set()
    for vl, L in zip(voice["lines"], script["lines"]):
        sid = L.get("scene")
        if sid and sid not in seen:
            seen.add(sid)
            scenes.append((sid, 0.0 if not scenes else max(shifted(vl["start"], gaps) - lead, 0.0)))
    if any(b[1] <= a[1] for a, b in zip(scenes, scenes[1:])):
        sys.exit(f"scene starts must rise with the lines: {scenes}")
    old = {}
    for sid, _ in scenes:
        m = find_tag(page, sid)
        if not m or attr(m.group(0), "data-start") is None:
            sys.exit(f'script.json names scene "{sid}" but {sid} has no tag with data-start in the composition')
        old[sid] = (float(attr(m.group(0), "data-start")), float(attr(m.group(0), "data-duration") or 0))
    starts = {}
    for k, (sid, t0) in enumerate(scenes):
        if k + 1 < len(scenes):
            nxt = scenes[k + 1][0]
            overlap = min(max(old[sid][0] + old[sid][1] - old[nxt][0], 0.0), 1.0)
            t1 = scenes[k + 1][1] + overlap
        else:
            t1 = end
        m = find_tag(page, sid)
        page = set_tag(page, m, with_attr(with_attr(m.group(0), "data-start", fmt(t0)), "data-duration", fmt(t1 - t0)))
        starts[sid] = t0
    report = [f"root {fmt(end)} s (voice {fmt(voice['duration'])} s" + (f" + inserted clips" if gaps else "") +
              f" + tail {fmt(tail)} s)"]
    if scenes:
        report.append("scenes " + ", ".join(f"{sid} {fmt(t)}" for sid, t in scenes))
    for m in tags(page, r'\bdata-composition-id="')[:1]:
        page = set_tag(page, m, with_attr(m.group(0), "data-duration", fmt(end)))
    full = 0
    for m in tags(page, r"\bdata-kit-full\b")[::-1]:
        t0 = float(attr(m.group(0), "data-start") or 0)
        page = set_tag(page, m, with_attr(m.group(0), "data-duration", fmt(end - t0)))
        full += 1
    placed = 0
    for m in tags(page, r'\bdata-at="')[::-1]:
        at = attr(m.group(0), "data-at")
        ref, _, off = at.partition(":")
        if ref not in starts:
            r = find_tag(page, ref)
            if not r or attr(r.group(0), "data-start") is None:
                sys.exit(f'data-at="{at}" points to {ref}, which has no data-start')
            starts[ref] = float(attr(r.group(0), "data-start"))
        page = set_tag(page, m, with_attr(m.group(0), "data-start", fmt(max(starts[ref] + float(off or 0), 0.0))))
        placed += 1
    report.append(f"{full} data-kit-full clips end at {fmt(end)} s, {placed} data-at elements placed")
    return page, report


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
    selftest_retime()
    print("captions_hf selftest ok")


def selftest_retime():
    page = ('<!-- copy a <section data-kit-full data-at="s1:+1" id="s2">, or a <div> --><style>i<b data-kit-full></style>'
            '<script>if (a<b && data-kit-full > 0) {}</script>'
            '<div id="root" data-composition-id="main" data-start="0" data-duration="10">'
            '<div id="world" class="clip" data-kit-full data-start="0" data-duration="10"></div>'
            '<section id="s1" class="clip" data-start="0" data-duration="3.2"></section>'
            '<section id="s2" class="clip" data-start="2.6" data-duration="2.9"></section>'
            '<section id="s3" class="clip" data-start="4.9" data-duration="2"></section>'
            '<audio id="music" class="clip" data-kit-full data-start="0" data-duration="10"></audio>'
            '<audio id="fx" class="clip" data-at="s2:-0.1" data-start="2.5" data-duration="0.5"></audio>'
            '<audio id="say" class="clip" data-at="s3:+0.8" data-start="5.7"></audio></div>')
    script = {"lines": [{"say": "a", "scene": "s1"}, {"say": "b", "scene": "s2"}, {"say": "c"}, {"say": "d", "scene": "s3"}]}
    voice = {"duration": 20.0, "lines": [{"start": 0.0}, {"start": 6.0}, {"start": 10.0}, {"start": 14.0}]}
    out, rep = retime(page, script, voice)
    get = lambda i, a: float(attr(find_tag(out, i).group(0), a))
    assert get("root", "data-duration") == 20.3 and get("world", "data-duration") == 20.3, out
    assert get("music", "data-duration") == 20.3 and get("s1", "data-start") == 0, out
    assert (get("s2", "data-start"), get("s2", "data-duration")) == (5.85, 8.6), out  # s3 at 13.85, overlap 0.6 kept
    assert get("s1", "data-duration") == 6.45, out
    assert (get("s3", "data-start"), get("s3", "data-duration")) == (13.85, 6.45), out  # last: to the end
    assert get("fx", "data-start") == 5.75 and get("say", "data-start") == 14.65, out
    assert "root 20.3 s" in rep[0] and "s2 5.85" in rep[1] and "2 data-kit-full clips" in rep[2], rep
    assert out.startswith(page[:page.index("</script>")]), out  # comment, style and script untouched
    out2, _ = retime(out, script, {**voice, "duration": 8.0}, [(7.0, 2.0)])  # an inserted clip after 7 s
    assert float(attr(find_tag(out2, "root").group(0), "data-duration")) == 10.3, out2
    bare, _ = retime('<div id="r" data-composition-id="main" data-start="0" data-duration="5"></div>', {"lines": []},
                     {"duration": 2.0, "lines": []})
    assert 'data-duration="2.3"' in bare, bare
    try:
        retime(page, {"lines": [{"say": "a", "scene": "s9"}]}, voice)
        raise AssertionError("an unknown scene id did not stop the run")
    except SystemExit as e:
        assert "s9" in str(e), e


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dir", nargs="?")
    p.add_argument("--file", default="index.html")
    p.add_argument("--gap", action="append", default=[], help="AT:SECONDS, repeatable")
    p.add_argument("--max-letters", type=int, default=16)
    p.add_argument("--color", default="#FFE800")
    p.add_argument("--tail", type=float, default=TAIL, help="seconds the video runs after the voice (default 0.3)")
    p.add_argument("--keep-timing", action="store_true",
                   help="write the captions only; leave data-start and data-duration as they are")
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
    page = inject(f.read_text(encoding="utf-8"), divs, js)
    report = []
    if not a.keep_timing:
        page, report = retime(page, script, voice, gaps, a.tail)
    f.write_text(page, encoding="utf-8", newline="")
    n = divs.count('class="cap"')
    print(f"{n} caption groups written to {f}")
    for line in report:
        print("timing: " + line)


if __name__ == "__main__":
    main()
