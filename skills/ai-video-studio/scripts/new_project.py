"""Start a video project folder from a template of the skill.

Usage:
  python new_project.py <template> <project dir> [--title TEXT] [--engine edge|gemini|file] [--voice NAME] [--lang vi]
  python new_project.py --list
  python new_project.py --selftest

Templates live in ../assets/templates/<name>/ (short-9x16, explainer-16x9, slideshow).
Copies the template into <project dir> (which must be missing or empty), then adds what the template does not ship:
  assets/fonts/*.ttf      from ../assets/fonts/
  assets/kit/...          the whole ../assets/kit/ folder (kit.js, kit.css, sfx/, music/, whatever it holds)
  script.json             starter voice lines in the schema make_voice.py and captions_hf.py read
  meta.json               {"title", "template", "width", "height", "created", "plugin"}
  work/                   make_voice.py writes voice.wav and voice.json here
A file the template already holds is never overwritten.
"""
import argparse, datetime, io, json, shutil, sys, tempfile
from contextlib import redirect_stderr
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
SKILL = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "assets" / "templates"
SIZES = {"short-9x16": (1080, 1920), "explainer-16x9": (1920, 1080), "slideshow": (1920, 1080)}
VOICES = {"edge": "vi-VN-HoaiMyNeural", "gemini": "Iapetus", "file": None}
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


def starter_script(engine, voice, lang):
    s = {"engine": engine, "language": lang}
    if engine != "file":
        s["voice"] = voice or VOICES[engine]
    if engine == "gemini":
        s["model"] = tts_model()
        from make_voice import STYLES  # speech_metadata style; Gemini 3.8 TTS reads the text verbatim
        if STYLES.get(lang):
            s["style"] = STYLES[lang]
    else:
        s["gap"] = 0.45
    s["lines"] = [
        {"say": "Câu mở đầu, nêu điều người xem được biết.", "speak": "Câu mở đầu, nêu điều người xem được biết."},
        {"say": "Năm 2026.", "speak": "Năm hai nghìn không trăm hai mươi sáu."},
    ]
    return s


def available(root=None):
    root = root or TEMPLATES
    return sorted(p.name for p in root.iterdir() if p.is_dir()) if root.is_dir() else []


def create(template, dest, title=None, engine="edge", voice=None, lang="vi", root=None, skill=None):
    """Copy one template into dest and add the starter files. Returns the list of paths written, relative to dest."""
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
    if not (dest / "script.json").exists():
        (dest / "script.json").write_text(json.dumps(starter_script(engine, voice, lang), ensure_ascii=False, indent=1)
                                          + "\n", encoding="utf-8")
    w, h = SIZES.get(template, (None, None))
    meta = {"title": title or dest.name, "template": template, "width": w, "height": h,
            "created": datetime.date.today().isoformat(), "plugin": plugin_version()}
    (dest / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (dest / "work").mkdir(exist_ok=True)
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

        files = create("short-9x16", t / "p1", title="Demo", root=root, skill=skill)
        assert files == ["assets/fonts/A.ttf", "assets/kit/kit.css", "assets/kit/kit.js", "assets/kit/music/bed.m4a",
                         "assets/kit/sfx/pop.wav", "assets/logo.svg", "index.html", "meta.json", "script.json"], files
        assert (t / "p1" / "work").is_dir() and not (t / "p1" / "node_modules").exists()
        s = json.loads((t / "p1" / "script.json").read_text(encoding="utf-8"))
        assert s["engine"] == "edge" and s["voice"] == "vi-VN-HoaiMyNeural" and all({"say", "speak"} <= set(L)
                                                                                     for L in s["lines"]), s
        m = json.loads((t / "p1" / "meta.json").read_text(encoding="utf-8"))
        assert (m["title"], m["template"], m["width"], m["height"]) == ("Demo", "short-9x16", 1080, 1920), m

        create("slideshow", t / "p2", engine="gemini", root=root, skill=skill)
        (root / "explainer-16x9").mkdir()
        (root / "explainer-16x9" / "kich-ban.json").write_text('{"scenes": []}', encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            create("explainer-16x9", t / "p5", root=root, skill=skill)
        assert "kich-ban.json" in err.getvalue() and (t / "p5" / "script.json").exists(), err.getvalue()
        assert json.loads((t / "p2" / "script.json").read_text(encoding="utf-8")) == {"lines": []}  # template wins
        g = starter_script("gemini", None, "vi")
        assert g["voice"] == "Iapetus" and g["model"] == tts_model() and "gap" not in g, g
        assert "voice" not in starter_script("file", None, "vi")

        for bad in (lambda: create("short-9x16", t / "p1", root=root, skill=skill),     # not empty
                    lambda: create("nope", t / "p3", root=root, skill=skill),           # unknown template
                    lambda: create("x", t / "p4", root=t / "missing", skill=skill)):    # no templates folder yet
            try:
                bad()
                raise AssertionError("expected SystemExit")
            except SystemExit as e:
                assert "not empty" in str(e) or "not found" in str(e), e
        assert not (t / "p3").exists()
    print("new_project selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("template", nargs="?")
    p.add_argument("dir", nargs="?")
    p.add_argument("--title")
    p.add_argument("--engine", choices=("edge", "gemini", "file"), default="edge")
    p.add_argument("--voice", help="default: vi-VN-HoaiMyNeural (edge), Iapetus (gemini)")
    p.add_argument("--lang", default="vi")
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
    here = Path(__file__).resolve().parent
    print("next: edit script.json, then")
    print(f"  python {here / 'make_voice.py'} {a.dir}")
    print(f"  python {here / 'captions_hf.py'} {a.dir}")


if __name__ == "__main__":
    main()
