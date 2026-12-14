"""Make the voice track of a video from script.json, pick the take Whisper hears best, and time every line and word.

Usage:
  python make_voice.py <project dir> [--takes 2] [--whisper large-v3-turbo]
  python make_voice.py --selftest

<dir>/script.json:
  {"engine": "gemini" | "edge" | "file", "language": "vi", "voice": "Iapetus", "model": "gemini-3.8-flash-tts" (default: TTS in config.py),
   "tempo": 1.12 (optional speed-up, pitch kept), "profile": Gemini prompt header (see references/voice.md),
   "gap": 0.45 (pause after a line, per-line engines), "lines": [{"say": caption text, "speak": text for the TTS,
   "pause": optional seconds, "voice": optional per-line voice (edge), "lang": optional, marks a native clip line}]}

Engines:
  gemini  the whole script in one call (one voice, natural flow). With GEMINI_API_KEY (or ~/.gemini_key) the script
          calls the API itself; otherwise it writes work/takes/gemini-<key>.prompt.txt and stops, and the takes are
          made elsewhere (for example Composio) and saved as work/takes/gemini-<key>-1.wav, -2.wav ...
  edge    one edge-tts call per line (free, no key; pip install edge-tts), lines joined with pauses.
  file    a human recording at work/voice-raw.wav (or .mp3/.m4a); lines are found by aligning the text.
Writes <dir>/work/voice.wav (voice only, leveled, long pauses capped) and <dir>/work/voice.json:
  {"duration", "lines": [{"say", "start", "end", "heard"}], "words": [{"w", "s", "e"}], "heard": score 0..1}
"""
import argparse, base64, difflib, hashlib, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import TTS  # default model name, one place for every script

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
FRAME = 0.01                # analysis window, seconds
FLOOR_DB = -40              # below this a frame counts as silence
MAX_GAP = 0.6               # longest pause kept inside a line
MAX_PAUSE = 1.0             # longest pause anywhere; human short-form voice rarely pauses longer
RATE = 48000
RMS_DB, PEAK_DB = -20, -3   # one speech level for every take and engine
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def np_sf():
    import numpy as np, soundfile as sf
    return np, sf


def tighten(a, sr, floor=FLOOR_DB, pad_s=0.03):
    """Trim head/tail silence and shorten pauses longer than MAX_GAP."""
    np, _ = np_sf()
    n = int(sr * FRAME)
    frames = a[: len(a) // n * n].reshape(-1, n)
    loud = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9) > floor
    idx = np.flatnonzero(loud)
    if not len(idx):
        return a
    pad = int(pad_s / FRAME)
    first, last = max(idx[0] - pad, 0), min(idx[-1] + pad + 1, len(loud))
    out, run = [], 0
    for i in range(first, last):
        run = 0 if loud[i] else run + 1
        if run * FRAME <= MAX_GAP:
            out.append(frames[i])
    return np.concatenate(out)


def level(a, sr=RATE):
    """RMS of the voiced part at RMS_DB, peak at most PEAK_DB."""
    np, _ = np_sf()
    n = int(sr * FRAME)
    fr = a[: len(a) // n * n].reshape(-1, n)
    rms = np.sqrt((fr ** 2).mean(axis=1))
    voiced = rms[20 * np.log10(rms + 1e-9) > FLOOR_DB]
    g = 10 ** (RMS_DB / 20) / (np.sqrt((voiced ** 2).mean()) if len(voiced) else 1)
    g = min(g, 10 ** (PEAK_DB / 20) / (np.abs(a).max() + 1e-9))
    return (a * g).astype("float32")


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, args)], check=True)


def load(path, tempo=1.0):
    """Any audio file as mono float32 at RATE, optionally sped up with pitch kept (rubberband)."""
    np, _ = np_sf()
    af = (f"rubberband=tempo={tempo}," if tempo != 1 else "") + f"aresample={RATE}"
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-af", af, "-ac", "1", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def norm(x):
    return re.sub(r"[^\w ]", " ", x.lower()).split()


def whisper(model):
    from faster_whisper import WhisperModel
    return WhisperModel(model, device="cpu", compute_type="int8")


def transcribe(m, a, lang):
    """Word timestamps of a float32 RATE array (resampled to 16 kHz for Whisper)."""
    np, _ = np_sf()
    x = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                        "-ar", "16000", "-f", "f32le", "-"], input=a.tobytes(), capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(x, np.float32), language=lang, word_timestamps=True, vad_filter=False)
    return [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]


