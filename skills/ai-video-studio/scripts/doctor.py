"""Check a machine before using the ai-video-studio skill.

Usage:
  python doctor.py            table of what is present and what is missing, with the install command for this OS
  python doctor.py --json     the same as JSON
  python doctor.py --selftest offline check of the version and filter parsing

Python packages are looked up in the skill venv ~/.ai-video-studio/venv (made by setup.py), not in the Python that
runs this file. Exit code 0 when every required item is present, 1 otherwise.
"""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import HYPERFRAMES_CLI, NODE_MIN
from setup import HF_SKILLS, PY_MIN, SKILLS_DIR, installed_version  # one definition of the skills and the pin

HERE = Path(__file__).resolve().parent
VENV = Path.home() / ".ai-video-studio" / "venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
FILTERS = {"rubberband": "make_voice.py tempo (speed-up with pitch kept)",
           "subtitles": "edit_video.py subs (burned-in captions)"}
SETUP = f"python3 {HERE / 'setup.py'}" if os.name != "nt" else f"python {HERE / 'setup.py'}"
INSTALL = {
    "ffmpeg": {"linux": "sudo apt install ffmpeg", "darwin": "brew install ffmpeg",
               "win32": "winget install Gyan.FFmpeg"},
    "filter": {"linux": "sudo apt install ffmpeg (the Ubuntu build has librubberband and libass)",
               "darwin": "brew install ffmpeg, then check `ffmpeg -filters` again",
               "win32": "winget install Gyan.FFmpeg (a full build), then check `ffmpeg -filters` again"},
    "node": {"linux": "nvm install 24  (https://github.com/nvm-sh/nvm)", "darwin": "brew install node",
             "win32": "winget install OpenJS.NodeJS.LTS"},
    "yt-dlp": {"linux": "pipx install yt-dlp", "darwin": "brew install yt-dlp", "win32": "winget install yt-dlp.yt-dlp"},
    "venv": {"any": SETUP},
    "python": {"linux": "sudo apt install python3 python3-venv (3.10 or newer)", "darwin": "brew install python",
               "win32": "winget install Python.Python.3.12"},
    "package": {"any": SETUP + "  (installs requirements.txt into the venv)"},
    "browser": {"any": f"{VENV_PY} -m playwright install chromium"},
    "hf-skills": {"any": SETUP + f"  (installs or upgrades the 4 HyperFrames skills to v{HYPERFRAMES_CLI})"},
}


def how(kind):
    table = INSTALL[kind]
    return table.get("any") or table.get(sys.platform) or table["linux"]


def item(name, need, ok, what, version=None, kind=None):
    r = {"name": name, "required": need, "ok": bool(ok), "what": what, "version": version}
    if not ok and kind:
        r["install"] = how(kind)
    return r


def first_line(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except (OSError, IndexError, subprocess.SubprocessError):
        return None


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3])


def has_filters(listing):
    """Filter names in the output of `ffmpeg -filters` (lines like ' ..C rubberband   A->A  ...')."""
    return {m.group(1) for m in re.finditer(r"^\s*[.A-Z|]{3}\s+(\w+)\s", listing, re.M)}


def node_bin():
    found = shutil.which("node")
    if found:
        return found
    nvm = sorted((Path.home() / ".nvm" / "versions" / "node").glob("v*/bin/node"), key=lambda p: vtuple(p.parts[-3]))
    return str(nvm[-1]) if nvm else None


