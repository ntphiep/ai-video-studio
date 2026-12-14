"""Run the HyperFrames CLI at the version this skill is tested with, inside one project folder, with telemetry off.

Usage:
  python hf.py <project dir> <command> [args ...]     for example: hf.py <dir> check --json
                                                                    hf.py <dir> snapshot --at 1,5,10
                                                                    hf.py <dir> render -o work/render.mp4 --quiet
  python hf.py --where                                print the node, the launcher and the pinned version, then exit
  python hf.py --selftest

Runs `node <launcher> --cli-version <config.py HYPERFRAMES_CLI> <command> [args]` with the project as the working
folder, so relative paths such as work/render.mp4 land in the project. The launcher is plugin-cli.mjs of the
hyperframes skill that setup.py installs: $HYPERFRAMES_SKILL_DIR/scripts/plugin-cli.mjs when that variable is set,
else ~/.claude/skills/hyperframes/scripts/plugin-cli.mjs, else the newest copy in the Claude Code plugin cache.
Node comes from PATH, else from the newest nvm install (a shell that is not interactive often lacks nvm's PATH).
Sets HYPERFRAMES_NO_TELEMETRY=1 (CLI usage counters off), HYPERFRAMES_NO_UPDATE_CHECK=1 and HYPERFRAMES_SKIP_SKILLS=1
(the CLI neither checks npm for a newer release nor installs skills). Works the same in bash, zsh, PowerShell and cmd.
Exit code: the CLI's, or 2 when node or the launcher is missing.
"""
import os, re, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import HYPERFRAMES_CLI  # noqa: E402

ENV = {"HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1", "HYPERFRAMES_SKIP_SKILLS": "1"}
LAUNCHER = Path("scripts") / "plugin-cli.mjs"


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3])


def node_bin(home=None):
    found = shutil.which("node")
    if found:
        return found
    nvm = sorted(Path(home or Path.home()).glob(".nvm/versions/node/v*/bin/node"), key=lambda p: vtuple(p.parts[-3]))
    return str(nvm[-1]) if nvm else None


def launcher(home=None, env=None):
    """plugin-cli.mjs of the hyperframes skill, or None."""
    home, env = Path(home or Path.home()), os.environ if env is None else env
    if env.get("HYPERFRAMES_SKILL_DIR"):
        f = Path(env["HYPERFRAMES_SKILL_DIR"]) / LAUNCHER
        return f if f.is_file() else None
    f = home / ".claude" / "skills" / "hyperframes" / LAUNCHER
    if f.is_file():
        return f
    cached = sorted((home / ".claude" / "plugins" / "cache").glob("*/*/*/skills/hyperframes/scripts/plugin-cli.mjs"),
                    key=lambda p: vtuple(p.parts[-5]))
    return cached[-1] if cached else None


def command(project, args, home=None, env=None):
    """(argv, env, cwd) of one CLI run, or exit with what is missing."""
    node, lf = node_bin(home), launcher(home, env)
    if not node:
        sys.exit("node not found on PATH or in ~/.nvm: run doctor.py for the install command")
    if not lf:
        sys.exit("HyperFrames launcher not found (~/.claude/skills/hyperframes/scripts/plugin-cli.mjs): run setup.py")
    run_env = {**(os.environ if env is None else env), **ENV}
    return [node, str(lf), "--cli-version", HYPERFRAMES_CLI, *args], run_env, str(project)


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        home = Path(t)
        assert launcher(home, {}) is None
        for v in ("2.0.0", "10.1.0"):  # plugin cache: the newest version wins, compared as numbers
            f = home / ".claude/plugins/cache/m/hyperframes" / v / "skills/hyperframes" / LAUNCHER
            f.parent.mkdir(parents=True)
            f.write_text("//", encoding="utf-8")
        assert launcher(home, {}).parts[-5] == "10.1.0", launcher(home, {})
        own = home / ".claude/skills/hyperframes" / LAUNCHER
        own.parent.mkdir(parents=True)
        own.write_text("//", encoding="utf-8")
        assert launcher(home, {}) == own  # the skill setup.py installs wins over the cache
        assert launcher(home, {"HYPERFRAMES_SKILL_DIR": str(home / "nowhere")}) is None
        argv, env, cwd = command(home / "p", ["render", "-o", "work/r.mp4"], home, {"PATH": os.environ.get("PATH", "")})
        assert argv[1:] == [str(own), "--cli-version", HYPERFRAMES_CLI, "render", "-o", "work/r.mp4"], argv
        assert all(env[k] == "1" for k in ENV) and cwd == str(home / "p"), env
    print("hf selftest ok")


def main(argv):
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] in (["-h"], ["--help"]) or not argv:
        print(__doc__)
        return 0 if argv else 2
    if argv[:1] == ["--where"]:
        print(f"node {node_bin()}\nlauncher {launcher()}\nversion {HYPERFRAMES_CLI}")
        return 0
    if len(argv) < 2 or not Path(argv[0]).is_dir():
        sys.exit(f"give a project folder and a CLI command, for example: hf.py <dir> check --json\n(got {argv})")
    cmd, env, cwd = command(Path(argv[0]).resolve(), argv[1:])
    return subprocess.run(cmd, env=env, cwd=cwd).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