def score(words, text):
    return difflib.SequenceMatcher(None, norm(text), norm(" ".join(w["w"] for w in words))).ratio()


def align_lines(lines, words):
    """Start/end of every script line inside one continuous read, by matching TTS syllables to Whisper's."""
    n = lambda x: re.sub(r"[^\w]", "", x.lower())
    syl = [(li, n(p)) for li, L in enumerate(lines) for p in re.split(r"[-\s]+", L["speak"]) if n(p)]
    heard = [(n(w["w"]), w["s"], w["e"]) for w in words if n(w["w"])]
    sm = difflib.SequenceMatcher(None, [s for _, s in syl], [h[0] for h in heard], autojunk=False)
    t = [None] * len(syl)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag in ("equal", "replace"):
            for i in range(a0, a1):
                j = b0 + (i - a0) * (b1 - b0) // max(a1 - a0, 1)
                if j < b1:
                    t[i] = heard[j][1:]
    out = []
    for li, L in enumerate(lines):
        ts = [x for (l, _), x in zip(syl, t) if l == li and x]
        if not ts:
            sys.exit(f"line not heard in the voice, fix its text or retake: {L['say']}")
        total = sum(1 for l, _ in syl if l == li)
        out.append({"say": L["say"], "start": ts[0][0], "end": ts[-1][1], "heard": round(len(ts) / total, 2)})
    for a, b in zip(out, out[1:]):  # Whisper may put a first word early: lines never overlap
        b["start"] = max(b["start"], a["end"])
    return out


def gemini_prompt(s):
    """A plain "Say in ...:" prompt makes the model read the instruction aloud; the AUDIO PROFILE / DIRECTOR'S NOTES /
    TRANSCRIPT layout does not (tested 13/12/2026, see references/voice.md)."""
    prompt = s.get("profile", "") + "\n".join(L["speak"] for L in s["lines"])
    model = s.get("model", TTS)
    return model, prompt, hashlib.sha1(json.dumps([model, s["voice"], prompt]).encode()).hexdigest()[:12]


def gemini_key():
    k = os.environ.get("GEMINI_API_KEY")
    f = Path.home() / ".gemini_key"
    return k or (f.read_text().strip() if f.exists() else None)


def gemini_call(model, voice, prompt, key, out):
    """One take; retries 429 and 5xx after the delay the API asks for. Raises GeminiError with the reason."""
    import time, urllib.error
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    req = lambda: urllib.request.Request(API.format(model=model), json.dumps(body).encode(),
                                         {"Content-Type": "application/json", "x-goog-api-key": key})
    for attempt in range(4):
        try:
            resp = json.load(urllib.request.urlopen(req(), timeout=300))
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if (e.code == 429 or e.code >= 500) and attempt < 3:
                wait = re.search(r'"retryDelay":\s*"(\d+)', msg)
                time.sleep(int(wait.group(1)) + 1 if wait else 10 * (attempt + 1))
                continue
            raise GeminiError(f"HTTP {e.code}: {msg}")
        except (OSError, ValueError) as e:  # network error or a body that is not JSON
            raise GeminiError(str(e))
    try:
        part = resp["candidates"][0]["content"]["parts"][0]["inlineData"]
    except (KeyError, IndexError):
        reason = (resp.get("candidates") or [{}])[0].get("finishReason") or resp.get("promptFeedback")
        raise GeminiError(f"no audio in the answer, finishReason {reason}")
    data = base64.b64decode(part["data"])
    part_file = out.with_suffix(".part")  # a take is renamed into place only when complete
    if "wav" in part["mimeType"]:
        part_file.write_bytes(data)
    else:  # raw PCM, for example audio/L16;codec=pcm;rate=24000
        rate = re.search(r"rate=(\d+)", part["mimeType"])
        raw = out.with_suffix(".pcm")
        raw.write_bytes(data)
        ffmpeg("-f", "s16le", "-ar", rate.group(1) if rate else 24000, "-ac", 1, "-i", raw, "-f", "wav", part_file)
        raw.unlink()
    part_file.replace(out)


class GeminiError(Exception):
    pass


