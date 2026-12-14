#!/usr/bin/env python3
"""Run every offline self-check of the skill and summarize pass or fail.

Usage:
  python selftest.py              (run it with the venv Python: ~/.ai-video-studio/venv/bin/python)
  python selftest.py -v           print the output of passing checks too
  python selftest.py --skip grab_web.py

1. Runs `<script> --selftest` for every script in this folder whose source accepts --selftest, each in its own process.
2. Checks the operation poll loop of generate_video.py in process with a fake HTTP layer: credit is spent the moment a
   video operation is created, so a transient network error must never end the wait early.
3. Checks that faster-whisper decodes an audio file given by path: faster-whisper 1.2.1 passes metadata_errors= to
   av.open, which PyAV 19.0.0 removed, so requirements.txt pins av<19 (the scripts pass numpy arrays, a user's own
   call with a path would fail).
4. Runs `gen_toc.py --check`: every reference over 100 lines carries a table of contents whose line numbers match.
No check calls a paid API. grab_web.py drives a local browser; doctor.py runs local commands only.
Exit code 0 when every check passes, 1 otherwise.
"""
import argparse, io, re, subprocess, sys, time
from contextlib import redirect_stdout
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def scripts_with_selftest():
    """Scripts that parse a quoted "--selftest" flag (a mention in a help line does not count: setup.py prints one)."""
    flag = re.compile(r"""["']--selftest["']""")
    return sorted(p for p in HERE.glob("*.py") if p.name != Path(__file__).name
                  and flag.search(p.read_text(encoding="utf-8")))


def run_script(path, verbose):
    t = time.time()
    try:
        r = subprocess.run([sys.executable, str(path), "--selftest"], capture_output=True, text=True, timeout=600,
                           cwd=HERE, encoding="utf-8", errors="replace")
        ok, out = r.returncode == 0, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        ok, out = False, "timed out after 600 s"
    print(f"  {'PASS' if ok else 'FAIL'}  {path.name}  ({time.time() - t:.1f} s)")
    if out and (verbose or not ok):
        print("\n".join("        " + line for line in out.splitlines()[-25:]))
    return ok


def quiet(fn, *a, **kw):
    b = io.StringIO()
    with redirect_stdout(b):
        r = fn(*a, **kw)
    return r, b.getvalue()


