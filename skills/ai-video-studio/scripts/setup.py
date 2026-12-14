"""Set up a machine for ai-video-studio: one Python venv that outlives any session, plus checks for ffmpeg and Node.

Usage: python3 setup.py            (Windows: python setup.py)
Creates ~/.ai-video-studio/venv and installs ../requirements.txt into it, then prints the Python to run scripts with.
Run it again after requirements.txt changes; pip skips what is already installed.
It does not install system tools; it names the command for this OS when one is missing.
"""
import os, re, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
VENV = Path.home() / ".ai-video-studio" / "venv"
REQ = Path(__file__).resolve().parent.parent / "requirements.txt"
FILTERS = ("rubberband", "subtitles", "drawtext", "loudnorm", "sidechaincompress")
HINT = {"win32": {"ffmpeg": "winget install Gyan.FFmpeg", "node": "winget install OpenJS.NodeJS.LTS"},
        "linux": {"ffmpeg": "sudo apt install ffmpeg", "node": "nvm install 24  (https://github.com/nvm-sh/nvm)"},
        "darwin": {"ffmpeg": "brew install ffmpeg", "node": "brew install node"}}


def hint(tool):
    return HINT.get(sys.platform, HINT["linux"])[tool]


def main():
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

    print(f"venv ready: {py}")
    print("run the scripts with it; check the machine and the scripts with:")
    print(f"  {py} {Path(__file__).resolve().parent / 'doctor.py'}")
    print(f"  {py} {Path(__file__).resolve().parent / 'selftest.py'}")
    for p in problems:
        print("MISSING:", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
