"""Start a video project folder from a template of the skill.

Usage:
  python new_project.py <template> <project dir> [--title TEXT] [--engine edge|gemini|file] [--voice NAME] [--lang vi]
  python new_project.py --list
  python new_project.py --selftest

Templates live in ../assets/templates/<name>/ (short-9x16, explainer-16x9, slideshow).
Copies the template into <project dir> (which must be missing or empty), then adds what the template does not ship:
  assets/fonts/*.ttf      from ../assets/fonts/
  assets/kit/...          the whole ../assets/kit/ folder (kit.js, sfx/, music/, whatever it holds)
  script.json             starter voice lines in the schema make_voice.py and captions_hf.py read, when the template
                          has none; --engine, --voice and --lang given on the command line override the template's
                          script.json (gemini also gets the model of config.py TTS and the default profile of the language)
  meta.json               {"title", "template", "width", "height", "created", "plugin"}
  work/                   make_voice.py writes voice.wav and voice.json here
  assets/vendor/gsap.min.js  GSAP, so a render works offline: index.html then loads it instead of the CDN copy.
                          GSAP is under its own "no charge" license (https://gsap.com/standard-license), not the
                          plugin's MIT, so the repo does not ship it: the first run downloads it from jsDelivr into
                          ~/.ai-video-studio/vendor/ and later runs copy it from there; offline, the CDN line stays.
Any other file the template already holds is never overwritten. The run prints the voice engine in use and the
commands to run next with the venv Python of setup.py.
"""
import argparse, datetime, io, json, os, re, shutil, sys, tempfile, urllib.request
from contextlib import redirect_stderr
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
SKILL = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "assets" / "templates"
SIZES = {"short-9x16": (1080, 1920), "explainer-16x9": (1920, 1080), "slideshow": (1920, 1080)}
VOICES = {"edge": "vi-VN-HoaiMyNeural", "gemini": "Iapetus", "file": None}
VENV_PY = Path.home() / ".ai-video-studio" / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
GSAP_CDN = re.compile(r"https://cdn\.jsdelivr\.net/npm/gsap@([\d.]+)/dist/gsap\.min\.js")
VENDOR = Path.home() / ".ai-video-studio" / "vendor"
SKIP = shutil.ignore_patterns("node_modules", "__pycache__", "renders", "work", "*.mp4", "*.wav", ".DS_Store")