def continuous(d, s, m, raw_files, lang):
    """Gemini takes or a human recording: level each, keep the take Whisper hears closest to the text."""
    text = " ".join(L["speak"] for L in s["lines"])
    best = None
    for f in raw_files:
        a = level(tighten(load(f, s.get("tempo", 1)), RATE))
        words = transcribe(m, a, lang)
        sc = score(words, text)
        print(f"{sc:.2f} {f.name}", flush=True)
        if best is None or sc > best[0]:
            best = (sc, a, words)
    sc, a, words = best
    return a, align_lines(s["lines"], words), words, sc


def per_line(d, s, m, lang):
    """edge-tts, one call per line; each line is cached by its text and voice, so editing one line rereads one line."""
    np, sf = np_sf()
    parts, lines, t, scores = [], [], 0.0, []
    cache = d / "work" / "takes"
    for L in s["lines"]:
        voice = L.get("voice") or s["voice"]
        key = hashlib.sha1(json.dumps([L["speak"], voice, s.get("tempo", 1)]).encode()).hexdigest()[:12]
        f = cache / f"edge-{key}.mp3"
        if not f.exists():  # edge-tts writes chunk by chunk: a dropped connection must not leave a cut file cached
            part = f.with_suffix(".part")
            for attempt in range(4):  # the service drops connections now and then (ConnectionClosedBeforeAudio)
                r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, "--text", L["speak"],
                                    "--write-media", str(part)], capture_output=True, text=True)
                if r.returncode == 0 and part.stat().st_size:
                    break
                __import__("time").sleep(3 * (attempt + 1))
            else:
                part.unlink(missing_ok=True)
                sys.exit(f"edge-tts failed 4 times on: {L['speak']}\n{r.stderr[-400:]}")
            part.replace(f)
        a = level(tighten(load(f, s.get("tempo", 1)), RATE))
        if not L.get("lang"):
            scores.append(score(transcribe(m, a, lang), L["speak"]))
        lines.append({"say": L["say"], "start": round(t, 3), "end": round(t + len(a) / RATE, 3),
                      "heard": round(scores[-1], 2) if not L.get("lang") else 1.0})
        pause = min(L.get("pause", s.get("gap", 0.45)), MAX_PAUSE)
        parts += [a, np.zeros(int(RATE * pause), "float32")]
        t += len(a) / RATE + pause
    a = np.concatenate(parts[:-1])
    return a, lines, transcribe(m, a, lang), sum(scores) / max(len(scores), 1)


def read_script(d):
    """<d>/script.json; when only kich-ban.json (the name of older projects) exists, say so instead of a bare error."""
    f = Path(d) / "script.json"
    if not f.exists():
        old = Path(d) / "kich-ban.json"
        sys.exit(f"no {f}" + (f"; found {old.name}, the file name of older projects: rename it to script.json and "
                               f"check it has the \"lines\" list described in make_voice.py --help" if old.exists() else ""))
    return json.loads(f.read_text(encoding="utf-8"))


