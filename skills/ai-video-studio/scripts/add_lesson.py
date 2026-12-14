"""Record a user's complaint as a lesson in a file that survives plugin updates, and turn it into a rule later.

Usage:
  python add_lesson.py add "<verbatim complaint>" [--rule "<rule>"] [--check "<how to check>"] [--date 15/12/2026]
  python add_lesson.py agree <n> --rule "<rule the user agreed to>" --check "<how to check>"
  python add_lesson.py list
  python add_lesson.py export        agreed rows as table rows for references/lessons.md (to upstream them)
  python add_lesson.py --selftest
  (--file PATH on any command: another lessons file; default ~/.ai-video-studio/lessons.md)

The plugin folder is replaced on every plugin update, so user lessons never go into references/lessons.md of the
installed copy. They go into ~/.ai-video-studio/lessons.md, next to the venv of setup.py, as rows of one table:
  | # | Ngày | Lời nguyên văn | Luật | Kiểm tra | Trạng thái |
`add` writes the complaint word for word at once, with status "chờ duyệt" (pending): nothing the user said is lost if
the session ends. When the user agrees to the wording of the rule, `agree` fills Luật and Kiểm tra and sets
"đã duyệt" (agreed). Claude reads references/lessons.md and this file before writing a script; an agreed row is a
rule like any in references/lessons.md, a pending row is a complaint still to settle.
To upstream agreed rows into the plugin: `export`, then paste the rows into the matching section of
references/lessons.md in a clone of the repo and commit, or open an issue at
https://github.com/ntphiep/ai-video-studio/issues with the rows.
"""
import argparse, datetime, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
FILE = Path.home() / ".ai-video-studio" / "lessons.md"
PENDING, AGREED = "chờ duyệt", "đã duyệt"
HEAD = """# Bài học của người dùng

File này do `scripts/add_lesson.py` của plugin ai-video-studio ghi; nó nằm ngoài folder plugin nên không mất khi
plugin cập nhật. Đọc cùng `references/lessons.md` của plugin trước khi viết kịch bản.

| # | Ngày | Lời nguyên văn | Luật | Kiểm tra | Trạng thái |
|---|---|---|---|---|---|
"""
ROW = re.compile(r"^\| (\d+) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$")


def cell(text):
    """One table cell: no pipe, no line break."""
    return re.sub(r"\s*\n\s*", " ", str(text or "")).replace("|", "/").strip()


def rows(f):
    if not f.exists():
        return []
    return [list(m.groups()) for line in f.read_text(encoding="utf-8").splitlines() if (m := ROW.match(line))]


def write(f, table):
    f.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"| {' | '.join(r)} |\n" for r in table)
    f.write_text(HEAD + body, encoding="utf-8")


def add(f, quote, rule=None, check=None, date=None):
    if not cell(quote):
        sys.exit("give the complaint word for word")
    table = rows(f)
    n = max((int(r[0]) for r in table), default=0) + 1
    date = date or datetime.date.today().strftime("%d/%m/%Y")
    table.append([str(n), cell(date), f'"{cell(quote)}"', cell(rule), cell(check), PENDING])
    write(f, table)
    return n


def agree(f, n, rule, check):
    table = rows(f)
    for r in table:
        if r[0] == str(n):
            if not cell(rule) or not cell(check):
                sys.exit("an agreed lesson needs --rule and --check")
            r[3], r[4], r[5] = cell(rule), cell(check), AGREED
            write(f, table)
            return r
    sys.exit(f"no lesson {n} in {f}")


def export(f):
    """Agreed rows in the 4 columns of references/lessons.md: | Ngày | Lời nguyên văn | Luật | Kiểm tra |."""
    return [f"| {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in rows(f) if r[5] == AGREED]


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "sub" / "lessons.md"
        assert add(f, "phụ đề | nhỏ quá\nkhó đọc", date="15/12/2026") == 1
        assert add(f, "giọng trôi về giọng Nam") == 2
        assert [r[5] for r in rows(f)] == [PENDING, PENDING] and rows(f)[0][2] == '"phụ đề / nhỏ quá khó đọc"', rows(f)
        assert export(f) == []  # a pending complaint is not a rule yet
        agree(f, 1, "Phụ đề cao ít nhất 56 px", "snapshot ở 3 giây")
        assert export(f) == ['| 15/12/2026 | "phụ đề / nhỏ quá khó đọc" | Phụ đề cao ít nhất 56 px | snapshot ở 3 giây |']
        assert rows(f)[1][5] == PENDING and f.read_text(encoding="utf-8").startswith("# Bài học của người dùng")
        for bad in (lambda: agree(f, 9, "r", "c"), lambda: agree(f, 2, "r", ""), lambda: add(f, "  ")):
            try:
                bad()
                raise AssertionError("expected SystemExit")
            except SystemExit:
                pass
    print("add_lesson selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", type=Path, default=FILE)
    p.add_argument("--selftest", action="store_true")
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("add", help="record a complaint word for word, status pending")
    a.add_argument("quote")
    a.add_argument("--rule")
    a.add_argument("--check")
    a.add_argument("--date", help="dd/mm/yyyy, default today")
    g = sub.add_parser("agree", help="the user agreed to the rule: fill it and mark the row agreed")
    g.add_argument("n", type=int)
    g.add_argument("--rule", required=True)
    g.add_argument("--check", required=True)
    sub.add_parser("list")
    sub.add_parser("export")
    o = p.parse_args()
    if o.selftest:
        return selftest()
    if o.cmd == "add":
        n = add(o.file, o.quote, o.rule, o.check, o.date)
        print(f"lesson {n} recorded as {PENDING} in {o.file}")
    elif o.cmd == "agree":
        agree(o.file, o.n, o.rule, o.check)
        print(f"lesson {o.n} is now {AGREED} in {o.file}")
    elif o.cmd == "list":
        print(o.file.read_text(encoding="utf-8") if o.file.exists() else f"no lessons yet ({o.file})")
    elif o.cmd == "export":
        print("\n".join(export(o.file)) or "no agreed lessons yet")
    else:
        p.print_help()


if __name__ == "__main__":
    main()
