#!/usr/bin/env python3
"""Dựng video dọc 1080x1920 từ một file kịch bản JSON bằng HyperFrames, không tốn token cho phần dựng.

Vì sao cần: đường Remotion cũ bắt Claude viết lại cảnh TSX cho mỗi video, có project tới
1.868 dòng. Ở đây giao diện và chuyển động nằm sẵn trong template
`assets/hyperframes/short-9x16.html`, mỗi video mới Claude chỉ viết JSON.

Các bước, mỗi bước là một lệnh con có kiểm mã lỗi:
  1. edge-tts đọc lời từng cảnh, lấy luôn mốc thời gian từng từ (WordBoundary).
  2. ffprobe đo độ dài thật của từng file giọng, từ đó tính mốc mọi cảnh.
  3. Sinh composition HyperFrames từ template: tiêu đề hiện từng từ, ảnh trượt và zoom,
     phụ đề sáng theo lời đọc, tấm màu quét qua khi chuyển cảnh.
  4. `npx hyperframes@0.10.31 check` soát bố cục (chữ đè ảnh, tràn khung), có lỗi là dừng;
     rồi `render --strict`, lỗi lint là dừng.
  5. Kiểm tra sau render: độ dài hình, độ dài tiếng, độ dài dự kiến phải khớp; trích
     một khung mỗi cảnh ra PNG để mở ra xem.

JSON:
  {"voice": "vi-VN-HoaiMyNeural", "rate": "+8%", "brand": "Tên kênh", "accent": "#ffb000",
   "scenes": [{"title": "Tiêu đề", "say": "lời đọc", "image": "đường dẫn ảnh, tuỳ chọn"}]}
  `voice`, `rate`, `brand`, `accent`, `image` đều tuỳ chọn. Đường dẫn ảnh tính từ thư mục
  chứa file JSON.

Cần: Node 22.19 trở lên, ffmpeg, ffprobe, `pip install edge-tts`. Lần render đầu tiên
HyperFrames tự tải chrome-headless-shell.

    python render_hyperframes.py kich-ban.json video.mp4
    python render_hyperframes.py kich-ban.json video.mp4 --chat-luong draft
    python render_hyperframes.py kich-ban.json video.mp4 --project D:/tmp/hf   # giữ project để mở preview
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    import edge_tts
except ImportError:
    edge_tts = None

HF_VERSION = "0.10.31"
SKILL = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL / "assets" / "hyperframes" / "short-9x16.html"
FONTS = SKILL / "assets" / "hyperframes" / "fonts"

# Nhịp: giọng vào trễ một chút sau nhát cắt để tấm màu chuyển cảnh kịp đi qua,
# nghỉ ngắn cuối mỗi cảnh, và giữ cảnh cuối lâu hơn cho người xem đọc lời kêu gọi.
LEAD, GAP, TAIL, WIPE = 0.25, 0.35, 1.2, 0.6
# Khung ảnh trong template: ảnh rộng 960px trong khung cao 480px.
IMG_W, CARD_H = 960, 480
# Phụ đề: tối đa hai dòng trong khung 660px ở cỡ chữ 42px. Cụm dài hơn thì ít lần đổi chữ hơn,
# `hyperframes check` báo line_unread khi một cụm đứng chưa tới 0,5 giây cộng 0,3 giây mỗi từ.
CAP_WORDS, CAP_CHARS, CAP_MIN = 10, 50, 4
TICK = 10_000_000  # edge-tts đếm thời gian theo đơn vị 100 ns


def _chay(lenh: list[str], **kw) -> subprocess.CompletedProcess:
    p = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if p.returncode:
        # `hyperframes check` đánh dấu từng lỗi bằng ✗; dòng tiến độ ở stderr thì bỏ.
        loi = [d for d in p.stdout.splitlines() if "✗" in d]
        chi_tiet = "\n".join(loi[:15]) if loi else (p.stdout + p.stderr)[-2000:]
        sys.exit(f"❌ {Path(lenh[0]).name} {' '.join(lenh[1:4])} lỗi {p.returncode}:\n{chi_tiet}")
    return p


def do_dai(f: Path, luong: str | None = None) -> float:
    """Độ dài tính bằng giây. `luong` là 'v' hoặc 'a' để đo riêng luồng hình hay tiếng."""
    lenh = ["ffprobe", "-v", "error"]
    lenh += (["-select_streams", f"{luong}:0", "-show_entries", "stream=duration"] if luong
             else ["-show_entries", "format=duration"])
    ra = _chay(lenh + ["-of", "csv=p=0", str(f)]).stdout.strip().splitlines()
    return float(ra[0]) if ra and ra[0] not in ("", "N/A") else 0.0


def kich_thuoc_anh(f: Path) -> tuple[int, int]:
    ra = _chay(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                "stream=width,height", "-of", "csv=p=0", str(f)]).stdout.strip()
    w, h = ra.split(",")[:2]
    return int(w), int(h)


def doc_kich_ban(f: Path) -> dict:
    # utf-8-sig: Notepad và PowerShell 5 hay ghi BOM ở đầu file.
    spec = json.loads(f.read_text(encoding="utf-8-sig"))
    canh = spec.get("scenes") if isinstance(spec, dict) else None
    if not isinstance(canh, list) or not canh:
        sys.exit("❌ JSON thiếu danh sách 'scenes'.")
    if not re.fullmatch(r"#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", str(spec.get("accent", "#ffb000"))):
        sys.exit("❌ 'accent' phải là mã màu dạng #rrggbb, ví dụ #ffb000.")
    for i, c in enumerate(canh, 1):
        if not isinstance(c, dict) or not isinstance(c.get("say"), str) or not isinstance(c.get("title"), str) \
                or not c["say"].strip() or not c["title"].strip():
            sys.exit(f"❌ Cảnh {i} thiếu 'title' hoặc 'say' dạng chuỗi.")
        if c.get("image") and not (f.parent / c["image"]).is_file():
            sys.exit(f"❌ Cảnh {i}: không thấy ảnh {(f.parent / c['image']).resolve()}")
    return spec


def doc_loi(text: str, giong: str, toc_do: str, mp3: Path, lan_thu: int = 5) -> list[dict]:
    """Sinh giọng, trả danh sách từ kèm mốc bắt đầu và kết thúc tính từ đầu file."""
    async def _mot_lan() -> list[dict]:
        tu, am = [], bytearray()
        c = edge_tts.Communicate(text, giong, rate=toc_do, boundary="WordBoundary")
        async for m in c.stream():
            if m["type"] == "audio":
                am += m["data"]
            elif m["type"] == "WordBoundary":
                tu.append({"text": m["text"], "t": m["offset"] / TICK, "e": (m["offset"] + m["duration"]) / TICK})
        if not am:
            raise RuntimeError("dịch vụ không trả âm thanh")
        mp3.write_bytes(bytes(am))
        return tu

    # ponytail: dịch vụ Read Aloud của Edge hay đóng kết nối giữa chừng (lỗi 1006),
    # nên thử lại có giãn cách. Hỏng hẳn thì đổi mạng hoặc đổi giọng.
    for k in range(lan_thu):
        try:
            return asyncio.run(_mot_lan())
        except Exception as e:
            if k == lan_thu - 1:
                sys.exit(f"❌ edge-tts hỏng sau {lan_thu} lần với giọng {giong}: {e}")
            time.sleep(2 + 3 * k)
    return []


def _chuan(s: str) -> str:
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def gom_phu_de(tu: list[dict], loi: str) -> list[list[dict]]:
    """Chia lời thành từng cụm ngắn. Giữ dấu câu của kịch bản khi từng từ khớp với WordBoundary."""
    # Token chỉ có dấu câu như "–" không có WordBoundary, bỏ ra trước khi so.
    goc = [g for g in loi.split() if _chuan(g)]
    # So từng cặp, không chỉ so số từ: một token bị bỏ và một token bị tách sẽ bù nhau về số lượng.
    if len(goc) == len(tu) and all(_chuan(g) == _chuan(w["text"]) for g, w in zip(goc, tu)):
        tu = [dict(w, text=g) for w, g in zip(tu, goc)]
    cum, hien = [], []
    for w in tu:
        # Ngắt trước khi thêm, để không cụm nào vượt CAP_CHARS và tràn ra dòng thứ ba.
        if hien and sum(len(x["text"]) + 1 for x in hien) + len(w["text"]) > CAP_CHARS:
            cum.append(hien)
            hien = []
        hien.append(w)
        cham_cau = w["text"][-1:] in ".,!?:;" and len(hien) >= CAP_MIN
        if cham_cau or len(hien) >= CAP_WORDS:
            cum.append(hien)
            hien = []
    if hien:
        cum.append(hien)
    return cum


def dung_project(spec: dict, nguon: Path, proj: Path) -> dict:
    """Sinh giọng, tính mốc, viết index.html. Trả thông tin để bước kiểm tra dùng."""
    (proj / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for f in FONTS.glob("*.ttf"):
        shutil.copy2(f, proj / "assets" / "fonts" / f.name)

    giong = spec.get("voice", "vi-VN-HoaiMyNeural")
    toc_do = spec.get("rate", "+0%")
    brand = html.escape(spec.get("brand", ""))
    canh = spec["scenes"]
    n = len(canh)

    body, data_canh, data_cap, data_wipe = [], [], [], []
    seg = "".join(f'<div class="seg"><div id="p{i}-f" class="seg-f"></div></div>' for i in range(1, n + 1))
    body.append(f'      <div id="progress">{seg}</div>')
    t = 0.0
    for i, c in enumerate(canh, 1):
        # Bộ đệm giọng theo nội dung: sửa template rồi render lại thì không gọi edge-tts nữa.
        khoa = hashlib.sha1(f"{giong}|{toc_do}|{c['say']}".encode()).hexdigest()[:12]
        mp3, js = proj / "assets" / f"vo-{khoa}.mp3", proj / "assets" / f"vo-{khoa}.json"
        if mp3.is_file() and js.is_file():
            tu = json.loads(js.read_text(encoding="utf-8"))
        else:
            print(f"  giọng cảnh {i}/{n}")
            tu = doc_loi(c["say"], giong, toc_do, mp3)
            js.write_text(json.dumps(tu, ensure_ascii=False), encoding="utf-8")
        if not tu:
            print(f"  ⚠️ cảnh {i}: edge-tts không trả mốc từ nào, cảnh này sẽ không có phụ đề")
        am = do_dai(mp3)
        lead = 0.0 if i == 1 else LEAD
        dur = round(lead + am + (TAIL if i == n else GAP), 3)
        sid = f"s{i}"

        anh, thanh, pan = "", "", 0
        if c.get("image"):
            src = (nguon.parent / c["image"]).resolve()
            ten = f"img{i}{src.suffix.lower()}"
            shutil.copy2(src, proj / "assets" / ten)
            w, h = kich_thuoc_anh(src)
            pan = max(0, round(IMG_W * h / w - CARD_H))
            anh = f'<div id="{sid}-card" class="card"><img id="{sid}-img" src="assets/{ten}" alt=""></div>'
        else:
            thanh = f'<span id="{sid}-bar" class="bar"></span>'

        tieu_de = " ".join(f'<span class="tw">{html.escape(x)}</span>' for x in c["title"].split())
        body.append(
            f'      <div id="{sid}" class="clip scene{"" if c.get("image") else " solo"}" data-start="{t:.3f}" '
            f'data-duration="{dur:.3f}" data-track-index="1"><div class="scene-in">'
            f'<div id="{sid}-big" class="big" data-layout-ignore>{i:02d}</div>'
            f'<div id="{sid}-head" class="head"><span>{brand}</span><span class="num">{i:02d}<i> / {n:02d}</i></span></div>'
            f'<h1 id="{sid}-title" class="title">{tieu_de}{thanh}</h1>{anh}</div></div>')
        body.append(f'      <audio id="vo{i}" class="clip" data-start="{t + lead:.3f}" data-duration="{am:.3f}" '
                    f'data-track-index="5" data-volume="1" src="assets/{mp3.name}"></audio>')
        data_canh.append({"id": sid, "start": round(t, 3), "dur": dur, "img": bool(c.get("image")), "pan": pan})
        if i > 1:
            wid = f"t{i}"
            body.append(f'      <div id="{wid}" class="clip wipe" data-start="{t - WIPE / 2:.3f}" '
                        f'data-duration="{WIPE:.3f}" data-track-index="4" data-layout-allow-occlusion>'
                        f'<div id="{wid}-p" class="wipe-p"></div></div>')
            data_wipe.append({"id": wid, "start": round(t - WIPE / 2, 3), "dur": WIPE})

        cum = gom_phu_de(tu, c["say"])
        for k, g in enumerate(cum):
            cid = f"c{i}-{k + 1}"
            # Làm tròn trước khi trừ, để hai cụm liền nhau không chồng nhau 1 ms trên cùng track.
            bd = round(t if k == 0 else t + lead + g[0]["t"], 3)
            kt = round(t + dur if k == len(cum) - 1 else t + lead + cum[k + 1][0]["t"], 3)
            tu_html = " ".join(f'<span id="{cid}-w{j}" class="cw">{html.escape(w["text"])}</span>'
                               for j, w in enumerate(g))
            body.append(f'      <div id="{cid}" class="clip cap" data-start="{bd:.3f}" data-duration="{kt - bd:.3f}" '
                        f'data-track-index="3"><div id="{cid}-in" class="cap-in">{tu_html}</div></div>')
            data_cap.append({"id": cid, "start": round(bd, 3), "words": [
                {"id": f"{cid}-w{j}", "t": round(t + lead + w["t"], 3), "e": round(t + lead + w["e"], 3)}
                for j, w in enumerate(g)]})
        t = round(t + dur, 3)

    data = {"total": t, "scenes": data_canh, "caps": data_cap, "wipes": data_wipe}
    trang = (TEMPLATE.read_text(encoding="utf-8")
             .replace("__DURATION__", f"{t:.3f}")
             .replace("__ACCENT__", spec.get("accent", "#ffb000"))
             .replace("__DATA__", json.dumps(data))
             # Chữ của người dùng nằm trong BODY nên thay cuối cùng, chữ đó không bị thay tiếp.
             .replace("__BODY__", "\n".join(body)))
    (proj / "index.html").write_text(trang, encoding="utf-8")
    return data


def hyperframes(proj: Path, *tham_so: str) -> None:
    """Chạy CLI HyperFrames trong thư mục project.

    Trên Windows npx là npx.cmd nên tham số đi qua cmd.exe, ở đó `&` và `^` trong đường dẫn
    làm hỏng lệnh. Vì vậy chỉ truyền đường dẫn tương đối, không đưa đường dẫn của người dùng vào.
    """
    npx = shutil.which("npx")
    if not npx:
        sys.exit("❌ Không thấy npx. Cài Node 22.19 trở lên, rồi chạy doctor.py.")
    # Tắt telemetry và kiểm tra bản mới của HyperFrames, theo biến môi trường mà chính CLI đọc.
    env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", HYPERFRAMES_NO_UPDATE_CHECK="1",
               HYPERFRAMES_SKIP_SKILLS="1")
    _chay([npx, "--yes", f"hyperframes@{HF_VERSION}", *tham_so], cwd=proj, env=env)


def render(proj: Path, ra: Path, chat_luong: str) -> float:
    bd = time.time()
    # Soát bố cục trước: --strict của render chỉ chặn lỗi lint, không thấy chữ đè ảnh.
    # --no-craft bỏ lượt chấm nhịp đọc, đúng cách CLI gợi ý cho bước soát trước render.
    hyperframes(proj, "check", ".", "--no-craft", "--no-cache")
    tam = proj / "out.mp4"
    tam.unlink(missing_ok=True)
    hyperframes(proj, "render", ".", "-o", tam.name, "--quality", chat_luong, "--strict", "--quiet")
    shutil.move(tam, ra)
    return time.time() - bd


def kiem_tra(ra: Path, data: dict, thu_muc_khung: Path) -> list[Path]:
    """Đo lại file vừa render và trích một khung mỗi cảnh. Lệch quá ngưỡng thì thoát mã 1."""
    hinh, tieng, du_kien = do_dai(ra, "v"), do_dai(ra, "a"), data["total"]
    print(f"  dự kiến {du_kien:.2f}s, hình {hinh:.2f}s, tiếng {tieng:.2f}s")
    loi = []
    if abs(hinh - du_kien) > 0.1:
        loi.append(f"hình lệch kịch bản {hinh - du_kien:+.2f}s")
    if abs(tieng - hinh) > 0.2:
        loi.append(f"tiếng lệch hình {tieng - hinh:+.2f}s")

    thu_muc_khung.mkdir(parents=True, exist_ok=True)
    moc = [0.0] + [s["start"] + 0.6 * s["dur"] for s in data["scenes"]]
    khung = []
    for k, m in enumerate(moc):
        f = thu_muc_khung / f"khung-{k}-{m:05.1f}s.png"
        _chay(["ffmpeg", "-y", "-v", "error", "-ss", f"{m:.2f}", "-i", str(ra), "-frames:v", "1", str(f)])
        khung.append(f)
    if loi:
        sys.exit("❌ " + "; ".join(loi))
    return khung


def main() -> int:
    p = argparse.ArgumentParser(description="Dung video doc tu kich ban JSON bang HyperFrames")
    p.add_argument("kich_ban", help="file JSON kich ban")
    p.add_argument("ra", help="file MP4 dau ra")
    p.add_argument("--chat-luong", default="looks", choices=["draft", "looks", "delivery"],
                   help="draft de xem nhanh, looks la mac dinh cua HyperFrames")
    p.add_argument("--project", help="thu muc project HyperFrames; mac dinh nam trong thu muc tam")
    p.add_argument("--khung", help="thu muc luu khung trich ra; mac dinh nam trong thu muc tam")
    d = p.parse_args()

    if edge_tts is None:
        sys.exit("❌ Chưa cài edge-tts. Chạy:  pip install edge-tts")
    for lenh in ("ffmpeg", "ffprobe"):
        if not shutil.which(lenh):
            sys.exit(f"❌ Thiếu {lenh}. Chạy doctor.py để biết cách cài.")

    nguon = Path(d.kich_ban).resolve()
    ra = Path(d.ra).resolve()
    spec = doc_kich_ban(nguon)
    goc_tam = Path(tempfile.gettempdir()) / "ai-video-studio"
    # Project mặc định theo tên file MP4 và đường dẫn file kịch bản, để lần chạy sau dùng lại giọng.
    ma = hashlib.sha1(str(nguon).encode()).hexdigest()[:8]
    proj = Path(d.project).resolve() if d.project else goc_tam / f"hf-{ra.stem}-{ma}"
    thu_muc_khung = Path(d.khung).resolve() if d.khung else goc_tam / f"khung-{ra.stem}"

    print(f"1/3 dựng project tại {proj}")
    data = dung_project(spec, nguon, proj)
    print(f"2/3 render {len(data['scenes'])} cảnh, {data['total']:.1f}s, chất lượng {d.chat_luong}")
    ra.parent.mkdir(parents=True, exist_ok=True)
    giay = render(proj, ra, d.chat_luong)
    print(f"    xong sau {giay:.0f}s")
    print("3/3 kiểm tra")
    khung = kiem_tra(ra, data, thu_muc_khung)
    print(f"✅ {ra}  ({ra.stat().st_size / 1048576:.1f} MB)")
    print("Mở các khung này ra xem trước khi đăng:")
    for f in khung:
        print(f"  {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