def main(d, takes, wmodel):
    np, sf = np_sf()
    d = Path(d)
    s = read_script(d)
    (d / "work" / "takes").mkdir(parents=True, exist_ok=True)
    lang = s.get("language", "vi")
    engine = s.get("engine", "gemini")
    if engine == "gemini":
        model, prompt, key = gemini_prompt(s)
        raw = sorted((d / "work" / "takes").glob(f"gemini-{key}-*.wav"))
        failed = None
        if not raw and (k := gemini_key()):
            try:
                for i in range(1, takes + 1):
                    gemini_call(model, s["voice"], prompt, k, d / "work" / "takes" / f"gemini-{key}-{i}.wav")
            except GeminiError as e:
                failed = str(e)
            raw = sorted((d / "work" / "takes").glob(f"gemini-{key}-*.wav"))
        if not raw:
            (d / "work" / "takes" / f"gemini-{key}.prompt.txt").write_text(prompt, encoding="utf-8")
            why = f"the Gemini API call failed ({failed})" if failed else "no GEMINI_API_KEY or ~/.gemini_key"
            sys.exit(f"no Gemini take, {why}: synthesize work/takes/gemini-{key}.prompt.txt with {model} "
                     f"voice {s['voice']} and save the audio as work/takes/gemini-{key}-1.wav (more takes: -2, -3)")
        a, lines, words, sc = continuous(d, s, whisper(wmodel), raw, lang)
    elif engine == "file":
        raw = [f for ext in ("wav", "mp3", "m4a", "flac") for f in [d / "work" / f"voice-raw.{ext}"] if f.exists()]
        if not raw:
            sys.exit("engine file: put the recording at work/voice-raw.wav")
        a, lines, words, sc = continuous(d, s, whisper(wmodel), raw[:1], lang)
    elif engine == "edge":
        a, lines, words, sc = per_line(d, s, whisper(wmodel), lang)
    else:
        sys.exit(f"unknown engine {engine}")
    sf.write(d / "work" / "voice.wav", a, RATE)
    out = {"duration": round(len(a) / RATE, 3), "heard": round(sc, 2), "lines": lines, "words": words}
    (d / "work" / "voice.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    weak = [L["say"] for L in lines if L["heard"] < 0.8]
    print(f"voice {out['duration']} s, {len(lines)} lines, {len(words)} words, heard {out['heard']}")
    if weak:
        print("listen to these lines, Whisper heard under 80 % of them:", *weak, sep="\n  ")


def selftest():
    np, _ = np_sf()
    tone = (0.5 * np.sin(np.arange(RATE) * 2 * np.pi * 220 / RATE)).astype("float32")
    z = lambda s: np.zeros(int(RATE * s), "float32")
    t = tighten(np.concatenate([z(1), tone, z(2), tone, z(1)]), RATE)
    assert abs(len(t) / RATE - (2 + MAX_GAP + 0.06)) < 0.05, len(t) / RATE  # edges cut, 2 s pause capped
    lv = level(tone * 0.1)
    assert abs(20 * np.log10(np.sqrt((lv ** 2).mean())) - RMS_DB) < 0.5 and np.abs(lv).max() <= 10 ** (PEAK_DB / 20) + 1e-6
    lines = [{"say": "Một hai.", "speak": "Một hai."}, {"say": "Ba 4.", "speak": "Ba bốn."}]
    w = [{"w": x, "s": t, "e": t + .2} for x, t in (("Một", .1), ("hai.", .4), ("Ba", .9), ("bốn", 1.2))]
    al = align_lines(lines, w)
    assert [(x["start"], round(x["end"], 3)) for x in al] == [(.1, .6), (.9, 1.4)] and al[1]["heard"] == 1, al
    _, p, k1 = gemini_prompt({"voice": "Iapetus", "profile": "#### TRANSCRIPT\n", "lines": lines})
    assert p.endswith("Một hai.\nBa bốn.") and len(k1) == 12
    selftest_gemini_call()
    selftest_per_line()
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "kich-ban.json").write_text("{}", encoding="utf-8")
        try:
            read_script(t)
            raise AssertionError("read_script did not stop")
        except SystemExit as e:
            assert "kich-ban.json" in str(e) and "rename it to script.json" in str(e), e
        (Path(t) / "script.json").write_text('{"lines": []}', encoding="utf-8")
        assert read_script(t) == {"lines": []}
    print("make_voice selftest ok")


