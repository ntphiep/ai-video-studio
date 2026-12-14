"""List Gemini TTS voices (30 prebuilt plus the Extended Voice Library) and optionally render one short sample each.

Usage:
  python list_voices.py --lang vi-VN [--gender male] [--pitch low] [--search calm] [--limit 20] [--json]
  python list_voices.py --lang vi-VN --gender male --sample "Xin chào, đây là giọng thử." --limit 3 [--out DIR]
  python list_voices.py --selftest

Reads GET /v1beta/voices (filters language_code, gender, pitch, search, type; every filter flag can repeat, values of
one flag are OR, different flags are AND), following next_page_token until --limit voices or the last page.
Output: a table of id, gender, pitch, language, persona and description, or the raw voice objects with --json.
The id column is what script.json "voice" takes in make_voice.py.

--sample TEXT renders TEXT once per listed voice through the Interactions API (POST /v1beta/interactions, model
from --model, default TTS in config.py, style from --style, default the narration style of the language in
make_voice.py) into --out (default ./voice-samples) as <id>.wav; a file already there is kept, not paid for twice.
--limit caps the samples (default 3 with --sample): each sample is one TTS call, and the free tier of
gemini-3.8-flash-tts allowed 10 calls a day on 15/12/2026. A call that fails (a daily quota) stops the run.

Transport, the same as make_voice.py: GEMINI_API_KEY or ~/.gemini_key with urllib, else `composio proxy --toolkit
gemini` when the composio CLI is on PATH and its gemini toolkit is connected. The run prints which one it used.
"""
import argparse, io, json, shutil, sys, urllib.parse, wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_voice as mv  # transport, API call and TTS request live there, one copy for both scripts
from config import TTS

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
VOICES = "https://generativelanguage.googleapis.com/v1beta/voices"
PAGE_MAX = 1000  # page_size maximum in the doc


def voices_url(filters, page_size, token=None):
    q = [(k, v) for k, vals in filters for v in vals]
    q += [("page_size", page_size)] + ([("page_token", token)] if token else [])
    return VOICES + "?" + urllib.parse.urlencode(q)


def list_voices(tr, filters, limit=None):
    """Voice objects matching the filters, every page followed until limit voices or no next_page_token."""
    out, token = [], None
    while True:
        size = min(PAGE_MAX, limit - len(out)) if limit else PAGE_MAX
        resp = mv.api_json(tr, "GET", voices_url(filters, size, token))
        out += resp.get("voices") or []
        token = resp.get("next_page_token")
        if not token or (limit and len(out) >= limit):
            return out[:limit] if limit else out


def table(voices, width=None):
    width = width or max(shutil.get_terminal_size((110, 20)).columns, 80)
    cols = ("id", "gender", "pitch", "language_code", "persona")
    rows = [[str(v.get(c, "")) for c in cols] + [str(v.get("description", ""))] for v in voices]
    head = ["id", "gender", "pitch", "lang", "persona", "description"]
    w = [max([len(head[i])] + [len(r[i]) for r in rows]) for i in range(4)]
    w.append(min(max([len(head[4])] + [len(r[4]) for r in rows]), 34))
    rest = max(width - sum(w) - 2 * len(w), 20)
    fit = lambda x, n: x if len(x) <= n else x[: n - 3] + "..."
    lines = ["  ".join(fit(h, n).ljust(n) for h, n in zip(head, w + [rest])).rstrip()]
    lines += ["  ".join(fit(c, n).ljust(n) for c, n in zip(r, w + [rest])).rstrip() for r in rows]
    return "\n".join(lines) + f"\n{len(voices)} voices"


def wav_seconds(path):
    try:
        with wave.open(str(path)) as f:
            return f.getnframes() / f.getframerate()
    except (wave.Error, EOFError, OSError):
        return None


def default_style(langs):
    primary = {x.split("-")[0].lower() for x in langs}
    return mv.STYLES.get(primary.pop(), "") if len(primary) == 1 else ""


