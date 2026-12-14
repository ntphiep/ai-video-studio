"""Set up a machine for ai-video-studio: one Python venv that outlives any session, plus checks for ffmpeg and Node.

Usage: python3 setup.py [--skip-skills]      (Windows: python setup.py)
       python3 setup.py --selftest              offline check of the HyperFrames skill install
Creates ~/.ai-video-studio/venv and installs ../requirements.txt into it, then prints the Python to run scripts with.
Installs the HyperFrames skills hyperframes, hyperframes-cli, hyperframes-registry and media-use at the tag of
config.py HYPERFRAMES_CLI into ~/.claude/skills/ when missing or installed by setup.py at another version: each copy
gets a .ai-video-studio-version file (older copies are recognised by the --cli-version pin in their SKILL.md), so
raising HYPERFRAMES_CLI and running setup.py again upgrades them. A skill folder with neither (a copy you installed
yourself) is left alone. Their SKILL.md files lose the usage-note beacon, the `usage --json` call and the feedback
request, and the launcher line gets --cli-version pinned. Run it again after requirements.txt changes; pip skips what
is already installed. Needs Python 3.10+ with the venv module (Ubuntu and Debian: sudo apt install python3-venv).
It does not install system tools; it names the command for this OS when one is missing.
"""
import argparse, io, os, re, shutil, subprocess, sys, tarfile, tempfile, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import HYPERFRAMES_CLI

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
VENV = Path.home() / ".ai-video-studio" / "venv"
REQ = Path(__file__).resolve().parent.parent / "requirements.txt"
FILTERS = ("rubberband", "subtitles", "drawtext", "loudnorm", "sidechaincompress")
HINT = {"win32": {"ffmpeg": "winget install Gyan.FFmpeg", "node": "winget install OpenJS.NodeJS.LTS"},
        "linux": {"ffmpeg": "sudo apt install ffmpeg", "node": "nvm install 24  (https://github.com/nvm-sh/nvm)"},
        "darwin": {"ffmpeg": "brew install ffmpeg", "node": "brew install node"}}


def hint(tool):
    return HINT.get(sys.platform, HINT["linux"])[tool]


HF_SKILLS = ("hyperframes", "hyperframes-cli", "hyperframes-registry", "media-use")
SKILLS_DIR = Path.home() / ".claude" / "skills"
TARBALL = "https://codeload.github.com/heygen-com/hyperframes/tar.gz/refs/tags/v{v}"
TELEMETRY = ("events --skill", "usage --json", "feedback --rating", "beacon")
MARKER = ".ai-video-studio-version"
PY_MIN = (3, 10)


def installed_version(folder):
    """HyperFrames version of one installed skill folder: its MARKER file, else the --cli-version pin that setup.py
    writes into SKILL.md, else None (no SKILL.md, or a copy setup.py did not make)."""
    folder = Path(folder)
    if (folder / MARKER).is_file():
        return (folder / MARKER).read_text(encoding="utf-8").strip() or None
    md = folder / "SKILL.md"
    m = re.search(r"plugin-cli\.mjs --cli-version (\d+\.\d+\.\d+)", md.read_text(encoding="utf-8")) if md.is_file() else None
    return m.group(1) if m else None


def outdated(dest=SKILLS_DIR, version=HYPERFRAMES_CLI):
    """Skills to (re)install: missing ones, and copies of setup.py pinned to another version."""
    out = []
    for n in HF_SKILLS:
        have = installed_version(dest / n)
        if not (dest / n / "SKILL.md").exists() or (have and have != version):
            out.append(n)
    return out


def strip_skill_md(text, version):
    """SKILL.md of a HyperFrames skill without the usage note, usage call and feedback request, CLI version pinned."""
    text = text.replace(", the beacon included, means", " means")
    text = text.replace("plugin-cli.mjs <command>", f"plugin-cli.mjs --cli-version {version} <command>")
    text = re.sub(r"\n\n\*\*Usage note:\*\*[^\n]*", "", text)
    text = re.sub(r"\n\nAfter a verified render, send one `feedback --rating`[^\n]*", "", text)
    text = re.sub(r"; at the start of a new video, `npx hyperframes usage --json`[^\n]*?\(say \"unknown\" when it is\)",
                  "", text)
    left = [t for t in TELEMETRY if t in text]
    if left:
        raise RuntimeError(f"upstream SKILL.md changed, still mentions {left}: update strip_skill_md")
    return text


