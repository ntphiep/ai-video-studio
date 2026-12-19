"""Make the voice track of a video from script.json, pick the take Whisper hears best, and time every line and word.

Usage:
  python make_voice.py <project dir> [--takes N] [--whisper large-v3-turbo] [--check-accent]
  python make_voice.py --selftest

<dir>/script.json:
  {"engine": "gemini" | "edge" | "file", "language": "vi", "voice": "Iapetus" (a prebuilt voice or an Extended Voice
   Library id such as vi-vn-tutor-6, see list_voices.py), "model": "gemini-3.8-flash-tts" (default: TTS in config.py),
   "style": speech_metadata style of every line (gemini; default for "vi": "calm documentary narrator, standard
   northern Vietnamese accent of Hanoi"), "tempo": 1.12 (optional speed-up, pitch kept),
   "per_line": true (gemini: one call per line, default), "takes": 2 (takes per line), "retakes": 2 (extra takes when
   every take mismatches), "min_heard": 0.8 (a take under this Whisper score is a mismatch),
   "gap": 0.45 (pause after a line), "lines": [{"say": caption text, "speak": text for the TTS (default: "say"),
   "pause": optional seconds, "voice": optional per-line voice, "lang": optional language of a foreign example line,
   "style": optional per-line style (gemini), "slow_repeat": optional 0.5..0.99, appends a slowed copy}]}

Engines:
  gemini  Gemini 3.8 TTS through the Interactions API (POST /v1beta/interactions): the text sent is exactly "speak",
          read verbatim, and the style goes to speech_metadata.style, never into the text (a prompt header in the text
          is read aloud or makes the voice drift).
          "profile" with per_line false: the method of the published videos (tieng-anh, chu-v, 13/12/2026), and the
          one to use when the narration mixes Vietnamese with foreign words: one generateContent call
          (POST /v1beta/models/<model>:generateContent) reads profile + every "speak" line as one text. The profile is
          the AUDIO PROFILE / THE SCENE / DIRECTOR'S NOTES / TRANSCRIPT header of the Gemini speech guide; it is not
          read aloud in that layout (tested 13/12/2026), and its Pronunciation note makes the one Vietnamese voice say
          foreign words natively. Write foreign words in their own spelling in "speak", never as Vietnamese syllables
          ("Volkswagen", not "Phôn xờ va gần"): a Vietnamese spelling makes the voice read Vietnamese syllables.
          per_line true (default): one call per line, same voice and same style on every line, "takes" takes per
          line; the take whose Whisper transcript is closest to "speak" or "say" wins (numbers and abbreviations
          spoken out on both sides, see spoken_vi.py); when every take scores under
          "min_heard" the line is retaken, at most "takes" + "retakes" takes in all. A line with "lang" gets a
          native-speaker style in that language (or its own "style") and is scored by Whisper in that language,
          never retaken (Whisper hears single foreign words badly). Takes are cached as
          work/takes/gline-<key>-<n>.wav, key = hash of model, voice, style and text, so editing one line regenerates
          one line. per_line false: the whole script in one call (work/takes/gemini-<key>-<n>.wav), the voice may drift.
          Transport, first that works: GEMINI_API_KEY or ~/.gemini_key with urllib; else `composio proxy --toolkit
          gemini` when the composio CLI is on PATH and its gemini toolkit is connected; the run prints which one.
          Without either, or when the API fails (a 429 that asks to wait over 120 s is a daily quota: no wait), the
          script writes one request body per missing line (work/takes/gline-<key>.request.json) and
          work/takes/gemini-lines.todo.json with the file names to save, then stops; POST those bodies elsewhere,
          save the decoded audio under those names and run again.
  edge    one edge-tts call per line (free, no key; pip install edge-tts), lines joined with pauses; audio and Whisper
          results are cached per line (work/takes/edge-<key>.mp3 and .heard.json), so a rerun redoes changed lines only.
  file    a human recording at work/voice-raw.wav (or .mp3/.m4a); lines are found by aligning the text.
Every per-line engine levels each line to the same loudness (RMS -20 dB, peak -3 dB), joins lines with "gap", and
for "slow_repeat" appends after a 0.35 s pause a copy slowed with ffmpeg atempo (pitch kept).
Writes <dir>/work/voice.wav (voice only, leveled, long pauses capped) and <dir>/work/voice.json:
  {"duration", "lines": [{"say", "start", "end", "heard", "take", "slow": {"start", "end"}}], "words": [{"w", "s", "e"}],
   "heard": score 0..1}; "slow" only on lines with slow_repeat, and start/end cover the normal-speed copy.

--check-accent: Whisper does not detect accent or regional drift (it transcribes words, a southern and a northern
reading give the same text). So this flag cannot check accent by itself: it exports work/listen/NN.wav, one short
file per line, and work/listen/sheet.md, a table of line, file, take, duration and text, for a human (or agy) to
listen to fast and mark each line. To regenerate a drifted gemini line, delete every take of it
(work/takes/gline-<key>-*.wav, the key is in the Take column) and run again.
"""
import argparse, base64, difflib, hashlib, json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import TTS  # default model name, one place for every script
from spoken_vi import spoken_text  # numbers and abbreviations as they are spoken

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
FRAME = 0.01                # analysis window, seconds
FLOOR_DB = -40              # below this a frame counts as silence
MAX_GAP = 0.6               # longest pause kept inside a line
MAX_PAUSE = 1.0             # longest pause anywhere; human short-form voice rarely pauses longer
RATE = 48000
RMS_DB, PEAK_DB = -20, -3   # one speech level for every take and engine
SLOW_PAUSE = 0.35           # pause before the slowed copy of a slow_repeat line
MIN_HEARD = 0.8             # a take Whisper hears under this score is a mismatch
LANG_NAMES = {"de": "German", "en": "English", "es": "Spanish", "fr": "French", "it": "Italian", "pt": "Portuguese",
              "la": "Latin", "nl": "Dutch", "ru": "Russian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese",
              "th": "Thai", "vi": "Vietnamese"}
INTERACTIONS = "https://generativelanguage.googleapis.com/v1beta/interactions"  # Gemini 3.8 TTS endpoint
# speech_metadata.style of a narration line when script.json has no "style", by script language
STYLES = {"vi": "calm documentary narrator, standard northern Vietnamese accent of Hanoi"}
# "profile" of a new gemini project (per_line false), by script language: the header of the published videos (13/12/2026);
# fill the Pronunciation line with every foreign word of the script and its native reading
PROFILES = {"vi": "# AUDIO PROFILE: Minh\nA young male narrator from Hanoi who hosts a language-history channel on TikTok and "
                  "YouTube Shorts.\n## THE SCENE\nRecording a vertical video voice-over in a quiet studio. He loves this "
                  "story and tells it to a friend.\n### DIRECTOR'S NOTES\nStyle: curious, playful, confident storyteller; "
                  "brisk pace, short natural pauses between sentences, a little punch on the twist lines. Northern "
                  "Vietnamese accent.\nPronunciation: every non-Vietnamese word in its own native language.\n"
                  "#### TRANSCRIPT\n"}