def samples(tr, voices, text, out, model, style):
    """One take of text per voice into out/<id>.wav; returns [(id, path or None, seconds or reason)]."""
    out.mkdir(parents=True, exist_ok=True)
    todo = {v["id"] for v in voices if not (out / f"{v['id']}.wav").exists()}
    print(f"{len(todo)} TTS calls to {model} ({len(voices) - len(todo)} samples already in {out})", flush=True)
    res = []
    for v in voices:
        f = out / f"{v['id']}.wav"
        if v["id"] in todo:
            try:
                mv.gemini_call(model, v["id"], text, style, tr, f)
            except mv.GeminiError as e:
                print(f"{v['id']}: failed, stopping: {e}", flush=True)
                res.append((v["id"], None, str(e)))
                break
        res.append((v["id"], f, wav_seconds(f)))
        print(f"{v['id']}: {f} {res[-1][2] or 0:.2f} s", flush=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", action="append", default=[], help="language_code, for example vi-VN; repeatable")
    ap.add_argument("--gender", action="append", default=[], help="female, male or neutral; repeatable")
    ap.add_argument("--pitch", action="append", default=[], help="low, medium or high; repeatable")
    ap.add_argument("--search", help="substring of display_name or description")
    ap.add_argument("--type", action="append", default=[], help="prebuilt, prompted or replicated; repeatable")
    ap.add_argument("--limit", type=int, help="at most this many voices (default: all; 3 with --sample)")
    ap.add_argument("--json", action="store_true", help="print the voice objects as JSON")
    ap.add_argument("--sample", metavar="TEXT", help="render TEXT once per listed voice")
    ap.add_argument("--out", default="voice-samples", help="folder of the samples (default ./voice-samples)")
    ap.add_argument("--model", default=TTS, help=f"TTS model of the samples (default {TTS})")
    ap.add_argument("--style", help="speech_metadata style of the samples (default: narration style of --lang)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    tr = mv.gemini_transport()
    print("gemini transport: " + (tr["label"] if tr else "none"), file=sys.stderr, flush=True)
    if not tr:
        sys.exit("no GEMINI_API_KEY, no ~/.gemini_key and no connected composio gemini toolkit "
                 "(composio link gemini)")
    filters = [(k, v) for k, v in (("language_code", a.lang), ("gender", a.gender), ("pitch", a.pitch),
                                   ("type", a.type), ("search", [a.search] if a.search else [])) if v]
    limit = a.limit or (3 if a.sample else None)
    try:
        voices = list_voices(tr, filters, limit)
    except mv.GeminiError as e:
        sys.exit(f"voice list failed: {e}")
    print(json.dumps(voices, ensure_ascii=False, indent=1) if a.json else table(voices))
    if a.sample:
        style = a.style if a.style is not None else default_style(a.lang)
        res = samples(tr, voices, a.sample, Path(a.out), a.model, style)
        if any(p is None for _, p, _ in res):
            return 1
    return 0


def selftest():
    """Paging, filters, limit, table and JSON output, samples with a cache and a stop on quota: fake transport."""
    import contextlib, tempfile
    real = {k: getattr(mv, k) for k in ("api_once", "gemini_transport")}
    urls, posts = [], []
    page1 = {"voices": [{"id": "vi-vn-tutor-6", "gender": "male", "pitch": "low", "language_code": "vi-VN",
                         "persona": "Patient Tutor", "description": "x" * 200}, {"id": "Iapetus", "gender": "male"}],
             "next_page_token": "T2"}
    page2 = {"voices": [{"id": "vi-vn-advisor-2", "gender": "male", "pitch": "low"}]}
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(24000), w.writeframes(b"\0\0" * 12000)
    audio = b.getvalue()
    quota = {"error": {"message": "limit: 10 requests per day. Please retry in 13h54m27s", "code": "too_many_requests"}}

    def api_once(tr, method, url, body):
        if method == "GET":
            urls.append(url)
            return page2 if "page_token=T2" in url else page1
        posts.append(body)
        if body["generation_config"]["speech_config"][0]["voice"] == "vi-vn-advisor-2":
            raise mv.api_error(None, quota)
        return mv.interaction(audio)

    mv.api_once = api_once
    mv.gemini_transport = lambda: {"kind": "key", "key": "K", "label": "fake key"}
    try:
        filters = [("language_code", ["vi-VN"]), ("gender", ["male", "female"])]
        got = list_voices(mv.gemini_transport(), filters)
        assert [v["id"] for v in got] == ["vi-vn-tutor-6", "Iapetus", "vi-vn-advisor-2"] and len(urls) == 2, urls
        q = urllib.parse.parse_qs(urllib.parse.urlparse(urls[0]).query)
        assert q == {"language_code": ["vi-VN"], "gender": ["male", "female"], "page_size": ["1000"]}, q
        assert "page_token=T2" in urls[1], urls
        urls.clear()
        assert len(list_voices(mv.gemini_transport(), filters, limit=2)) == 2 and len(urls) == 1, urls
        assert "page_size=2" in urls[0], urls  # the limit is asked of the API, not only cut here
        t = table(got, 110)
        assert t.splitlines()[0].startswith("id") and "vi-vn-tutor-6" in t and "..." in t and t.endswith("3 voices")
        assert all(len(x) <= 110 for x in t.splitlines()), t
        assert default_style(["vi-VN"]) == mv.STYLES["vi"] and default_style(["vi-VN", "es-ES"]) == ""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as said:
            res = samples(mv.gemini_transport(), got, "Xin chào.", Path(d), "m-tts", "calm")
            assert [r[0] for r in res] == ["vi-vn-tutor-6", "Iapetus", "vi-vn-advisor-2"], res
            assert abs(res[0][2] - 0.5) < 1e-6 and res[2][1] is None and "longer than" in res[2][2], res
            assert [p["input"][0]["content"][0]["text"] for p in posts] == ["Xin chào."] * 3, posts
            assert posts[0]["input"][0]["content"][0]["annotations"][0]["style"] == "calm", posts[0]
            posts.clear()
            samples(mv.gemini_transport(), got[:2], "Xin chào.", Path(d), "m-tts", "calm")
            assert posts == [], posts  # samples on disk are kept, nothing is paid for twice
            assert "0 TTS calls to m-tts (2 samples already in" in said.getvalue(), said.getvalue()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            assert main(["--lang", "vi-VN", "--json", "--limit", "1"]) == 0
        assert json.loads(said.getvalue())[0]["id"] == "vi-vn-tutor-6", said.getvalue()
    finally:
        for k, v in real.items():
            setattr(mv, k, v)
    print("list_voices selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