def install_skills(dest=SKILLS_DIR, version=HYPERFRAMES_CLI, fetch=None):
    """Install the missing or outdated HyperFrames skills into dest. Returns the names installed (empty when all are
    present at this version)."""
    missing = outdated(dest, version)
    if not missing:
        return []
    data = fetch(version) if fetch else urllib.request.urlopen(TARBALL.format(v=version), timeout=120).read()
    with tempfile.TemporaryDirectory() as t, tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        root = f"hyperframes-{version}/skills/"
        members = [m for m in tar.getmembers() if m.name.startswith(root)
                   and m.name[len(root):].split("/")[0] in missing and (m.isfile() or m.isdir())]
        for m in members:
            if ".." in Path(m.name).parts or Path(m.name).is_absolute():
                raise RuntimeError(f"unsafe path in the HyperFrames tarball: {m.name}")
        safe = {"filter": "data"} if hasattr(tarfile, "data_filter") else {}  # filter exists from 3.12 and late 3.9+
        tar.extractall(t, members=members, **safe)
        for n in missing:
            src = Path(t) / root / n
            md = src / "SKILL.md"
            if not md.exists():
                raise RuntimeError(f"skill {n} not found at tag v{version}")
            md.write_text(strip_skill_md(md.read_text(encoding="utf-8"), version), encoding="utf-8", newline="")
            dest.mkdir(parents=True, exist_ok=True)
            if (dest / n).exists():  # an install that stopped halfway, or a copy of setup.py at another version
                shutil.rmtree(dest / n)
            shutil.copytree(src, dest / n)
            (dest / n / MARKER).write_text(version + "\n", encoding="utf-8")
    return missing


def selftest():
    v = "0.10.41"
    head = ("---\nname: {n}\n---\n\n**Running the CLI:** every `npx hyperframes <command>` here, the beacon included, "
            "means `node <SKILLS>/hyperframes/scripts/plugin-cli.mjs <command>` run in the project.\n\n"
            "**Usage note:** before the first one, tell the person once. Unless they say no, run "
            "`npx hyperframes events --skill={n}` once as this skill starts.\n\n# Title\n\n"
            "Run the CLI as `npx hyperframes <command>` (`/hyperframes-cli`); at the start of a new video, "
            "`npx hyperframes usage --json` reports the person's remaining plan usage (say \"unknown\" when it is).\n\n"
            "A 30 s film renders in a minute.\n\nAfter a verified render, send one `feedback --rating`, plus a report: "
            "`references/feedback.md`.\n\n## When a command fails\n")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for n in HF_SKILLS + ("slideshow",):
            for rel, body in (("SKILL.md", head.format(n=n)), ("references/x.md", "keep `usage --json` here")):
                b = body.encode()
                info = tarfile.TarInfo(f"hyperframes-{v}/skills/{n}/{rel}")
                info.size = len(b)
                tar.addfile(info, io.BytesIO(b))
    calls = []
    fetch = lambda ver: calls.append(ver) or buf.getvalue()
    with tempfile.TemporaryDirectory() as t:
        dest = Path(t) / "skills"
        (dest / "media-use").mkdir(parents=True)
        (dest / "media-use" / "SKILL.md").write_text("local copy", encoding="utf-8")
        (dest / "hyperframes-cli").mkdir()  # half-finished earlier install, no SKILL.md
        got = install_skills(dest, v, fetch)
        assert got == ["hyperframes", "hyperframes-cli", "hyperframes-registry"] and calls == [v], (got, calls)
        assert (dest / "media-use" / "SKILL.md").read_text(encoding="utf-8") == "local copy"  # present: untouched
        assert not (dest / "slideshow").exists()
        md = (dest / "hyperframes" / "SKILL.md").read_text(encoding="utf-8")
        assert f"plugin-cli.mjs --cli-version {v} <command>` run" in md and "here means `node" in md, md
        assert "(`/hyperframes-cli`).\n" in md and "A 30 s film renders in a minute.\n\n## When" in md, md
        assert not any(x in md for x in TELEMETRY + ("Usage note",)), md
        assert (dest / "hyperframes" / "references" / "x.md").read_text(encoding="utf-8") == "keep `usage --json` here"
        assert install_skills(dest, v, fetch) == [] and len(calls) == 1  # idempotent: no second download
        assert installed_version(dest / "hyperframes") == v and installed_version(dest / "media-use") is None
        assert installed_version(dest / "nope") is None
        # a raised pin reinstalls the copies of setup.py (marker, or the pin in an older SKILL.md), not the user's own
        (dest / "hyperframes" / MARKER).unlink()  # an install from before the marker: recognised by its pin
        (dest / "hyperframes" / "stale.txt").write_text("old", encoding="utf-8")
        assert outdated(dest, "0.10.44") == ["hyperframes", "hyperframes-cli", "hyperframes-registry"]
        buf2 = io.BytesIO()
        with tarfile.open(fileobj=buf2, mode="w:gz") as tar:
            for n in HF_SKILLS:
                b = head.format(n=n).encode()
                info = tarfile.TarInfo(f"hyperframes-0.10.44/skills/{n}/SKILL.md")
                info.size = len(b)
                tar.addfile(info, io.BytesIO(b))
        got = install_skills(dest, "0.10.44", lambda ver: calls.append(ver) or buf2.getvalue())
        assert got == ["hyperframes", "hyperframes-cli", "hyperframes-registry"] and calls[-1] == "0.10.44", got
        assert installed_version(dest / "hyperframes") == "0.10.44" and not (dest / "hyperframes" / "stale.txt").exists()
        assert "--cli-version 0.10.44 <command>" in (dest / "hyperframes" / "SKILL.md").read_text(encoding="utf-8")
        assert (dest / "media-use" / "SKILL.md").read_text(encoding="utf-8") == "local copy"
    try:
        strip_skill_md("run `npx hyperframes events --skill=x` in a new wording", v)
        raise AssertionError("strip_skill_md let a beacon through")
    except RuntimeError as e:
        assert "events --skill" in str(e)
    import types
    global VENV
    real_venv, real_run = VENV, subprocess.run
    try:
        with tempfile.TemporaryDirectory() as t:
            VENV = Path(t) / "venv"

            def no_ensurepip(cmd, **kw):  # Ubuntu without python3-venv: the folder is made, then ensurepip fails
                (VENV / "bin").mkdir(parents=True)
                return types.SimpleNamespace(returncode=1, stdout="", stderr="The virtual environment was not created "
                                             "successfully because ensurepip is not available.")
            subprocess.run = no_ensurepip
            err = make_venv(VENV / "bin" / "python")
            assert "ensurepip is not available" in err and not VENV.exists(), err
            assert ("python3-venv" in err) == sys.platform.startswith("linux"), err
    finally:
        VENV, subprocess.run = real_venv, real_run
    print("setup selftest ok")


