"""Set up a machine for ai-video-studio: one Python venv that outlives any session, plus checks for ffmpeg and Node.

Usage: python3 setup.py [--skip-skills]      (Windows: python setup.py)
       python3 setup.py --selftest              offline check of the HyperFrames skill install
Creates ~/.ai-video-studio/venv and installs ../requirements.txt into it, then prints the Python to run scripts with.
Installs the HyperFrames skills hyperframes, hyperframes-cli, hyperframes-registry and media-use at the tag of
config.py HYPERFRAMES_CLI into ~/.claude/skills/ when missing; a skill folder that already has SKILL.md is left alone.
Their SKILL.md files lose the usage-note beacon, the `usage --json` call and the feedback request, and the launcher
line gets --cli-version pinned. Run it again after requirements.txt changes; pip skips what is already installed.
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
    """Install the missing HyperFrames skills into dest. Returns the names installed (empty when all are present)."""
    missing = [n for n in HF_SKILLS if not (dest / n / "SKILL.md").exists()]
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
            if (dest / n).exists():  # a folder without SKILL.md: an earlier install that stopped halfway
                shutil.rmtree(dest / n)
            shutil.copytree(src, dest / n)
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
    try:
        strip_skill_md("run `npx hyperframes events --skill=x` in a new wording", v)
        raise AssertionError("strip_skill_md let a beacon through")
    except RuntimeError as e:
        assert "events --skill" in str(e)
    print("setup selftest ok")


def main(skip_skills=False):
    problems = []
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
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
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
