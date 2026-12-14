"""Report the installed version against the latest release of every tool the skill depends on.

Usage:
  python check_updates.py              Markdown table on stdout
  python check_updates.py --json       the same rows as JSON
  python check_updates.py --out FILE   also write the output to FILE (the only write this script makes)
  python check_updates.py --selftest   offline check with fake fetchers

Sources, all read without an account:
  ai-video-studio  this plugin: version in .claude-plugin/plugin.json and the local git commit (a clone), against the
                   newest commit of github.com/ntphiep/ai-video-studio
  hyperframes      pin in config.py HYPERFRAMES_CLI, latest from registry.npmjs.org (what `npm view` reads)
  edge-tts, faster-whisper, yt-dlp   installed version (venv ~/.ai-video-studio/venv first), latest from PyPI JSON
  ffmpeg           installed version only (distro and static builds number differently)
  node             installed version, latest LTS from nodejs.org/dist/index.json, minimum from config.py NODE_MIN
  GitHub repos     latest release, else newest tag, else newest commit, through api.github.com; 60 calls an hour per IP without a token
Exit code 0 even when updates exist; 1 only when no source could be read at all.
"""
import argparse, datetime, glob, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import HYPERFRAMES_CLI, NODE_MIN

VENV_PY = Path.home() / ".ai-video-studio" / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PYPI = ("edge-tts", "faster-whisper")
SKILL = Path(__file__).resolve().parent.parent
PLUGIN_REPO = "ntphiep/ai-video-studio"
REPOS = ("heygen-com/hyperframes", "remotion-dev/skills", "WyattBlue/auto-editor")
UA = {"User-Agent": "ai-video-studio-check-updates", "Accept": "application/json"}


def http_json(url, timeout=15):
    """GET a JSON document. Returns (status, headers, data); status 0 on a network error. Never raises."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return r.status, dict(r.headers), json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), None
    except (OSError, ValueError) as e:
        return 0, {}, {"error": str(e)}


def run_cmd(cmd):
    """First line of a command's output, or None when it is missing or fails."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except (OSError, IndexError, subprocess.SubprocessError):
        return None


def pkg_version(name, run=run_cmd):
    """Installed version of a Python package, in the skill venv when it exists, else in this interpreter."""
    py = str(VENV_PY) if VENV_PY.exists() else sys.executable
    return run([py, "-c", f"import importlib.metadata as m; print(m.version({name!r}))"])


def node_bin():
    """node on PATH, else the newest nvm install (nvm only edits PATH in interactive shells)."""
    found = shutil.which("node")
    if found:
        return found
    nvm = sorted(glob.glob(str(Path.home() / ".nvm/versions/node/v*/bin/node")), key=lambda p: vtuple(p))
    return nvm[-1] if nvm else "node"


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4])


def status(current, latest):
    if not current:
        return "not installed"
    if not latest:
        return "unknown"
    return "update available" if vtuple(latest) > vtuple(current) else "up to date"


def rate_limited(st, h):
    """The note for a GitHub rate-limit answer, else None."""
    if st not in (403, 429) or h.get("X-RateLimit-Remaining", h.get("x-ratelimit-remaining")) != "0":
        return None
    reset = h.get("X-RateLimit-Reset", h.get("x-ratelimit-reset"))
    when = datetime.datetime.fromtimestamp(int(reset), datetime.timezone.utc).strftime("%H:%M UTC") if reset else "later"
    return f"GitHub rate limit reached, retry after {when}"


def github(repo, fetch):
    """(latest, note) for one repo: latest release, else newest tag, else newest commit; or (None, why)."""
    base = f"https://api.github.com/repos/{repo}"
    st, h, d = fetch(f"{base}/releases/latest")
    if st == 200 and d:
        return d.get("tag_name"), (d.get("published_at") or "")[:10]
    if st == 404:  # no release published: fall back to tags, then commits
        st, h, d = fetch(f"{base}/tags?per_page=1")
        if st == 200 and d:
            return d[0]["name"], "newest tag, no release"
        if st == 200:
            st, h, d = fetch(f"{base}/commits?per_page=1")
            if st == 200 and d:
                return d[0]["sha"][:7], "newest commit " + d[0]["commit"]["committer"]["date"][:10]
    why = rate_limited(st, h) or (f"GitHub HTTP {st}" if st else f"network error: {(d or {}).get('error', '')}"[:120])
    return None, why