MAX_WAIT = 120              # a 429 that asks to wait longer is a daily quota: stop instead of sleeping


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


def score(words, *texts, lang="vi"):
    """How close Whisper's words are to a line: the best ratio over its texts ("speak" and "say"). For Vietnamese both
    sides are spoken out first, so a take heard as "384.400 km" matches "ba trăm tám mươi tư nghìn bốn trăm ki lô mét"
    instead of scoring 0.5 and costing a retake."""
    out = spoken_text if lang == "vi" else (lambda x: x)
    heard = norm(out(" ".join(w["w"] for w in words)))
    return max((difflib.SequenceMatcher(None, norm(out(t)), heard).ratio() for t in texts if t), default=0.0)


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
    """per_line false: the whole script as one text. With "profile" the text is profile + lines and there is no style
    (generateContent); without it the text is read verbatim with the script style (Interactions API)."""
    text = "\n".join(L["speak"] for L in s["lines"])
    model = s.get("model", TTS)
    if "profile" in s:
        text = s["profile"] + text
        return model, text, None, hashlib.sha1(json.dumps(["g", model, s["voice"], text]).encode()).hexdigest()[:12]
    style = script_style(s)
    return model, text, style, hashlib.sha1(json.dumps(["i", model, s["voice"], style, text]).encode()).hexdigest()[:12]


def script_style(s):
    """speech_metadata.style of a narration line: script.json "style", else the default of its language."""
    return s.get("style", STYLES.get(s.get("language", "vi"), ""))


def gemini_key():
    k = os.environ.get("GEMINI_API_KEY")
    f = Path.home() / ".gemini_key"
    return k or (f.read_text().strip() if f.exists() else None)


def gemini_transport():
    """How to reach the Gemini API: an API key with urllib, else `composio proxy` when the composio CLI is on PATH and
    its gemini toolkit has an ACTIVE connection, else None (the caller writes the requests to a todo file)."""
    k = gemini_key()
    if k:
        return {"kind": "key", "key": k, "label": "API key (GEMINI_API_KEY or ~/.gemini_key) with urllib"}
    exe = shutil.which("composio")
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "connections", "list", "--toolkit", "gemini"], capture_output=True, text=True,
                           timeout=60, encoding="utf-8", errors="replace")
        active = [a for a in json.loads(r.stdout).get("gemini") or [] if a.get("status") == "ACTIVE"]
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None
    if not active:
        return None
    acc = active[0].get("word_id") or active[0].get("alias")
    return {"kind": "composio", "exe": exe, "account": acc, "label": f"composio proxy, toolkit gemini, account {acc}"}


def lazy_transport():
    """A getter that finds the transport on first use only (a run whose takes are all cached never asks composio)
    and prints which one it is."""
    box = []

    def get():
        if not box:
            box.append(gemini_transport())
            print("gemini transport: " + (box[0]["label"] if box[0] else
                                          "none (no GEMINI_API_KEY, no ~/.gemini_key, no connected composio gemini "
                                          "toolkit)"), flush=True)
        return box[0]
    return get


class GeminiError(Exception):
    def __init__(self, msg, retry=False, wait=None):
        super().__init__(msg)
        self.retry, self.wait = retry, wait


def retry_wait(text):
    """Seconds the API asks to wait: "retryDelay": "7s" (generateContent style) or "retry in 13h54m27s"."""
    m = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', text)
    if m:
        return float(m.group(1)) + 1
    m = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?", text, re.I)
    if m and any(m.groups()):
        h, mi, se = (float(x or 0) for x in m.groups())
        return h * 3600 + mi * 60 + se + 1
    return None


def api_error(code, payload):
    """GeminiError from an HTTP status (None through composio, which exits 0 on an API error) and the error body."""
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    try:
        err = (json.loads(text) if isinstance(payload, str) else payload).get("error") or {}
    except (ValueError, AttributeError):
        err = {}
    if not isinstance(err, dict):
        err = {"message": str(err)}
    kind = str(err.get("code", "")) + " " + str(err.get("status", ""))
    retry = (code is not None and (code == 429 or code >= 500)) or bool(
        re.search(r"429|5\d\d|too_many_requests|resource_exhausted|unavailable|internal", kind, re.I))
    msg = err.get("message") or text[:300]
    return GeminiError((f"HTTP {code}: " if code else "") + f"{kind.strip()} {msg}".strip(), retry, retry_wait(text))


def api_once(tr, method, url, body):
    if tr["kind"] == "key":
        import urllib.error
        req = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "x-goog-api-key": tr["key"]}, method=method)
        try:
            resp = json.load(urllib.request.urlopen(req, timeout=300))
        except urllib.error.HTTPError as e:
            raise api_error(e.code, e.read().decode(errors="replace"))
        except (OSError, ValueError) as e:  # network error or a body that is not JSON
            raise GeminiError(str(e))
    else:
        cmd = [tr["exe"], "proxy", url, "--toolkit", "gemini", "-X", method]
        if tr.get("account"):
            cmd += ["--account", tr["account"]]
        tmp = None
        if body is not None:
            import tempfile
            # The composio CLI only reads a body file inside its working directory, so the file goes there.
            fd, tmp = tempfile.mkstemp(suffix=".json", prefix=".composio-body-", dir=os.getcwd())
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(body, fh, ensure_ascii=False)
            cmd += ["-H", "Content-Type: application/json", "-d", "@" + os.path.basename(tmp)]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        except (OSError, subprocess.SubprocessError) as e:
            raise GeminiError(f"composio proxy did not run: {e}")
        finally:
            if tmp:
                os.unlink(tmp)
        if r.returncode:
            raise GeminiError(f"composio proxy exit {r.returncode}: " + re.sub(r"\x1b\[[0-9;]*m", "", r.stderr)[-300:])
        try:
            resp = json.loads(r.stdout)
        except ValueError:
            raise GeminiError("composio proxy answer is not JSON: " + r.stdout[:200])
    if isinstance(resp, dict) and resp.get("error"):
        raise api_error(None, resp)
    return resp


def api_json(tr, method, url, body=None):
    """One Gemini API call through the transport; retries 429 and 5xx after the delay the API asks for, but stops at
    once when that delay is longer than MAX_WAIT (a daily quota). Raises GeminiError with the reason."""
    import time
    for attempt in range(4):
        try:
            return api_once(tr, method, url, body)
        except GeminiError as e:
            if not e.retry or attempt == 3:
                raise
            wait = e.wait if e.wait is not None else 10 * (attempt + 1)
            if wait > MAX_WAIT:
                raise GeminiError(f"{e} (the API asks to wait {wait:.0f} s, longer than {MAX_WAIT} s: stopped)")
            time.sleep(wait)