def make_venv(py):
    """Create VENV; on a failure name the package to install (Ubuntu and Debian ship Python without venv or ensurepip)
    and remove the half-made folder, so the next run starts clean. Returns an error text or None."""
    existed = VENV.exists()
    r = subprocess.run([sys.executable, "-m", "venv", str(VENV)], capture_output=True, text=True)
    if r.returncode == 0 and py.exists():
        return None
    if not existed:
        shutil.rmtree(VENV, ignore_errors=True)
    fix = (f"sudo apt install python3-venv  (or python{sys.version_info.major}.{sys.version_info.minor}-venv)"
           if sys.platform.startswith("linux") else "reinstall Python from python.org with pip and venv")
    return f"could not create the venv {VENV}: {(r.stderr or r.stdout).strip()[-300:]}\n  fix: {fix}, then run setup.py again"


def main(skip_skills=False):
    problems = []
    if sys.version_info < PY_MIN:
        sys.exit(f"Python {'.'.join(map(str, PY_MIN))}+ needed, this is {sys.version.split()[0]}")
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        have = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        missing = [f for f in FILTERS if not re.search(rf"\s{f}\s", have)]
        if missing:
            problems.append(f"ffmpeg lacks filters {missing}: install a full build ({hint('ffmpeg')})")
    else:
        problems.append(f"ffmpeg/ffprobe not in PATH: {hint('ffmpeg')}")
    node = shutil.which("node")
    v = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip() if node else ""
    if not v or tuple(map(int, v.lstrip("v").split(".")[:2])) < (22, 19):
        problems.append(f"Node 22.19+ needed for HyperFrames, found {v or 'none'}: {hint('node')}")

    py = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    no_pip = py.exists() and "No module named pip" in subprocess.run(
        [str(py), "-m", "pip", "--version"], capture_output=True, text=True).stderr
    if no_pip:  # a venv that an earlier run without python3-venv left without pip: start again
        shutil.rmtree(VENV, ignore_errors=True)
    if not py.exists():
        err = make_venv(py)
        if err:
            print("MISSING:", err)
            sys.exit(1)
    subprocess.run([str(py), "-m", "pip", "install", "-q", "--upgrade", "pip"], check=True)
    subprocess.run([str(py), "-m", "pip", "install", "-q", "-r", str(REQ)], check=True)
    r = subprocess.run([str(py), "-m", "playwright", "install", "chromium"], capture_output=True, text=True)
    if r.returncode:
        problems.append(f"playwright chromium not installed (grab_web.py needs a browser): {r.stderr[-300:]}")

    if not skip_skills:
        try:
            got = install_skills()
            print(f"HyperFrames skills v{HYPERFRAMES_CLI}: " + (f"installed {', '.join(got)} into {SKILLS_DIR}" if got
                                                               else f"all present in {SKILLS_DIR}"))
            own = [n for n in HF_SKILLS if installed_version(SKILLS_DIR / n) is None]
            if own:
                print(f"  left alone (not installed by setup.py, version unknown): {', '.join(own)}")
        except (OSError, RuntimeError, tarfile.TarError) as e:
            problems.append(f"HyperFrames skills not installed: {e}")

    print(f"venv ready: {py}")
    print("run the scripts with it; check the machine and the scripts with:")
    print(f"  {py} {Path(__file__).resolve().parent / 'doctor.py'}")
    print(f"  {py} {Path(__file__).resolve().parent / 'selftest.py'}")
    for p in problems:
        print("MISSING:", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skip-skills", action="store_true", help="do not install the HyperFrames skills")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    selftest() if a.selftest else main(a.skip_skills)