def selftest_gemini_call():
    """gemini_call against a fake urlopen: retry on 429, stop on 400, WAV and PCM answers, no audio."""
    import io, tempfile, time, urllib.error
    g = globals()
    real_open, real_sleep, real_ff = urllib.request.urlopen, time.sleep, g["ffmpeg"]
    calls, slept, ff_args = [], [], []

    def answer(mime, data=b"RIFFfake"):
        return {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": mime,
                                                                       "data": base64.b64encode(data).decode()}}]}}]}

    def http(code, body):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(json.dumps(body).encode()))

    def fake_ffmpeg(*args):
        ff_args.append(args)
        Path(args[-1]).write_bytes(b"RIFFconverted")

    def serve(*replies):
        it = iter(replies)

        def urlopen(req, timeout=None):
            calls.append((req.full_url, req.get_header("X-goog-api-key"), json.loads(req.data)))
            r = next(it)
            if isinstance(r, Exception):
                raise r
            return io.BytesIO(json.dumps(r).encode())
        urllib.request.urlopen = urlopen

    urllib.request.urlopen, time.sleep, g["ffmpeg"] = None, slept.append, fake_ffmpeg
    try:
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "take-1.wav"
            serve(http(429, {"error": {"details": [{"retryDelay": "7s"}]}}), http(503, {}), answer("audio/wav"))
            gemini_call("m-tts", "Iapetus", "Xin chào", "KEY", out)
            assert out.read_bytes() == b"RIFFfake" and not out.with_suffix(".part").exists()
            assert slept == [8, 20] and len(calls) == 3, (slept, calls)  # API delay + 1, then 10 * attempt
            url, key, body = calls[0]
            assert url.endswith("/models/m-tts:generateContent") and key == "KEY", calls[0]
            assert body["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Iapetus"
            assert body["contents"][0]["parts"][0]["text"] == "Xin chào"

            out2 = Path(t) / "take-2.wav"
            serve(answer("audio/L16;codec=pcm;rate=24000", b"\0\0" * 10))
            gemini_call("m", "v", "p", "K", out2)
            assert out2.read_bytes() == b"RIFFconverted" and "24000" in ff_args[-1] and not out2.with_suffix(".pcm").exists()

            for replies, want, n in (((http(400, {"error": "bad"}),), "HTTP 400", 1),  # no retry on 4xx
                                     (({"candidates": [{"finishReason": "SAFETY"}]},), "SAFETY", 1),
                                     ((http(500, {}),) * 4, "HTTP 500", 4),  # 5xx: 3 retries, then give up
                                     ((OSError("offline"),), "offline", 1)):
                calls.clear()
                serve(*replies)
                try:
                    gemini_call("m", "v", "p", "K", Path(t) / "bad.wav")
                    raise AssertionError(f"no GeminiError for {want}")
                except GeminiError as e:
                    assert want in str(e), (want, e)
                assert not (Path(t) / "bad.wav").exists() and len(calls) == n, (want, len(calls))
    finally:
        urllib.request.urlopen, time.sleep, g["ffmpeg"] = real_open, real_sleep, real_ff


def selftest_per_line():
    """per_line with fake edge-tts, audio loader and Whisper: timing, pauses, cache, retry, native lines."""
    import tempfile, time, types
    np, _ = np_sf()
    g = globals()
    real = {k: g[k] for k in ("subprocess", "load", "transcribe")}
    real_sleep = time.sleep
    runs = []

    def run(cmd, **kw):
        runs.append(cmd)
        out = Path(cmd[cmd.index("--write-media") + 1])
        if len(runs) == 1:  # the service drops the first connection
            out.write_bytes(b"")
            return types.SimpleNamespace(returncode=1, stderr="ConnectionClosedBeforeAudio")
        out.write_bytes(cmd[cmd.index("--text") + 1].encode())
        return types.SimpleNamespace(returncode=0, stderr="")

    tone = lambda sec: (0.3 * np.sin(np.arange(int(RATE * sec)) * 2 * np.pi * 220 / RATE)).astype("float32")
    g["subprocess"] = types.SimpleNamespace(run=run)
    g["load"] = lambda f, tempo=1: tone(1.0 if "hai" in Path(f).read_text(encoding="utf-8") else 0.5)
    g["transcribe"] = lambda m, a, lang: [{"w": "Một", "s": 0.0, "e": 0.2}, {"w": "hai", "s": 0.3, "e": 0.5}]
    time.sleep = lambda s: None
    try:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "work" / "takes").mkdir(parents=True)
            s = {"voice": "vi-VN-HoaiMyNeural", "gap": 0.4,
                 "lines": [{"say": "Một hai.", "speak": "Một hai.", "pause": 5},
                           {"say": "año", "speak": "año", "lang": "es", "voice": "es-ES-ElviraNeural"},
                           {"say": "Một hai!", "speak": "Một hai"}]}
            a, lines, words, sc = per_line(d, s, None, "vi")
            assert len(runs) == 4 and "es-ES-ElviraNeural" in runs[2], runs  # 1 retry + 3 lines
            assert [L["start"] for L in lines] == [0.0, 2.0, 2.9] and lines[0]["end"] == 1.0, lines  # pause capped at 1
            assert lines[1]["heard"] == 1.0 and abs(len(a) / RATE - 3.9) < 0.01, (lines, len(a) / RATE)
            assert sc == 1.0 and len(list((d / "work" / "takes").glob("edge-*.mp3"))) == 3
            assert not list((d / "work" / "takes").glob("*.part"))
            runs.clear()
            per_line(d, s, None, "vi")
            assert runs == [], runs  # every line cached by text and voice
    finally:
        g.update(real)
        time.sleep = real_sleep


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--takes", type=int, default=2)
    ap.add_argument("--whisper", default="large-v3-turbo", help="small is faster on a weak machine")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    selftest() if a.selftest else main(a.dir, a.takes, a.whisper)