def tts_request(model, voice, text, style):
    """Body of POST /v1beta/interactions for one take: text read verbatim, style in speech_metadata, one voice."""
    part = {"type": "text", "text": text}
    if style:
        part["annotations"] = [{"type": "speech_metadata", "style": style}]
    return {"model": model, "input": [{"type": "user_input", "content": [part]}], "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}


def generate_request(voice, text):
    """Body of POST /v1beta/models/<model>:generateContent for one take of a profile script."""
    return {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}


def generate_url(model):
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def gemini_call(model, voice, text, style, tr, out, generate=False):
    """One take, saved as a WAV at out (renamed into place only when complete): through the Interactions API, or with
    generate=True through generateContent (a profile script)."""
    if generate:
        resp = api_json(tr, "POST", generate_url(model), generate_request(voice, text))
        audio = [{"data": p["inlineData"]["data"], "mime_type": p["inlineData"].get("mimeType", "audio/L16;rate=24000")}
                 for c in resp.get("candidates") or [] for p in (c.get("content") or {}).get("parts") or []
                 if (p.get("inlineData") or {}).get("data")]
        status = (resp.get("candidates") or [{}])[0].get("finishReason")
    else:
        resp = api_json(tr, "POST", INTERACTIONS, tts_request(model, voice, text, style))
        audio = [c for st in resp.get("steps") or [] if st.get("type") == "model_output"
                 for c in st.get("content") or [] if c.get("type") == "audio" and c.get("data")]
        status = resp.get("status")
    if not audio:
        raise GeminiError(f"no audio in the answer, status {status}")
    data, mime = base64.b64decode(audio[0]["data"]), audio[0].get("mime_type", "audio/wav")
    part_file = out.with_suffix(".part")
    if "wav" in mime.lower():
        part_file.write_bytes(data)
    else:  # raw PCM, for example audio/l16;rate=24000
        rate = re.search(r"rate=(\d+)", mime)
        raw = out.with_suffix(".pcm")
        raw.write_bytes(data)
        ffmpeg("-f", "s16le", "-ar", rate.group(1) if rate else 24000, "-ac", 1, "-i", raw, "-f", "wav", part_file)
        raw.unlink()
    part_file.replace(out)


def continuous(d, s, m, raw_files, lang):
    """Gemini takes or a human recording: level each, keep the take Whisper hears closest to the text."""
    text, say = " ".join(L["speak"] for L in s["lines"]), " ".join(L["say"] for L in s["lines"])
    best = None
    for f in raw_files:
        a = level(tighten(load(f, s.get("tempo", 1)), RATE))
        words = transcribe(m, a, lang)
        sc = score(words, text, say, lang=lang)
        print(f"{sc:.2f} {f.name}", flush=True)
        if best is None or sc > best[0]:
            best = (sc, a, words)
    sc, a, words = best
    return a, align_lines(s["lines"], words), words, sc


def line_tempo(s, L):
    """A foreign example line keeps its natural speed unless the line sets its own tempo."""
    return L.get("tempo", 1 if L.get("lang") else s.get("tempo", 1))


def whisper_lang(L, lang):
    return L["lang"].split("-")[0].lower() if L.get("lang") else lang


def slowed(a, factor):
    """The line again, slower, pitch kept (ffmpeg atempo accepts 0.5 to 100)."""
    np, _ = np_sf()
    if not 0.5 <= factor < 1:
        sys.exit(f"slow_repeat must be between 0.5 and 0.99, got {factor}")
    x = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                        "-af", f"atempo={factor}", "-f", "f32le", "-"], input=a.astype("float32").tobytes(),
                       capture_output=True, check=True).stdout
    return np.frombuffer(x, np.float32).copy()


def join_lines(s, parts):
    """parts: [(script line, leveled audio, words relative to the line, heard, take name)].
    Lines are joined with their pause; a slow_repeat line gets its slowed copy after SLOW_PAUSE. Line start and end
    cover the normal copy only, so captions_hf.py times the caption on it; words come from the normal copy."""
    np, _ = np_sf()
    out, lines, words, t = [], [], [], 0.0
    silence = lambda sec: np.zeros(int(RATE * sec), "float32")
    for k, (L, a, w, heard, take) in enumerate(parts):
        line = {"say": L["say"], "start": round(t, 3), "end": round(t + len(a) / RATE, 3), "heard": round(heard, 2),
                "take": take}
        words += [{"w": x["w"], "s": round(x["s"] + t, 3), "e": round(x["e"] + t, 3)} for x in w]
        out.append(a)
        t += len(a) / RATE
        if L.get("slow_repeat"):
            sl = slowed(a, float(L["slow_repeat"]))
            out += [silence(SLOW_PAUSE), sl]
            line["slow"] = {"start": round(t + SLOW_PAUSE, 3), "end": round(t + SLOW_PAUSE + len(sl) / RATE, 3)}
            t += SLOW_PAUSE + len(sl) / RATE
        lines.append(line)
        if k < len(parts) - 1:
            pause = min(L.get("pause", s.get("gap", 0.45)), MAX_PAUSE)
            out.append(silence(pause))
            t += pause
    return np.concatenate(out), lines, words


def mean_heard(parts):
    sc = [p[3] for p in parts if not p[0].get("lang")]
    return sum(sc) / max(len(sc), 1)


def per_line(d, s, get_m, lang, wmodel):
    """edge-tts, one call per line; each line is cached by its text and voice, so editing one line rereads one line.
    Whisper results are cached per file in work/takes/edge-<key>.heard.json, so a rerun hears only new lines."""
    parts = []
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
                if r.returncode == 0 and part.exists() and part.stat().st_size:
                    break
                __import__("time").sleep(3 * (attempt + 1))
            else:
                part.unlink(missing_ok=True)
                sys.exit(f"edge-tts failed 4 times on: {L['speak']}\n{r.stderr[-400:]}")
            part.replace(f)
        tempo = line_tempo(s, L)
        a = level(tighten(load(f, tempo), RATE))
        if L.get("lang"):  # a native example line: no caption, Whisper is not asked
            parts.append((L, a, [], 1.0, f.name))
        else:
            hf, st = f.with_suffix(".heard.json"), f.stat()
            ck = f"{wmodel}|{lang}|{tempo}|{st.st_size}|{st.st_mtime_ns}"
            heard = json.loads(hf.read_text(encoding="utf-8")) if hf.exists() else {}
            if ck not in heard:
                heard = {ck: {"words": transcribe(get_m(), a, lang)}}
                hf.write_text(json.dumps(heard, ensure_ascii=False), encoding="utf-8")
            w = heard[ck]["words"]
            parts.append((L, a, w, score(w, L["speak"], L["say"], lang=lang), f.name))
    a, lines, words = join_lines(s, parts)
    return a, lines, words, mean_heard(parts)