def generate_video_checks():
    """(name, ok, detail) for the poll loop, _get and _retry_delay of generate_video.py."""
    import generate_video as gv
    res = []
    check = lambda name, ok, detail="": res.append((name, bool(ok), detail))
    real_get, real_sleep, real_open = gv._get, gv.time.sleep, gv.urllib.request.urlopen
    gv.time.sleep = lambda s: None
    try:
        script = [(0, {"error": {"message": "getaddrinfo failed"}}), (0, {"error": {"message": "getaddrinfo failed"}}),
                  (500, {"error": {"message": "backend hiccup"}}), (200, {"done": False}),
                  (200, {"done": True, "response": {"video": {"uri": "http://x/v.mp4"}}})]
        n = {"i": 0}

        def scripted(url):
            n["i"] += 1
            return script[min(n["i"] - 1, len(script) - 1)]
        gv._get = scripted
        (st, body), _ = quiet(gv.poll_operation, "operations/a", "K", timeout=600)
        check("poll survives 2 network errors and a 500", st == 200 and body.get("done") is True, f"status {st}")

        gv._get = lambda url: (0, {"error": {"message": "offline for good"}})
        (st, _), _ = quiet(gv.poll_operation, "operations/a", "K", timeout=600)
        check("poll gives up after repeated network errors", st in (0, 504), f"status {st}")

        calls = {"n": 0}

        def bad_request(url):
            calls["n"] += 1
            return 400, {"error": {"message": "bad payload"}}
        gv._get = bad_request
        (st, _), _ = quiet(gv.poll_operation, "operations/a", "K", timeout=600)
        check("poll stops at once on HTTP 400", st == 400 and calls["n"] == 1, f"status {st}, {calls['n']} calls")

        # Google long-running operations end with either `response` or `error`: done plus error is a failure.
        gv._get = lambda url: (200, {"done": True, "error": {"code": 3, "status": "INVALID_ARGUMENT",
                                                              "message": "prompt blocked by the safety filter"}})
        (st, body), _ = quiet(gv.poll_operation, "operations/a", "K", timeout=600)
        check("done with error counts as failure", st == gv.OPERATION_THAT_BAI, f"status {st}")
        decision, said = quiet(gv.handle_error, gv.OPERATION_THAT_BAI, body)
        check("the error message carries the real reason", "safety filter" in said, said[:80])
        check("and the decision is stop, not retry", decision == "stop", repr(decision))

        gv._get = lambda url: (200, {"done": False})
        (st, body), _ = quiet(gv.poll_operation, "operations/xyz", "K", timeout=0.001)
        msg = (body.get("error") or {}).get("message", "")
        check("timeout returns the operation name to ask again", st == 504 and "operations/xyz" in msg, msg[:60])

        gv._get = real_get

        def boom(*a, **kw):
            raise gv.urllib.error.URLError("network down")
        gv.urllib.request.urlopen = boom
        try:
            st, body = gv._get("https://does-not-exist.invalid/x")
            check("_get returns status 0 on a network error", st == 0 and (body.get("error") or {}).get("message"))
        except Exception as e:  # the check is that nothing escapes
            check("_get returns status 0 on a network error", False, f"raised {type(e).__name__}: {e}")
    finally:
        gv._get, gv.time.sleep, gv.urllib.request.urlopen = real_get, real_sleep, real_open

    info = "type.googleapis.com/google.rpc.RetryInfo"
    check("_retry_delay reads 27s", gv._retry_delay({"error": {"details": [{"@type": info, "retryDelay": "27s"}]}}) == 27.0)
    check("_retry_delay without details is None", gv._retry_delay({"error": {}}) is None)
    check("_retry_delay on junk is None", gv._retry_delay({"error": {"details": [{"retryDelay": "abc"}]}}) is None)
    return res


def whisper_path_check():
    """(name, ok, detail): faster_whisper.decode_audio on a 0.1 s WAV file path."""
    import tempfile, wave
    try:
        from faster_whisper import decode_audio
        import av
    except ImportError as e:
        return "faster-whisper decodes a file path", False, f"not installed: {e}"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "tone.wav"
        with wave.open(str(f), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000), w.writeframes(b"\0\0" * 1600)
        try:
            n = len(decode_audio(str(f)))
            return "faster-whisper decodes a file path", n == 1600, f"{n} samples, av {av.__version__}"
        except TypeError as e:
            return ("faster-whisper decodes a file path", False,
                    f"av {av.__version__}: {e}; run setup.py again (requirements.txt pins av<19)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--skip", action="append", default=[], help="script file name to skip, repeatable")
    a = p.parse_args()
    print(f"ai-video-studio selftest with {sys.executable}\n\nscript --selftest")
    results = [(s.name, run_script(s, a.verbose)) for s in scripts_with_selftest() if s.name not in a.skip]
    print("\ngenerate_video.py poll loop (in process)")
    try:
        checks = generate_video_checks()
    except Exception as e:
        checks = [("generate_video checks ran", False, f"{type(e).__name__}: {e}")]
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"  ({detail})"))
    results += [(f"generate_video: {n}", ok) for n, ok, _ in checks]
    name, ok, detail = whisper_path_check()
    print(f"\nfaster-whisper and PyAV (in process)\n  {'PASS' if ok else 'FAIL'}  {name}  ({detail})")
    results.append((name, ok))
    r = subprocess.run([sys.executable, str(HERE / "gen_toc.py"), "--check"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    toc_ok = r.returncode == 0
    print(f"\nreferences table of contents\n  {'PASS' if toc_ok else 'FAIL'}  gen_toc.py --check")
    if not toc_ok:
        print("\n".join("        " + line for line in r.stdout.strip().splitlines()[-15:]))
    results.append(("gen_toc.py --check", toc_ok))
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)} passed, {len(bad)} failed" + ("" if not bad else ": " + ", ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
