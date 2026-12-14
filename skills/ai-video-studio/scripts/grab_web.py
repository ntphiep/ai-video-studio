"""Screenshot one paragraph of a real web page and record where given phrases sit in it, for web cards in a video.

Usage: python grab_web.py <project dir>        (reads <dir>/web.json; needs playwright, uses Edge or Chrome if present)
       python grab_web.py --selftest
The short-9x16 template ships a web.json for its web card; edit it and run this script again.
<dir>/web.json: [{"name": png name, "url", "find": text that only the wanted paragraph contains,
                  "marks": [phrases to highlight, copied exactly from the page text]}]
Writes <dir>/assets/web/<name>.png (2x pixels) and <dir>/assets/web/web.js:
       window.WEB = {name: {"url", "w", "h": paragraph size in CSS px, "marks": {phrase: [[x, y, w, h], ...]}}}
kit.js webCard() and mark() read that file. A phrase may span several text nodes (links, italics): one box per line.
Showing a real page beats retyping its text: the viewer sees the source, and the claim can be checked.
"""
import json, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252

WIDTH = 720  # page width in CSS px: a Wikipedia paragraph is then about 680 px wide, which reads well on a 1080 px wide card
# Wikimedia answers 403 to the "HeadlessChrome" user agent; this is the same Edge, so its normal desktop string is used
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36 "
      "Edg/158.0.0.0")

# returns {w, h, marks}; the paragraph is the smallest p/li/td/dd whose text contains `find`
JS = r"""([find, marks]) => {
  const els = [...document.querySelectorAll('p, li, td, dd, blockquote')].filter(e => e.textContent.includes(find));
  if (!els.length) return {error: 'paragraph not found: ' + find};
  const el = els.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  el.scrollIntoView({block: 'center'});
  el.setAttribute('data-chup', '1');
  const nodes = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let full = '';
  while (w.nextNode()) { nodes.push([w.currentNode, full.length]); full += w.currentNode.textContent; }
  const at = i => { for (let k = nodes.length - 1; k >= 0; k--) if (nodes[k][1] <= i) return [nodes[k][0], i - nodes[k][1]]; };
  const box = el.getBoundingClientRect(), out = {};
  for (const m of marks) {
    const i = full.indexOf(m);
    if (i < 0) return {error: 'phrase not in paragraph: ' + m};
    const r = document.createRange(), [n0, o0] = at(i), [n1, o1] = at(i + m.length - 1);
    r.setStart(n0, o0); r.setEnd(n1, o1 + 1);
    out[m] = [...r.getClientRects()].filter(q => q.width > 1)
      .map(q => [q.left - box.left, q.top - box.top, q.width, q.height])
      // one box per text line: fragments (links, spans) on the same line are merged, so the highlighter never doubles
      .reduce((acc, q) => { const l = acc.find(a => Math.abs(a[1] - q[1]) < 4);
        if (l) { const x1 = Math.max(l[0] + l[2], q[0] + q[2]); l[0] = Math.min(l[0], q[0]); l[2] = x1 - l[0]; } else acc.push(q);
        return acc; }, [])
      .map(q => q.map(v => Math.round(v * 100) / 100));
  }
  return {w: box.width, h: box.height, marks: out};
}"""


def launch(p):
    """Edge, then Chrome, then Playwright's own Chromium (playwright install chromium)."""
    for ch in ("msedge", "chrome", None):
        try:
            return p.chromium.launch(channel=ch, headless=True) if ch else p.chromium.launch(headless=True)
        except Exception:
            continue
    sys.exit("no browser: run  python -m playwright install chromium")


@__import__("functools").cache
def _get(u):
    import time, urllib.request
    time.sleep(2)  # Wikimedia answers 429 to quick bursts; every URL is fetched once per run
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ai-video-studio/2.0"})).read().decode()


def wiki_html(url):
    """Wikimedia answers 403 to headless Edge (robot policy), so a Wikipedia article is read from its official REST API
    (the same article HTML, https://en.wikipedia.org/api/rest_v1/) with the site's own stylesheet inlined."""
    import re, urllib.parse, urllib.request
    host, title = re.match(r"https://([^/]+)/wiki/(.+)", url).groups()
    title = urllib.parse.quote(urllib.parse.unquote(title), safe="")  # Bộ_Đào_Nha or %C4%90... both work
    get = _get
    html = get(f"https://{host}/api/rest_v1/page/html/{title}")
    css = "".join(get(urllib.parse.urljoin(f"https://{host}/", h.replace("&amp;", "&")))
                  for h in re.findall(r'<link rel="stylesheet" href="([^"]+)"', html))
    skin = ("body{font-family:sans-serif;font-size:16px;line-height:1.6;color:#202122;background:#fff;margin:0;padding:0 20px}"
            "a{color:#3366cc;text-decoration:none} sup.reference,figure,.thumb,.infobox,.hatnote{display:none !important}")
    return re.sub(r"<link rel=\"stylesheet\"[^>]*>", "", html).replace("</head>", f"<style>{css}{skin}</style></head>", 1)


def main(d):
    from playwright.sync_api import sync_playwright
    d = Path(d)
    spec = json.loads((d / "web.json").read_text(encoding="utf-8"))
    out = d / "assets" / "web"
    out.mkdir(parents=True, exist_ok=True)
    web = {}
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(viewport={"width": WIDTH, "height": 1400}, device_scale_factor=2, user_agent=UA)
        for s in spec:
            if "wikipedia.org/wiki/" in s["url"]:
                pg.set_content(wiki_html(s["url"]), wait_until="networkidle")
            else:
                pg.goto(s["url"], wait_until="networkidle")
            r = pg.evaluate(JS, [s["find"], s["marks"]])
            if "error" in r:
                sys.exit(f"{s['name']}: {r['error']}")
            pg.locator('[data-chup="1"]').screenshot(path=str(out / f"{s['name']}.png"))
            pg.evaluate("document.querySelector('[data-chup]').removeAttribute('data-chup')")
            web[s["name"]] = {"url": s["url"], **r}
            print(s["name"], round(r["w"]), "x", round(r["h"]), {k: len(v) for k, v in r["marks"].items()})
        b.close()
    (out / "web.js").write_text("// phrase boxes of the web screenshots (CSS px of each paragraph), written by "
                                     "grab_web.py from web.json\nwindow.WEB = "
                                     + json.dumps(web, ensure_ascii=False) + ";\n", encoding="utf-8")


def selftest():
    from playwright.sync_api import sync_playwright
    html = "<p style='width:300px;font:20px serif'>One <a href='#'>two three</a> four five six seven eight nine</p>"
    with sync_playwright() as p:
        b = launch(p)
        pg = b.new_page(); pg.set_content(html)
        r = pg.evaluate(JS, ["four five", ["two three four", "nine"]])
        b.close()
    assert set(r["marks"]) == {"two three four", "nine"} and len(r["marks"]["two three four"]) == 1, r  # across a link, 1 box
    assert pg is not None and r["w"] == 300, r
    print("selftest ok")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?", help="project folder holding web.json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if not a.selftest and not a.dir:
        ap.error("give a project folder (or --selftest)")
    selftest() if a.selftest else main(a.dir)