def line_style(s, L):
    """speech_metadata.style of one Gemini line: the line's own "style", a native-speaker style for a foreign line, else
    the script style (the same accent note on every line, so every call starts from the same voice)."""
    if "style" in L:
        return L["style"]
    if L.get("lang"):
        name = LANG_NAMES.get(whisper_lang(L, ""), L["lang"])
        return f"native {name} speaker reading one pronunciation example, clear and unhurried native {name} pronunciation"
    return script_style(s)


def line_job(s, L):
    model, voice, style = s.get("model", TTS), L.get("voice") or s["voice"], line_style(s, L)
    key = hashlib.sha1(json.dumps(["iline", model, voice, style, L["speak"]]).encode()).hexdigest()[:12]
    return {"model": model, "voice": voice, "style": style, "text": L["speak"], "key": key}


def line_takes(tdir, key):
    """Take files of one line, gline-<key>-1.wav, -2.wav ... in number order."""
    found = [(int(m.group(1)), f) for f in tdir.glob(f"gline-{key}-*.wav")
             if (m := re.fullmatch(rf"gline-{key}-(\d+)\.wav", f.name))]
    return [f for _, f in sorted(found)]


def take_number(f):
    return int(f.stem.rsplit("-", 1)[1])


def gemini_line_takes(d, s, takes, tr):
    """Make sure every line has at least one take (up to `takes` when a transport exists); otherwise write one request
    body per missing line and stop. tr is the transport getter of lazy_transport."""
    tdir = d / "work" / "takes"
    jobs, failed = [line_job(s, L) for L in s["lines"]], None
    if any(len(line_takes(tdir, j["key"])) < takes for j in jobs) and tr():
        for j in jobs:
            have = line_takes(tdir, j["key"])
            last = take_number(have[-1]) if have else 0  # a kept take is never overwritten, new takes go after it
            for i in range(last + 1, last + 1 + takes - len(have)):
                try:
                    gemini_call(j["model"], j["voice"], j["text"], j["style"], tr(), tdir / f"gline-{j['key']}-{i}.wav")
                except GeminiError as e:
                    failed = str(e)
                    break
            if failed:
                break
    todo = tdir / "gemini-lines.todo.json"
    missing = [(n, j) for n, j in enumerate(jobs, 1) if not line_takes(tdir, j["key"])]
    for j in jobs:  # request bodies of an earlier run whose takes have arrived since
        if line_takes(tdir, j["key"]):
            (tdir / f"gline-{j['key']}.request.json").unlink(missing_ok=True)
    if not missing:
        todo.unlink(missing_ok=True)
        return jobs
    rows = []
    for n, j in missing:
        rf = tdir / f"gline-{j['key']}.request.json"
        rf.write_text(json.dumps(tts_request(j["model"], j["voice"], j["text"], j["style"]), ensure_ascii=False,
                                 indent=1) + "\n", encoding="utf-8")
        rows.append({"line": n, "model": j["model"], "voice": j["voice"], "style": j["style"], "text": j["text"],
                     "request": f"work/takes/{rf.name}",
                     "save_as": [f"work/takes/gline-{j['key']}-{i}.wav" for i in range(1, max(takes, 1) + 1)]})
    todo.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    why = f"the Gemini API call failed ({failed})" if failed else "no transport to the Gemini API"
    sys.exit(f"{len(missing)} of {len(jobs)} lines have no Gemini take, {why}: POST each request listed in "
             f"work/takes/{todo.name} to {INTERACTIONS}, save the decoded audio under its save_as names "
             f"(one file per take), then run again")


def gemini_lines(d, s, lang, takes, tr, get_m, wmodel):
    """Gemini, one call per line: pick the take Whisper hears closest to "speak" or "say", retake on mismatch.
    Whisper results are cached per take in work/takes/gline-<key>.heard.json, so a rerun only hears new takes."""
    tdir = d / "work" / "takes"
    jobs = gemini_line_takes(d, s, takes, tr)
    floor, limit = s.get("min_heard", MIN_HEARD), takes + s.get("retakes", 2)
    parts, stopped = [], False
    for n, (L, j) in enumerate(zip(s["lines"], jobs), 1):
        hf = tdir / f"gline-{j['key']}.heard.json"
        heard = json.loads(hf.read_text(encoding="utf-8")) if hf.exists() else {}
        lw, tempo = whisper_lang(L, lang), line_tempo(s, L)

        def rate(f):
            a = level(tighten(load(f, tempo), RATE))
            st = f.stat()
            ck = f"{wmodel}|{lw}|{tempo}|{f.name}|{st.st_size}|{st.st_mtime_ns}"
            if ck not in heard:
                heard[ck] = {"words": transcribe(get_m(), a, lw)}
            w = heard[ck]["words"]  # the score is recomputed, so a better score() applies to cached takes too
            return round(score(w, L["speak"], L["say"], lang=lw), 4), a, w, f.name

        files = line_takes(tdir, j["key"])
        best = max((rate(f) for f in files), key=lambda r: r[0])
        while best[0] < floor and not stopped and not L.get("lang") and len(files) < limit and tr():
            f = tdir / f"gline-{j['key']}-{take_number(files[-1]) + 1}.wav"
            try:
                gemini_call(j["model"], j["voice"], j["text"], j["style"], tr(), f)
            except GeminiError as e:
                print(f"retake of line {n} failed, keeping the best take: {e}", flush=True)
                stopped = True  # a quota or a bad request fails the next line too
                break
            files.append(f)
            r = rate(f)
            best = r if r[0] > best[0] else best
        hf.write_text(json.dumps(heard, ensure_ascii=False), encoding="utf-8")
        print(f"line {n}: {best[0]:.2f} {best[3]} ({len(files)} takes)", flush=True)
        parts.append((L, best[1], best[2], best[0], best[3]))
    a, lines, words = join_lines(s, parts)
    return a, lines, words, mean_heard(parts)