def plugin_row(fetch, run, skill=SKILL):
    """This plugin: local version and commit against the newest commit on GitHub."""
    try:
        version = json.loads((skill.parent.parent / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        version = None
    sha = run(["git", "-C", str(skill), "rev-parse", "--short=7", "HEAD"])
    st, h, d = fetch(f"https://api.github.com/repos/{PLUGIN_REPO}/commits?per_page=1")
    latest = d[0]["sha"][:7] if st == 200 and d else None
    note = ("newest commit " + d[0]["commit"]["committer"]["date"][:10]) if latest else (
        rate_limited(st, h) or f"GitHub HTTP {st}")
    if not latest:
        state = "unknown"
    elif sha:
        state = "up to date" if sha == latest else "local commit differs from GitHub"
    else:
        state = "plugin install: /plugin update ai-video-studio, then compare the version"
    return {"name": "ai-video-studio", "current": f"{version} ({sha})" if sha else version, "latest": latest,
            "status": state, "source": "api.github.com", "note": note}


def collect(fetch=http_json, run=run_cmd, pkg=None):
    pkg = pkg or (lambda n: pkg_version(n, run))
    rows = [plugin_row(fetch, run)]

    def add(name, current, latest, source, note=""):
        rows.append({"name": name, "current": current, "latest": latest, "status": status(current, latest),
                     "source": source, "note": note})

    st, _, d = fetch("https://registry.npmjs.org/hyperframes/latest")
    add("hyperframes", HYPERFRAMES_CLI, d.get("version") if st == 200 and d else None, "registry.npmjs.org",
        "pin in config.py HYPERFRAMES_CLI" + ("" if st == 200 else f"; npm registry HTTP {st}"))
    for name in PYPI + ("yt-dlp",):
        st, _, d = fetch(f"https://pypi.org/pypi/{name}/json")
        cur = run(["yt-dlp", "--version"]) if name == "yt-dlp" else pkg(name)
        add(name, cur, d["info"]["version"] if st == 200 and d else None, "pypi.org",
            "" if st == 200 else f"PyPI HTTP {st}")
    ff = run(["ffmpeg", "-version"])
    m = re.search(r"ffmpeg version (\S+)", ff or "")
    add("ffmpeg", m.group(1) if m else None, None, "local", "no single upstream number for distro builds")
    rows[-1]["status"] = "installed" if m else "not installed"
    node = (run([node_bin(), "--version"]) or "").lstrip("v") or None
    st, _, d = fetch("https://nodejs.org/dist/index.json")
    lts = next((x["version"].lstrip("v") for x in d if x.get("lts")), None) if st == 200 and d else None
    add("node", node, lts, "nodejs.org", f"latest LTS; HyperFrames needs {'.'.join(map(str, NODE_MIN))}+")
    if node and vtuple(node)[:2] < NODE_MIN:
        rows[-1]["status"] = "too old for HyperFrames"
    for repo in REPOS:
        latest, note = github(repo, fetch)
        rows.append({"name": repo, "current": None, "latest": latest, "status": "watched" if latest else "unknown",
                     "source": "api.github.com", "note": note})
    return rows


def markdown(rows):
    out = ["| Tool | Current | Latest | Status | Source | Note |", "|---|---|---|---|---|---|"]
    for r in rows:
        out.append("| " + " | ".join(str(r[k] or "-") for k in ("name", "current", "latest", "status", "source", "note"))
                   + " |")
    return "\n".join(out) + "\n"


def selftest():
    pages = {
        "https://registry.npmjs.org/hyperframes/latest": (200, {}, {"version": "0.10.44"}),
        "https://pypi.org/pypi/edge-tts/json": (200, {}, {"info": {"version": "7.4.2"}}),
        "https://pypi.org/pypi/faster-whisper/json": (200, {}, {"info": {"version": "1.3.0"}}),
        "https://pypi.org/pypi/yt-dlp/json": (0, {}, {"error": "offline"}),
        "https://nodejs.org/dist/index.json": (200, {}, [{"version": "v27.0.0", "lts": False},
                                                         {"version": "v26.15.0", "lts": "Krypton"}]),
        "https://api.github.com/repos/heygen-com/hyperframes/releases/latest":
            (200, {}, {"tag_name": "v0.10.44", "published_at": "2026-12-10T08:00:00Z"}),
        "https://api.github.com/repos/remotion-dev/skills/releases/latest": (404, {}, None),
        "https://api.github.com/repos/remotion-dev/skills/tags?per_page=1": (200, {}, []),
        "https://api.github.com/repos/remotion-dev/skills/commits?per_page=1":
            (200, {}, [{"sha": "abcdef123456", "commit": {"committer": {"date": "2026-12-01T00:00:00Z"}}}]),
        "https://api.github.com/repos/WyattBlue/auto-editor/releases/latest": (404, {}, None),
        "https://api.github.com/repos/ntphiep/ai-video-studio/commits?per_page=1":
            (200, {}, [{"sha": "1234567abc", "commit": {"committer": {"date": "2026-12-15T00:00:00Z"}}}]),
        "https://api.github.com/repos/WyattBlue/auto-editor/tags?per_page=1":
            (403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1797000000"}, None),
    }
    cmds = {"yt-dlp": "2026.06.09", "ffmpeg": "ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023",
            "node": "v22.12.0", "git": "7654321"}
    run = lambda cmd: next((v for k, v in cmds.items() if Path(cmd[0]).name.startswith(k)), None)
    rows = {r["name"]: r for r in collect(lambda u: pages[u], run, {"edge-tts": "7.4.2", "faster-whisper": "1.2.1"}.get)}
    assert rows["hyperframes"]["current"] == HYPERFRAMES_CLI and rows["hyperframes"]["latest"] == "0.10.44"
    assert rows["hyperframes"]["status"] == ("up to date" if HYPERFRAMES_CLI == "0.10.44" else "update available")
    assert rows["edge-tts"]["status"] == "up to date" and rows["faster-whisper"]["status"] == "update available"
    assert rows["yt-dlp"]["status"] == "unknown" and "HTTP 0" in rows["yt-dlp"]["note"], rows["yt-dlp"]
    assert rows["ffmpeg"]["current"] == "6.1.1-3ubuntu5" and rows["ffmpeg"]["status"] == "installed"
    assert rows["node"]["latest"] == "26.15.0" and rows["node"]["status"] == "too old for HyperFrames", rows["node"]
    assert rows["heygen-com/hyperframes"]["latest"] == "v0.10.44" and rows["heygen-com/hyperframes"]["note"] == "2026-12-10"
    assert rows["remotion-dev/skills"]["latest"] == "abcdef1", rows["remotion-dev/skills"]
    assert rows["remotion-dev/skills"]["note"] == "newest commit 2026-12-01"
    assert rows["WyattBlue/auto-editor"]["latest"] is None, rows["WyattBlue/auto-editor"]
    assert rows["WyattBlue/auto-editor"]["note"] == "GitHub rate limit reached, retry after 14:40 UTC"
    me = rows["ai-video-studio"]
    assert me["latest"] == "1234567" and me["current"].endswith("(7654321)") and "differs" in me["status"], me
    assert "/plugin update" in plugin_row(lambda u: pages[u], lambda cmd: None)["status"]  # not a clone
    md = markdown(list(rows.values()))
    assert md.count("\n") == len(rows) + 2 and f"| hyperframes | {HYPERFRAMES_CLI} | 0.10.44 |" in md, md
    assert "\u00b7" not in md and "\u2014" not in md
    assert vtuple("2026.06.09") > vtuple("2025.12.31") and vtuple("v22.19.0")[:2] == (22, 19)
    assert status(None, "1.0") == "not installed" and status("1.0", None) == "unknown"
    print("check_updates selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--json", action="store_true")
    p.add_argument("--out", help="also write the output to this file")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    rows = collect()
    text = json.dumps(rows, ensure_ascii=False, indent=1) + "\n" if a.json else markdown(rows)
    sys.stdout.write(text)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    if all(r["latest"] is None for r in rows if r["name"] != "ffmpeg"):
        sys.exit(1)


if __name__ == "__main__":
    main()