def packages(names):
    """{name: version or None} for import names, looked up in the venv Python (or this one when there is no venv)."""
    py = str(VENV_PY) if VENV_PY.exists() else sys.executable
    code = ("import importlib.util as u, importlib.metadata as m, json, sys\n"
            "out = {}\n"
            "for imp, dist in json.loads(sys.argv[1]):\n"
            "    try: out[imp] = m.version(dist) if u.find_spec(imp) else None\n"
            "    except Exception: out[imp] = 'present' if u.find_spec(imp) else None\n"
            "print(json.dumps(out))")
    try:
        r = subprocess.run([py, "-c", code, json.dumps(names)], capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {imp: None for imp, _ in names}


def key(env, file, what, where):
    f = Path.home() / file
    ok = bool(os.environ.get(env)) or (f.exists() and f.read_text(encoding="utf-8", errors="replace").strip())
    r = item(env, False, ok, what)
    if not ok:
        r["install"] = f"{where}, then set {env} or write it to ~/{file}"
    return r


def skill_item(name, root):
    """One HyperFrames skill: present, and at the pinned version when setup.py installed it."""
    present, have = (root / name / "SKILL.md").exists(), installed_version(root / name)
    r = item(f"skill {name}", False, present and have in (None, HYPERFRAMES_CLI),
             f"HyperFrames skill, pinned CLI {HYPERFRAMES_CLI}",
             have or ("own copy, version unknown" if present else None), "hf-skills")
    if present and have and have != HYPERFRAMES_CLI:
        r["what"] = f"installed v{have}, the plugin pins v{HYPERFRAMES_CLI}"
    return r


def collect():
    v = sys.version_info
    pmin = ".".join(map(str, PY_MIN))
    out = [item("python", True, v >= PY_MIN, f"Python {pmin}+ to run the scripts", f"{v.major}.{v.minor}.{v.micro}",
                "python")]
    out.append(item("venv", True, VENV_PY.exists(), f"skill venv {VENV}", str(VENV_PY) if VENV_PY.exists() else None,
                    "venv"))
    pk = packages([("numpy", "numpy"), ("soundfile", "soundfile"), ("faster_whisper", "faster-whisper"),
                   ("edge_tts", "edge-tts"), ("playwright", "playwright"), ("requests", "requests")])
    for imp, need, what in (("numpy", True, "audio math of make_voice.py"),
                            ("soundfile", True, "writes voice.wav in make_voice.py"),
                            ("faster_whisper", True, "word timing in make_voice.py, edit_video.py, measure_video.py"),
                            ("edge_tts", False, "free voice engine edge of make_voice.py"),
                            ("playwright", False, "grab_web.py screenshots of real pages"),
                            ("requests", False, "fetch_stock.py and generate_image_cf.py")):
        out.append(item(imp, need, pk.get(imp), what, pk.get(imp), "package"))
    ff = first_line(["ffmpeg", "-version"])
    out.append(item("ffmpeg", True, ff, "cut, join, mix, export", (re.search(r"version (\S+)", ff or "") or [0, None])[1],
                    "ffmpeg"))
    out.append(item("ffprobe", True, first_line(["ffprobe", "-version"]), "measure size and duration", None, "ffmpeg"))
    try:
        listing = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True,
                                 timeout=30).stdout if ff else ""
    except (OSError, subprocess.SubprocessError):
        listing = ""
    got = has_filters(listing)
    for f, what in FILTERS.items():
        out.append(item(f"ffmpeg filter {f}", True, f in got, what, None, "filter"))
    nb = node_bin()
    nv = first_line([nb, "--version"]) if nb else None
    out.append(item("node", False, nv and vtuple(nv)[:2] >= NODE_MIN,
                    f"HyperFrames render, Node {'.'.join(map(str, NODE_MIN))}+", nv, "node"))
    if nv and vtuple(nv)[:2] < NODE_MIN:
        out[-1]["install"] = f"found {nv}, need {'.'.join(map(str, NODE_MIN))}+: {how('node')}"
    for s in HF_SKILLS:
        out.append(skill_item(s, SKILLS_DIR))
    browser = (any(shutil.which(b) for b in ("msedge", "microsoft-edge", "google-chrome", "chrome", "chromium"))
               or any((Path.home() / ".cache" / "ms-playwright").glob("chromium-*"))
               or any((Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright").glob("chromium-*")))
    out.append(item("browser for grab_web.py", False, browser, "Edge, Chrome or Playwright Chromium", None, "browser"))
    out.append(item("yt-dlp", False, first_line(["yt-dlp", "--version"]), "download reference videos to study",
                    first_line(["yt-dlp", "--version"]), "yt-dlp"))
    out.append(key("GEMINI_API_KEY", ".gemini_key", "Gemini TTS engine and the Gemini API route",
                   "get a key at https://aistudio.google.com/apikey"))
    out.append(key("PEXELS_API_KEY", ".pexels_key", "free stock photos and clips (fetch_stock.py)",
                   "register at https://www.pexels.com/api/"))
    out.append(key("CLOUDFLARE_ACCOUNT_ID", ".cloudflare_account", "account of the Workers AI token below",
                   "copy the Account ID from https://dash.cloudflare.com"))
    out.append(key("CLOUDFLARE_API_TOKEN", ".cloudflare_token", "free images on Workers AI (generate_image_cf.py)",
                   "make a token with Workers AI rights at https://dash.cloudflare.com"))
    return out


ROUTES = {
    "voice and captions": ["venv", "numpy", "soundfile", "faster_whisper", "ffmpeg filter rubberband"],
    "HyperFrames render": ["node"] + [f"skill {s}" for s in HF_SKILLS],
    "edit an existing video": ["faster_whisper", "ffmpeg filter subtitles"],
    "web cards": ["playwright", "browser for grab_web.py"],
}


def table(rows):
    print(f"ai-video-studio doctor, platform {sys.platform}, Python {sys.executable}\n")
    w = max(len(r["name"]) for r in rows)
    for r in rows:
        mark = "ok" if r["ok"] else ("MISSING" if r["required"] else "missing")
        print(f"  {mark:<7}  {r['name']:<{w}}  {'required' if r['required'] else 'optional'}  {r['version'] or ''}")
        if not r["ok"]:
            print(f"           {r['what']}\n           install: {r.get('install', 'see the docs')}")
    ok = {r["name"] for r in rows if r["ok"]}
    print()
    for route, need in ROUTES.items():
        miss = [n for n in need if n not in ok]
        print(f"{route}: {'ready' if not miss else 'missing ' + ', '.join(miss)}")
    bad = [r["name"] for r in rows if r["required"] and not r["ok"]]
    print("\nall required items present" if not bad else f"\nMISSING required: {', '.join(bad)}")
    return 1 if bad else 0


def selftest():
    listing = (" T.. = Timeline support\n ------\n ..C rubberband        A->A       Apply time-stretching.\n"
               " ... subtitles         V->V       Render text subtitles.\n |-> anullsink  A->|  null\n")
    assert {"rubberband", "subtitles"} <= has_filters(listing) and "Timeline" not in has_filters(listing)
    assert vtuple("v22.19.0")[:2] >= NODE_MIN and vtuple("v22.12.1")[:2] < NODE_MIN and vtuple("v24.16.0") == (24, 16, 0)
    r = item("x", True, None, "thing", kind="ffmpeg")
    assert r["ok"] is False and r["install"] == how("ffmpeg") and "install" not in item("y", True, "1.0", "t", kind="ffmpeg")
    assert all(k in INSTALL[c] for c in ("ffmpeg", "filter", "node", "yt-dlp", "python")
               for k in ("linux", "darwin", "win32"))
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        for n, pin in (("a", HYPERFRAMES_CLI), ("b", "0.0.1"), ("c", None)):
            (root / n).mkdir()
            (root / n / "SKILL.md").write_text(f"plugin-cli.mjs --cli-version {pin} <command>" if pin else "mine",
                                               encoding="utf-8")
        a, b, c, d = (skill_item(n, root) for n in "abcd")
        assert a["ok"] and a["version"] == HYPERFRAMES_CLI and c["ok"] and "unknown" in c["version"], (a, c)
        assert not b["ok"] and "v0.0.1" in b["what"] and "setup.py" in b["install"], b  # a raised pin: reinstall
        assert not d["ok"] and d["version"] is None, d
    assert set(n for need in ROUTES.values() for n in need) <= {r["name"] for r in collect()}, "route names drifted"
    print("doctor selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    rows = collect()
    if a.json:
        bad = [r["name"] for r in rows if r["required"] and not r["ok"]]
        print(json.dumps({"platform": sys.platform, "ready": not bad, "missing_required": bad, "items": rows},
                         ensure_ascii=False, indent=1))
        return 1 if bad else 0
    return table(rows)


if __name__ == "__main__":
    sys.exit(main())