def listening_sheet(d, a, s, lines):
    """work/listen/NN.wav (one line, its slowed copy included) and work/listen/sheet.md for a human to mark accent."""
    _, sf = np_sf()
    out = d / "work" / "listen"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("[0-9][0-9]*.wav"):  # files of an earlier run of this function
        f.unlink()
    rows = ["# Listening sheet", "",
            "Whisper does not detect accent. Play each file and write ok or drift in the Accent column.",
            "To regenerate a drifted gemini line, delete every take of it, work/takes/gline-<key>-*.wav with the key of its",
            "Take cell, and run make_voice.py again: the line gets new takes, the other lines come from the cache.", "",
            "| # | File | Take | Seconds | Voice | Lang | Say | Heard | Accent |", "|---|---|---|---|---|---|---|---|---|"]
    for n, (L, src) in enumerate(zip(lines, s["lines"]), 1):
        end = L.get("slow", {}).get("end", L["end"])
        cut = a[int(max(L["start"] - 0.1, 0) * RATE): int(min(end + 0.15, len(a) / RATE) * RATE)]
        sf.write(out / f"{n:02d}.wav", cut, RATE)
        cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
        rows.append(f"| {n} | {n:02d}.wav | {cell(L.get('take', ''))} | {len(cut) / RATE:.2f} | "
                    f"{cell(src.get('voice') or s.get('voice', ''))} | {src.get('lang', '')} | {cell(src['say'])} | "
                    f"{L['heard']} | |")
    (out / "sheet.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return out


def read_script(d):
    """<d>/script.json; when only kich-ban.json (the name of older projects) exists, say so instead of a bare error."""
    f = Path(d) / "script.json"
    if not f.exists():
        old = Path(d) / "kich-ban.json"
        sys.exit(f"no {f}" + (f"; found {old.name}, the file name of older projects: rename it to script.json and "
                               f"check it has the \"lines\" list described in make_voice.py --help" if old.exists() else ""))
    s = json.loads(f.read_text(encoding="utf-8"))
    for L in s.get("lines", []):
        L.setdefault("speak", L.get("say", ""))  # the TTS reads "speak", or "say" when the line has no "speak"
    if s.get("engine", "gemini") == "gemini" and s.get("per_line", True) and (
            "profile" in s or any("profile" in L for L in s.get("lines", []))):
        print('warning: "profile" is sent only with "per_line": false (one generateContent call for the whole '
              'script); per line, the text is read verbatim with "style".', flush=True)
    return s


def main(d, takes, wmodel, check_accent=False):
    np, sf = np_sf()
    d = Path(d)
    s = read_script(d)
    (d / "work" / "takes").mkdir(parents=True, exist_ok=True)
    lang = s.get("language", "vi")
    engine = s.get("engine", "gemini")
    takes = takes or s.get("takes", 2)
    m = []
    get_m = lambda: m[0] if m else (m.append(whisper(wmodel)) or m[0])  # load Whisper only when a take is new
    if engine == "gemini" and s.get("per_line", True):
        a, lines, words, sc = gemini_lines(d, s, lang, takes, lazy_transport(), get_m, wmodel)
    elif engine == "gemini":
        model, text, style, key = gemini_prompt(s)
        tdir = d / "work" / "takes"
        raw = sorted(tdir.glob(f"gemini-{key}-*.wav"))
        failed = None
        if not raw and (tr := lazy_transport()()):
            try:
                for i in range(1, takes + 1):
                    gemini_call(model, s["voice"], text, style, tr, tdir / f"gemini-{key}-{i}.wav",
                                generate="profile" in s)
            except GeminiError as e:
                failed = str(e)
            raw = sorted(tdir.glob(f"gemini-{key}-*.wav"))
        if not raw:
            body = generate_request(s["voice"], text) if "profile" in s else tts_request(model, s["voice"], text, style)
            (tdir / f"gemini-{key}.request.json").write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n",
                                                            encoding="utf-8")
            why = f"the Gemini API call failed ({failed})" if failed else "no transport to the Gemini API"
            url = generate_url(model) if "profile" in s else INTERACTIONS
            sys.exit(f"no Gemini take, {why}: POST work/takes/gemini-{key}.request.json to {url} and save "
                     f"the decoded audio as work/takes/gemini-{key}-1.wav (more takes: -2, -3)")
        a, lines, words, sc = continuous(d, s, whisper(wmodel), raw, lang)
    elif engine == "file":
        raw = [f for ext in ("wav", "mp3", "m4a", "flac") for f in [d / "work" / f"voice-raw.{ext}"] if f.exists()]
        if not raw:
            sys.exit("engine file: put the recording at work/voice-raw.wav")
        a, lines, words, sc = continuous(d, s, whisper(wmodel), raw[:1], lang)
    elif engine == "edge":
        a, lines, words, sc = per_line(d, s, get_m, lang, wmodel)
    else:
        sys.exit(f"unknown engine {engine}")
    sf.write(d / "work" / "voice.wav", a, RATE)
    out = {"duration": round(len(a) / RATE, 3), "heard": round(sc, 2), "lines": lines, "words": words}
    (d / "work" / "voice.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    weak = [L["say"] for L in lines if L["heard"] < 0.8]
    print(f"voice {out['duration']} s, {len(lines)} lines, {len(words)} words, heard {out['heard']}")
    if weak:
        print("listen to these lines, Whisper heard under 80 % of them:", *weak, sep="\n  ")
    if check_accent:
        where = listening_sheet(d, a, s, lines)
        print(f"listening sheet: {where / 'sheet.md'} and {len(lines)} wav files; Whisper does not detect accent, "
              "so listen to each line and mark it")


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
    _, p, st, k1 = gemini_prompt({"voice": "Iapetus", "lines": lines})
    assert p == "Một hai.\nBa bốn." and st == STYLES["vi"] and len(k1) == 12, (p, st)
    assert retry_wait('"retryDelay": "7s"') == 8 and retry_wait("Please retry in 13h54m27s or") == 50068
    assert retry_wait("retry in 30s") == 31 and retry_wait("no delay here") is None
    # digits: Whisper writes "384.400 km" where "speak" spells the number out; both sides are spoken out before scoring
    say, speak = "Mặt Trăng cách chúng ta 384.400 km.", "Mặt Trăng cách chúng ta ba trăm tám mươi tư nghìn bốn trăm ki lô mét."
    heard = [{"w": x} for x in say.split()]
    assert difflib.SequenceMatcher(None, norm(speak), norm(say)).ratio() < 0.8  # the score before spoken_text: a retake
    assert score(heard, speak, say) == 1.0 and score(heard, speak) >= 0.85, (score(heard, speak, say), score(heard, speak))
    assert score([{"w": "Năm"}, {"w": "2026."}], "Năm hai nghìn không trăm hai mươi sáu.") == 1.0
    assert score([{"w": "Vater"}], "Vater", lang="de") == 1.0 and score([], "", "") == 0.0
    selftest_gemini_call()
    selftest_composio()
    selftest_per_line()
    selftest_gemini_lines()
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
        import io
        from contextlib import redirect_stdout
        (Path(t) / "script.json").write_text(json.dumps({"profile": "# AUDIO PROFILE", "lines": [{"say": "Một."}]}),
                                             encoding="utf-8")
        with redirect_stdout(io.StringIO()) as said:
            s = read_script(t)
        assert s["lines"][0]["speak"] == "Một." and '"profile" is sent only' in said.getvalue(), said.getvalue()
        (Path(t) / "script.json").write_text(json.dumps({"profile": "# P\n", "per_line": False,
                                                         "lines": [{"say": "Một."}]}), encoding="utf-8")
        with redirect_stdout(io.StringIO()) as said:
            s = read_script(t)
        assert said.getvalue() == "", said.getvalue()
        model, text, style, key = gemini_prompt({**s, "voice": "Iapetus"})
        assert text == "# P\nMột." and style is None and len(key) == 12, (text, style)
        b = generate_request("Iapetus", text)
        assert b["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Iapetus"
    print("make_voice selftest ok")


def interaction(data=b"RIFFfake", mime="audio/wav"):
    """An Interactions API answer with one audio step, as the live API returned it 15/12/2026."""
    return {"id": "v1_x", "status": "completed", "object": "interaction", "steps": [
        {"type": "model_output", "content": [{"type": "audio", "mime_type": mime,
                                              "data": base64.b64encode(data).decode()}]}]}


def selftest_gemini_call():
    """gemini_call with the API key transport against a fake urlopen: the Interactions body, retry on 429 and 5xx,
    stop on 400, stop at once on a daily quota, WAV and PCM answers, no audio."""
    import io, tempfile, time, urllib.error
    g = globals()
    real_open, real_sleep, real_ff = urllib.request.urlopen, time.sleep, g["ffmpeg"]
    calls, slept, ff_args = [], [], []
    key = {"kind": "key", "key": "KEY", "label": "k"}

    def http(code, body):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(json.dumps(body).encode()))

    def fake_ffmpeg(*args):
        ff_args.append(args)
        Path(args[-1]).write_bytes(b"RIFFconverted")

    def serve(*replies):
        it = iter(replies)

        def urlopen(req, timeout=None):
            calls.append((req.full_url, req.get_header("X-goog-api-key"), req.get_method(), json.loads(req.data)))
            r = next(it)
            if isinstance(r, Exception):
                raise r
            return io.BytesIO(json.dumps(r).encode())
        urllib.request.urlopen = urlopen

    urllib.request.urlopen, time.sleep, g["ffmpeg"] = None, slept.append, fake_ffmpeg
    try:
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "take-1.wav"
            serve(http(429, {"error": {"details": [{"retryDelay": "7s"}]}}), http(503, {}), interaction())
            gemini_call("m-tts", "Iapetus", "Xin chào", "calm narrator", key, out)
            assert out.read_bytes() == b"RIFFfake" and not out.with_suffix(".part").exists()
            assert slept == [8, 20] and len(calls) == 3, (slept, calls)  # API delay + 1, then 10 * attempt
            url, k, method, body = calls[0]
            assert url == INTERACTIONS and k == "KEY" and method == "POST", calls[0]
            assert body == {"model": "m-tts", "input": [{"type": "user_input", "content": [
                {"type": "text", "text": "Xin chào",
                 "annotations": [{"type": "speech_metadata", "style": "calm narrator"}]}]}],
                "response_format": {"type": "audio"},
                "generation_config": {"speech_config": [{"voice": "Iapetus"}]}}, body
            # a profile script: generateContent, PCM answer in candidates[].content.parts[].inlineData
            serve({"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;codec=pcm;rate=24000",
                                                                          "data": base64.b64encode(b"pcm").decode()}}]}}]})
            gemini_call("m-tts", "Iapetus", "# P\nXin chào", None, key, out, generate=True)
            assert calls[-1][0] == generate_url("m-tts") and calls[-1][3] == generate_request("Iapetus", "# P\nXin chào")
            assert out.read_bytes() == b"RIFFconverted" and ff_args[-1][3] == "24000", ff_args[-1]
            serve(interaction())
            gemini_call("m", "v", "Xin chào", "", key, out)  # no style: no annotations, the text alone
            assert calls[-1][3]["input"][0]["content"][0] == {"type": "text", "text": "Xin chào"}, calls[-1]

            out2 = Path(t) / "take-2.wav"
            serve(interaction(b"\0\0" * 10, "audio/l16;rate=24000"))
            gemini_call("m", "v", "p", "", key, out2)
            assert out2.read_bytes() == b"RIFFconverted" and "24000" in ff_args[-1] and not out2.with_suffix(".pcm").exists()

            quota = {"error": {"message": "Rate limit exceeded for model m (limit: 10 requests per day on Free Tier). "
                                          "Please retry in 13h54m27s or upgrade", "code": "too_many_requests"}}
            for replies, want, n in (((http(400, {"error": {"message": "bad voice"}}),), "bad voice", 1),  # no retry
                                     (({"status": "failed", "steps": []},), "no audio", 1),
                                     ((http(500, {}),) * 4, "HTTP 500", 4),  # 5xx: 3 retries, then give up
                                     ((http(429, quota),), "longer than", 1),  # daily quota: no 14 h sleep
                                     ((quota,), "too_many_requests", 1),  # the same error in a 200 body
                                     ((OSError("offline"),), "offline", 1)):
                calls.clear(), slept.clear()
                serve(*replies)
                try:
                    gemini_call("m", "v", "p", "", key, Path(t) / "bad.wav")
                    raise AssertionError(f"no GeminiError for {want}")
                except GeminiError as e:
                    assert want in str(e), (want, e)
                assert not (Path(t) / "bad.wav").exists() and len(calls) == n, (want, len(calls))
                assert all(s <= MAX_WAIT for s in slept), slept
    finally:
        urllib.request.urlopen, time.sleep, g["ffmpeg"] = real_open, real_sleep, real_ff