def plugin_version():
    f = SKILL.parent.parent / ".claude-plugin" / "plugin.json"
    try:
        return "ai-video-studio " + json.loads(f.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "ai-video-studio"


def tts_model():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from config import TTS
    return TTS


STARTER_LINES = [
    {"say": "Câu mở đầu, nêu điều người xem được biết.", "speak": "Câu mở đầu, nêu điều người xem được biết."},
    {"say": "Năm 2026.", "speak": "Năm hai nghìn không trăm hai mươi sáu."},
]


def voice_settings(s, engine=None, voice=None, lang=None):
    """s (a script.json dict) with the command-line flags applied; a flag left out keeps what s has. A new engine brings
    its default voice unless --voice is given. A new engine or language resets the voice notes: gemini gets the default
    profile of the language (per_line false) or its style, and the TTS model of config.py; edge and file drop them."""
    old_engine, old_lang = s.get("engine", "gemini"), s.get("language", "vi")
    e, lg = engine or old_engine, lang or old_lang
    head = {k: v for k, v in s.items() if k != "lines"}
    head["engine"], head["language"] = e, lg
    if voice:
        head["voice"] = voice
    elif e != old_engine:
        head.pop("voice", None)
        if VOICES[e]:
            head["voice"] = VOICES[e]
    if e == "gemini":
        if e != old_engine or not head.get("model"):
            head["model"] = tts_model()
        if e != old_engine or lg != old_lang:
            # the channel default: a profile read in one generateContent call (make_voice.py PROFILES), else a style
            from make_voice import PROFILES, STYLES
            for k in ("style", "profile", "per_line", "takes"):
                head.pop(k, None)
            if PROFILES.get(lg):
                head.update(profile=PROFILES[lg], per_line=False, takes=1)
            elif STYLES.get(lg):
                head["style"] = STYLES[lg]
    else:
        for k in ("model", "style", "profile", "per_line", "takes"):
            head.pop(k, None)
    order = ["engine", "language", "voice", "model", "style", "profile", "per_line", "takes"]
    out = {k: head[k] for k in order if k in head}
    out.update({k: v for k, v in head.items() if k not in out})
    if "lines" in s:
        out["lines"] = s["lines"]
    return out


def starter_script(engine, voice, lang):
    base = {"engine": "edge", "language": "vi", "voice": VOICES["edge"], "gap": 0.45, "lines": STARTER_LINES}
    return voice_settings(base, engine, voice, lang)


def compact(s):
    """script.json text with one line per voice line, as the templates ship it."""
    head = json.dumps({k: v for k, v in s.items() if k != "lines"}, ensure_ascii=False, indent=1)
    if "lines" not in s:
        return head + "\n"
    rows = ",\n".join("  " + json.dumps(L, ensure_ascii=False) for L in s["lines"])
    return head[:-2] + (",\n" if len(head) > 3 else "\n") + ' "lines": [\n' + rows + "\n ]\n}\n"


def available(root=None):
    root = root or TEMPLATES
    return sorted(p.name for p in root.iterdir() if p.is_dir()) if root.is_dir() else []


def fetch_url(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ai-video-studio"}), timeout=30).read()


def vendor_gsap(dest, fetch=fetch_url, cache=None):
    """Point index.html of dest at a local GSAP (the CDN version it names), downloading it once into the cache.
    Returns the version made local, or None (no CDN line, or offline: the page keeps the CDN)."""
    page_f = Path(dest) / "index.html"
    page = page_f.read_text(encoding="utf-8") if page_f.exists() else ""
    m = GSAP_CDN.search(page)
    if not m:
        return None
    cache = Path(cache or VENDOR) / f"gsap-{m.group(1)}.min.js"
    if not cache.exists():
        try:
            data = fetch(m.group(0))
        except OSError as e:
            print(f"note: GSAP not downloaded ({e}); index.html keeps the CDN, so render needs the network",
                  file=sys.stderr)
            return None
        if b"GreenSock" not in data[:2000] and b"GSAP" not in data[:2000]:
            print("note: the GSAP download does not look like GSAP; index.html keeps the CDN", file=sys.stderr)
            return None
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.with_suffix(".part").write_bytes(data)
        cache.with_suffix(".part").replace(cache)
    out = Path(dest) / "assets" / "vendor" / "gsap.min.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(cache, out)
    page_f.write_text(page.replace(m.group(0), "assets/vendor/gsap.min.js"), encoding="utf-8", newline="")
    return m.group(1)


def create(template, dest, title=None, engine=None, voice=None, lang=None, root=None, skill=None, gsap=True):
    """Copy one template into dest and add the starter files. engine, voice and lang override the template's
    script.json when given. Returns the list of paths written, relative to dest."""
    root, skill = root or TEMPLATES, skill or SKILL
    src = root / template
    if not src.is_dir():
        names = ", ".join(available(root)) or "none yet"
        raise SystemExit(f"template {template!r} not found in {root} (available: {names})")
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty: pick a new folder")
    shutil.copytree(src, dest, ignore=SKIP, dirs_exist_ok=True)
    extra = [(f, Path("assets/fonts") / f.name) for f in sorted((skill / "assets" / "fonts").glob("*.ttf"))]
    kit = skill / "assets" / "kit"
    extra += [(f, Path("assets/kit") / f.relative_to(kit)) for f in sorted(kit.rglob("*"))
              if f.is_file() and f.name != ".DS_Store" and "__pycache__" not in f.parts]  # sfx are .wav: not SKIP
    for f, rel in extra:
        if not (dest / rel).exists():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest / rel)
    if (dest / "kich-ban.json").exists() and not (dest / "script.json").exists():
        print(f"note: template {template} ships kich-ban.json, the file name of older projects; make_voice.py and "
              "captions_hf.py read script.json, so move its lines into the starter script.json", file=sys.stderr)
    sf = dest / "script.json"
    if not sf.exists():
        sf.write_text(compact(starter_script(engine, voice, lang)), encoding="utf-8")
    elif engine or voice or lang:
        s = voice_settings(json.loads(sf.read_text(encoding="utf-8")), engine, voice, lang)
        sf.write_text(compact(s), encoding="utf-8")
    w, h = SIZES.get(template, (None, None))
    meta = {"title": title or dest.name, "template": template, "width": w, "height": h,
            "created": datetime.date.today().isoformat(), "plugin": plugin_version()}
    (dest / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (dest / "work").mkdir(exist_ok=True)
    if gsap:
        vendor_gsap(dest)
    return sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file())


def selftest():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        root, skill = t / "templates", t / "skill"
        (root / "short-9x16" / "assets").mkdir(parents=True)
        (root / "short-9x16" / "index.html").write_text("<!--CAPTIONS--><!--/CAPTIONS-->", encoding="utf-8")
        (root / "short-9x16" / "assets" / "logo.svg").write_text("<svg/>", encoding="utf-8")
        (root / "short-9x16" / "node_modules").mkdir()
        (root / "slideshow").mkdir()
        (root / "slideshow" / "script.json").write_text('{"lines": []}', encoding="utf-8")
        (skill / "assets" / "fonts").mkdir(parents=True)
        (skill / "assets" / "fonts" / "A.ttf").write_bytes(b"font")
        (skill / "assets" / "kit").mkdir()
        (skill / "assets" / "kit" / "kit.js").write_text("// kit", encoding="utf-8")
        (skill / "assets" / "kit" / "kit.css").write_text("/* kit */", encoding="utf-8")
        (skill / "assets" / "kit" / "sfx").mkdir()
        (skill / "assets" / "kit" / "sfx" / "pop.wav").write_bytes(b"RIFF")
        (skill / "assets" / "kit" / "music").mkdir()
        (skill / "assets" / "kit" / "music" / "bed.m4a").write_bytes(b"m4a")
        (skill / "assets" / "kit" / ".DS_Store").write_bytes(b"junk")

        files = create("short-9x16", t / "p1", title="Demo", root=root, skill=skill, gsap=False)
        assert files == ["assets/fonts/A.ttf", "assets/kit/kit.css", "assets/kit/kit.js", "assets/kit/music/bed.m4a",
                         "assets/kit/sfx/pop.wav", "assets/logo.svg", "index.html", "meta.json", "script.json"], files
        assert (t / "p1" / "work").is_dir() and not (t / "p1" / "node_modules").exists()
        s = json.loads((t / "p1" / "script.json").read_text(encoding="utf-8"))
        assert s["engine"] == "edge" and s["voice"] == "vi-VN-HoaiMyNeural" and all({"say", "speak"} <= set(L)
                                                                                     for L in s["lines"]), s
        assert (t / "p1" / "script.json").read_text(encoding="utf-8").count("\n") == 10, "one line per voice line"
        m = json.loads((t / "p1" / "meta.json").read_text(encoding="utf-8"))
        assert (m["title"], m["template"], m["width"], m["height"]) == ("Demo", "short-9x16", 1080, 1920), m

        (root / "slideshow" / "script.json").write_text(json.dumps(
            {"engine": "edge", "language": "vi", "voice": "vi-VN-HoaiMyNeural", "gap": 0.3,
             "lines": [{"say": "A.", "scene": "p1"}]}), encoding="utf-8")
        create("slideshow", t / "p2", engine="gemini", root=root, skill=skill, gsap=False)
        (root / "explainer-16x9").mkdir()
        (root / "explainer-16x9" / "kich-ban.json").write_text('{"scenes": []}', encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            create("explainer-16x9", t / "p5", root=root, skill=skill, gsap=False)
        assert "kich-ban.json" in err.getvalue() and (t / "p5" / "script.json").exists(), err.getvalue()
        p2 = json.loads((t / "p2" / "script.json").read_text(encoding="utf-8"))  # the flag overrides the template
        assert p2 == {"engine": "gemini", "language": "vi", "voice": "Iapetus", "model": tts_model(),
                      "profile": p2.get("profile"), "per_line": False, "takes": 1, "gap": 0.3,
                      "lines": [{"say": "A.", "scene": "p1"}]} and "#### TRANSCRIPT" in p2["profile"], p2
        create("slideshow", t / "p6", root=root, skill=skill, gsap=False)  # no flag: script.json as shipped
        assert json.loads((t / "p6" / "script.json").read_text(encoding="utf-8"))["engine"] == "edge"
        create("slideshow", t / "p7", engine="gemini", voice="vi-vn-tutor-6", root=root, skill=skill, gsap=False)
        assert json.loads((t / "p7" / "script.json").read_text(encoding="utf-8"))["voice"] == "vi-vn-tutor-6"
        back = voice_settings(p2, "edge")
        assert back["voice"] == "vi-VN-HoaiMyNeural" and "model" not in back and "profile" not in back, back
        en = voice_settings(p2, lang="en")
        assert en["language"] == "en" and "style" not in en and "profile" not in en and en["voice"] == "Iapetus", en
        assert voice_settings(p2, voice="Kore")["profile"] == p2["profile"]  # a new voice keeps the profile
        g = starter_script("gemini", None, "vi")
        assert g["voice"] == "Iapetus" and g["model"] == tts_model() and g["profile"] and g["per_line"] is False, g
        assert "voice" not in starter_script("file", None, "vi")

        for bad in (lambda: create("short-9x16", t / "p1", root=root, skill=skill, gsap=False),     # not empty
                    lambda: create("nope", t / "p3", root=root, skill=skill, gsap=False),           # unknown template
                    lambda: create("x", t / "p4", root=t / "missing", skill=skill)):    # no templates folder yet
            try:
                bad()
                raise AssertionError("expected SystemExit")
            except SystemExit as e:
                assert "not empty" in str(e) or "not found" in str(e), e
        assert not (t / "p3").exists()
    with tempfile.TemporaryDirectory() as t:  # GSAP: downloaded once into the cache, then copied; offline keeps the CDN
        t, got = Path(t), []
        cdn = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"
        for n in ("a", "b", "c"):
            (t / n).mkdir()
            (t / n / "index.html").write_text(f'<script src="{cdn}"></script>', encoding="utf-8")
        fake = lambda url: got.append(url) or b"/*! GSAP 3.15.0 */ var gsap;"
        assert vendor_gsap(t / "a", fake, t / "cache") == "3.15.0" and got == [cdn]
        assert vendor_gsap(t / "b", fake, t / "cache") == "3.15.0" and len(got) == 1  # from the cache
        assert (t / "b" / "index.html").read_text(encoding="utf-8") == '<script src="assets/vendor/gsap.min.js"></script>'
        assert (t / "b" / "assets/vendor/gsap.min.js").read_bytes().startswith(b"/*! GSAP")

        def offline(url):
            raise OSError("no network")
        err = io.StringIO()
        with redirect_stderr(err):
            assert vendor_gsap(t / "c", offline, t / "cache2") is None
        assert cdn in (t / "c" / "index.html").read_text(encoding="utf-8") and "keeps the CDN" in err.getvalue()
        assert vendor_gsap(t / "nothing", fake, t / "cache") is None
    print("new_project selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("template", nargs="?")
    p.add_argument("dir", nargs="?")
    p.add_argument("--title")
    p.add_argument("--engine", choices=("edge", "gemini", "file"),
                   help="voice engine; default: the template's script.json (edge in every template)")
    p.add_argument("--voice", help="default: the template's voice, or vi-VN-HoaiMyNeural (edge), Iapetus (gemini)")
    p.add_argument("--lang", help="language of the voice lines; default: the template's, else vi")
    p.add_argument("--list", action="store_true", help="list the templates and exit")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    if a.list:
        print("\n".join(available()) or f"no templates in {TEMPLATES}")
        return
    if not (a.template and a.dir):
        p.error("give a template and a project dir (or --list)")
    files = create(a.template, a.dir, a.title, a.engine, a.voice, a.lang)
    print(f"project {a.dir} from template {a.template}: {len(files)} files")
    s = json.loads((Path(a.dir) / "script.json").read_text(encoding="utf-8"))
    print(f"voice: engine {s.get('engine', 'gemini')}, voice {s.get('voice', 'recording work/voice-raw.wav')}, "
          f"language {s.get('language', 'vi')}" + ("" if a.engine or a.voice else
                                                   " (the template's; change with --engine gemini --voice Iapetus)"))
    here, py = Path(__file__).resolve().parent, VENV_PY if VENV_PY.exists() else Path(sys.executable)
    print("next: edit script.json, then")
    for cmd in ("make_voice.py", "captions_hf.py"):
        print(f'  "{py}" "{here / cmd}" "{a.dir}"')
    print(f'  "{py}" "{here / "hf.py"}" "{a.dir}" check --json')


if __name__ == "__main__":
    main()