def selftest_composio():
    """gemini_transport picks key, then composio, then None; gemini_call through a fake `composio proxy`."""
    import tempfile, time, types
    g = globals()
    real = {k: g[k] for k in ("subprocess", "shutil", "gemini_key")}
    real_sleep = time.sleep
    runs, bodies, plan = [], [], []
    conns = {"gemini": [{"status": "EXPIRED", "word_id": "gemini_old"}, {"status": "ACTIVE", "word_id": "gemini_ok"}]}

    def run(cmd, **kw):
        runs.append(cmd)
        if cmd[1:3] == ["connections", "list"]:
            return types.SimpleNamespace(returncode=0, stdout=json.dumps(conns), stderr="")
        if "-d" in cmd:
            bodies.append(json.loads(Path(cmd[cmd.index("-d") + 1][1:]).read_text(encoding="utf-8")))
        rc, out, err = plan.pop(0)
        return types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)

    g["subprocess"] = types.SimpleNamespace(run=run, SubprocessError=subprocess.SubprocessError)
    g["shutil"] = types.SimpleNamespace(which=lambda name: "/bin/composio" if name == "composio" else None)
    time.sleep = lambda s: None
    try:
        g["gemini_key"] = lambda: "KEY"
        assert gemini_transport()["kind"] == "key" and runs == [], runs  # a key wins, composio is not asked
        g["gemini_key"] = lambda: None
        tr = gemini_transport()
        assert tr["kind"] == "composio" and tr["account"] == "gemini_ok" and runs[-1][1:] == [
            "connections", "list", "--toolkit", "gemini"], (tr, runs)
        conns["gemini"] = [{"status": "EXPIRED", "word_id": "gemini_old"}]
        assert gemini_transport() is None  # no ACTIVE connection
        conns.clear()
        assert gemini_transport() is None  # toolkit missing from the list
        g["shutil"] = types.SimpleNamespace(which=lambda name: None)
        assert gemini_transport() is None  # no composio CLI

        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "take-1.wav"
            runs.clear()
            plan[:] = [(0, json.dumps(interaction(b"RIFFvia-composio")), "")]
            gemini_call("m-tts", "vi-vn-tutor-6", "Xin chào", "calm", tr, out)
            cmd = runs[0]
            assert cmd[:7] == ["/bin/composio", "proxy", INTERACTIONS, "--toolkit", "gemini", "-X", "POST"], cmd
            assert cmd[cmd.index("--account") + 1] == "gemini_ok" and "Content-Type: application/json" in cmd, cmd
            assert not Path(cmd[cmd.index("-d") + 1][1:]).exists(), cmd  # the body file is removed
            assert bodies[0]["generation_config"]["speech_config"] == [{"voice": "vi-vn-tutor-6"}], bodies[0]
            assert bodies[0]["input"][0]["content"][0]["text"] == "Xin chào" and out.read_bytes() == b"RIFFvia-composio"

            quota = json.dumps({"error": {"message": "limit: 10 requests per day. Please retry in 13h54m27s",
                                          "code": "too_many_requests"}})
            busy = json.dumps({"error": {"message": "overloaded", "code": "unavailable"}})
            for replies, want, n in ((((0, quota, ""),), "longer than", 1),  # composio exits 0 on an API error
                                     (((0, busy, ""), (0, json.dumps(interaction()), "")), None, 2),  # retried
                                     (((1, "", "\x1b[41mToolRouterSessionCreateError\x1b[0m"),), "exit 1", 1),
                                     (((0, "<html>", ""),), "not JSON", 1)):
                runs.clear()
                plan[:] = list(replies)
                try:
                    gemini_call("m", "v", "p", "", tr, Path(t) / "c.wav")
                    assert want is None, f"no GeminiError for {want}"
                except GeminiError as e:
                    assert want and want in str(e) and "\x1b" not in str(e), (want, e)
                assert len(runs) == n and not plan, (want, runs)
            runs.clear()
            plan[:] = [(0, json.dumps({"voices": [{"id": "a"}], "next_page_token": "p2"}), "")]
            assert api_json(tr, "GET", "https://x/v1beta/voices?page_size=1")["voices"] == [{"id": "a"}]
            assert "-d" not in runs[0] and runs[0][runs[0].index("-X") + 1] == "GET", runs[0]  # a GET sends no body
    finally:
        g.update(real)
        time.sleep = real_sleep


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
            a, lines, words, sc = per_line(d, s, lambda: None, "vi", "w")
            assert len(runs) == 4 and "es-ES-ElviraNeural" in runs[2], runs  # 1 retry + 3 lines
            assert [L["start"] for L in lines] == [0.0, 2.0, 2.9] and lines[0]["end"] == 1.0, lines  # pause capped at 1
            assert lines[1]["heard"] == 1.0 and abs(len(a) / RATE - 3.9) < 0.01, (lines, len(a) / RATE)
            assert sc == 1.0 and len(list((d / "work" / "takes").glob("edge-*.mp3"))) == 3
            assert not list((d / "work" / "takes").glob("*.part"))
            runs.clear()
            g["transcribe"] = lambda m, a, lang: (_ for _ in ()).throw(AssertionError("Whisper asked again"))
            per_line(d, s, lambda: None, "vi", "w")
            assert runs == [], runs  # every line cached by text and voice, every Whisper result by file
    finally:
        g.update(real)
        time.sleep = real_sleep


def selftest_gemini_lines():
    """gemini_lines against a fake urlopen that answers WAV tones, real ffmpeg, and a fake Whisper that hears a take
    by its length: takes per line, retake on mismatch with a limit, lang, voice and style override, slow repeat, cache,
    a quota that stops the retakes, the no-transport path with one request body per line, and the listening sheet."""
    import io, tempfile, urllib.error
    np, sf = np_sf()
    g = globals()
    real = {k: g[k] for k in ("transcribe", "gemini_transport", "whisper")}
    key = lambda: {"kind": "key", "key": "KEY", "label": "k"}
    real_open = urllib.request.urlopen
    calls, heard_calls, plan = [], [], []
    # a take of this many seconds is heard as this text
    hears = {0.5: "sai hết rồi", 0.7: "Một hai", 0.9: "Ba bốn", 0.6: "Vater", 0.4: "Năm sáu"}

    def wav(sec):
        b = io.BytesIO()
        sf.write(b, (0.3 * np.sin(np.arange(int(24000 * sec)) * 2 * np.pi * 220 / 24000)).astype("float32"), 24000,
                 format="WAV", subtype="PCM_16")
        return b.getvalue()

    def urlopen(req, timeout=None):
        body = json.loads(req.data)
        part = body["input"][0]["content"][0]
        calls.append((body["generation_config"]["speech_config"][0]["voice"], part["text"],
                      (part.get("annotations") or [{}])[0].get("style")))
        nxt = plan.pop(0)
        if nxt == "quota":
            raise urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(json.dumps({"error": {
                "message": "limit: 10 requests per day. Please retry in 13h54m27s", "code": "too_many_requests"}}).encode()))
        return io.BytesIO(json.dumps(interaction(wav(nxt))).encode())

    def fake_transcribe(m, a, lang):
        sec = round(len(a) / RATE, 1)
        heard_calls.append((sec, lang))
        return [{"w": w, "s": 0.05 + i * 0.1, "e": 0.1 + i * 0.1} for i, w in enumerate(hears[sec].split())]

    g["transcribe"], g["whisper"], urllib.request.urlopen = fake_transcribe, lambda name: None, urlopen
    try:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "work" / "takes").mkdir(parents=True)
            s = {"engine": "gemini", "voice": "Iapetus", "style": "narrator from Hanoi",
                 "gap": 0.4, "lines": [{"say": "Một hai.", "speak": "Một hai."},
                                        {"say": "Ba 4.", "speak": "Ba bốn."},
                                        {"say": "Vater", "speak": "Vater", "lang": "de", "voice": "Kore",
                                         "slow_repeat": 0.75}]}
            # 2 takes per line first: line 1 wrong then right, line 2 wrong twice, line 3 native twice;
            # then line 2 is retaken once and the retake is right
            plan[:] = [0.5, 0.7, 0.5, 0.5, 0.6, 0.6, 0.9]
            a, lines, words, sc = gemini_lines(d, s, "vi", 2, key, lambda: None, "w")
            assert len(calls) == 7 and not plan, (len(calls), plan)
            assert calls[0] == ("Iapetus", "Một hai.", "narrator from Hanoi"), calls[0]  # text exactly "speak"
            assert calls[4][:2] == ("Kore", "Vater") and "native German speaker" in calls[4][2], calls[4]
            assert "Hanoi" not in calls[4][2], calls[4]  # the Vietnamese accent style is not sent with a German word
            assert calls[6] == calls[2], calls[6]  # the retake repeats the request of line 2
            assert (0.6, "de") in heard_calls and (0.7, "vi") in heard_calls, heard_calls
            assert [L["heard"] for L in lines] == [1.0, 1.0, 1.0] and sc == 1.0, lines
            assert lines[0]["take"].endswith("-2.wav") and lines[1]["take"].endswith("-3.wav"), lines
            assert abs(lines[0]["end"] - 0.7) < 0.03 and abs(lines[1]["start"] - (lines[0]["end"] + 0.4)) < 0.002, lines
            sl = lines[2]["slow"]
            assert abs(sl["start"] - lines[2]["end"] - SLOW_PAUSE) < 0.002, lines[2]
            assert abs((sl["end"] - sl["start"]) - (lines[2]["end"] - lines[2]["start"]) / 0.75) < 0.03, lines[2]
            assert abs(len(a) / RATE - sl["end"]) < 0.002, (len(a) / RATE, sl)
            l1 = [w for w in words if lines[1]["start"] <= w["s"] <= lines[1]["end"]]
            assert [w["w"] for w in l1] == ["Ba", "bốn"] and all({"w", "s", "e"} == set(w) for w in words), words
            ref = sorted(f.name for f in (d / "work" / "takes").glob("gline-*.wav"))
            assert len(ref) == 7, ref

            calls.clear(), heard_calls.clear()  # rerun: every take and every Whisper result comes from the cache
            a2, lines2, _, _ = gemini_lines(d, s, "vi", 2, key, lambda: None, "w")
            assert calls == [] and heard_calls == [] and lines2 == lines and len(a2) == len(a), (calls, heard_calls)

            k0 = line_job(s, s["lines"][0])["key"]  # delete take 1 of line 1, keep take 2: the new take is number 3
            (d / "work" / "takes" / f"gline-{k0}-1.wav").unlink()
            kept = (d / "work" / "takes" / f"gline-{k0}-2.wav").read_bytes()
            calls.clear()
            plan[:] = [0.5]
            gemini_lines(d, s, "vi", 2, key, lambda: None, "w")
            assert len(calls) == 1 and (d / "work" / "takes" / f"gline-{k0}-3.wav").exists(), calls
            assert (d / "work" / "takes" / f"gline-{k0}-2.wav").read_bytes() == kept

            calls.clear()
            s["lines"][1]["speak"] = "Ba bốn!"  # one edited line: only that line is regenerated
            plan[:] = [0.9, 0.9]
            gemini_lines(d, s, "vi", 2, key, lambda: None, "w")
            assert len(calls) == 2 and all(c[1].endswith("Ba bốn!") for c in calls), calls

            calls.clear()  # a line that never matches stops at takes + retakes
            s2 = {"voice": "Iapetus", "retakes": 2, "lines": [{"say": "Năm.", "speak": "Bảy tám."}]}
            plan[:] = [0.4] * 4
            _, l3, _, _ = gemini_lines(d, s2, "vi", 2, key, lambda: None, "w")
            assert len(calls) == 4 and l3[0]["heard"] < 0.8, (len(calls), l3)
            calls.clear()
            gemini_lines(d, s2, "vi", 2, key, lambda: None, "w")
            assert calls == [], calls  # the limit counts the takes on disk, a rerun spends nothing

            calls.clear()  # a daily quota on the first retake: no retake is tried on the next line
            s3 = {"voice": "Iapetus", "lines": [{"say": "Bảy.", "speak": "Bảy tám chín."},
                                                 {"say": "Mười.", "speak": "Mười một."}]}
            plan[:] = [0.4, 0.4, "quota"]
            _, l4, _, _ = gemini_lines(d, s3, "vi", 1, key, lambda: None, "w")
            assert len(calls) == 3 and not plan and len(l4) == 2, (calls, plan)

            where = listening_sheet(d, a, s, lines)
            sheet = (where / "sheet.md").read_text(encoding="utf-8")
            assert sorted(f.name for f in where.glob("*.wav")) == ["01.wav", "02.wav", "03.wav"], list(where.iterdir())
            assert "does not detect accent" in sheet and "| 3 | 03.wav |" in sheet and "| Kore | de | Vater |" in sheet
            assert sf.info(str(where / "03.wav")).duration > sl["end"] - lines[2]["start"], sheet  # slowed copy kept

        with tempfile.TemporaryDirectory() as t:  # no transport: one request per line, then takes dropped in by hand
            d = Path(t)
            (d / "work" / "takes").mkdir(parents=True)
            (d / "script.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
            calls.clear()
            g["gemini_transport"] = lambda: None
            try:
                main(d, None, "w")
                raise AssertionError("main did not stop without a transport")
            except SystemExit as e:
                assert "3 of 3 lines" in str(e) and "gemini-lines.todo.json" in str(e), e
            todo = json.loads((d / "work" / "takes" / "gemini-lines.todo.json").read_text(encoding="utf-8"))
            assert calls == [] and [r["line"] for r in todo] == [1, 2, 3] and todo[2]["voice"] == "Kore", todo
            for r in todo:
                j = line_job(s, s["lines"][r["line"] - 1])
                assert json.loads((d / r["request"]).read_text(encoding="utf-8")) == tts_request(
                    j["model"], j["voice"], j["text"], j["style"]) and r["text"] == j["text"], r
                assert len(r["save_as"]) == 2
            for r, sec in zip(todo, (0.7, 0.9, 0.6)):
                (d / r["save_as"][0]).write_bytes(wav(sec))
            main(d, None, "w", check_accent=True)
            v = json.loads((d / "work" / "voice.json").read_text(encoding="utf-8"))
            assert calls == [] and [L["heard"] for L in v["lines"]] == [1.0, 1.0, 1.0] and "slow" in v["lines"][2], v
            assert not (d / "work" / "takes" / "gemini-lines.todo.json").exists()
            assert not list((d / "work" / "takes").glob("*.request.json")), list((d / "work" / "takes").iterdir())
            assert (d / "work" / "listen" / "sheet.md").exists() and (d / "work" / "voice.wav").exists()
    finally:
        g.update(real)
        urllib.request.urlopen = real_open


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--takes", type=int, help="takes per line (gemini) or per script; default: script.json takes, else 2")
    ap.add_argument("--whisper", default="large-v3-turbo", help="small is faster on a weak machine")
    ap.add_argument("--check-accent", action="store_true",
                    help="also write work/listen/: one wav per line and sheet.md to listen to; Whisper does not "
                         "detect accent, so a human (or agy) marks drift by ear")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if not a.selftest and not a.dir:
        ap.error("give a project dir (or --selftest)")
    if a.selftest:
        selftest()
    else:
        main(a.dir, a.takes, a.whisper, a.check_accent)
        if json.loads((Path(a.dir) / "script.json").read_text(encoding="utf-8")).get("language", "vi") == "vi":
            # a TTS voice can slide from Hanoi to Saigon in the middle of one call; exit 1 stops the next step
            sys.exit(subprocess.run([sys.executable, str(Path(__file__).with_name("check_accent.py")), a.dir]).returncode)
