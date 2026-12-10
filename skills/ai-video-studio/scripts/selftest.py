#!/usr/bin/env python3
"""Tự kiểm phần logic dễ vỡ của skill, chạy hoàn toàn offline.

Vì sao cần: những chỗ dễ sai nhất trong skill này đều là chỗ KHÔNG gọi API thật
nên không ai thử, mà khi hỏng thì hỏng đắt. Cụ thể là vòng chờ operation sinh
video: credit đã bị trừ ngay khi operation được tạo, nên một lỗi mạng thoáng qua
mà làm script thoát sớm là mất trắng clip đã trả tiền.

Test ở đây KHÔNG gọi mạng, không tốn credit, chạy trong một giây. Chạy nó sau
mỗi lần sửa `generate_video.py`.

    python selftest.py
    python selftest.py -v     # in chi tiết từng bước

Đây là test logic offline, không thay thế việc gọi API thật một lần để xác minh
schema. Xem evals/evals.json cho phần kiểm chứng có gọi thật.
"""

from __future__ import annotations

import argparse
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import generate_video as gv

_LOI: list[str] = []
_DAT = 0


def kiem(ten: str, dieu_kien: bool, chi_tiet: str = "") -> None:
    global _DAT
    if dieu_kien:
        _DAT += 1
        print(f"  ĐẠT   {ten}")
    else:
        _LOI.append(f"{ten} — {chi_tiet}")
        print(f"  HỎNG  {ten}   {chi_tiet}")


def _chay_im(ham, *a, **kw):
    """Chạy hàm, nuốt output, trả (ket_qua, van_ban_da_in)."""
    b = io.StringIO()
    with redirect_stdout(b):
        kq = ham(*a, **kw)
    return kq, b.getvalue()


def test_poll(chi_tiet: bool) -> None:
    print("\nVòng chờ operation sinh video (poll_operation)")
    that = gv._get
    ngu = gv.time.sleep
    gv.time.sleep = lambda s: None  # khỏi chờ thật
    try:
        # 1. Sống sót qua mất mạng rồi lỗi 5xx, cuối cùng vẫn lấy được clip.
        kich_ban = [
            (0, {"error": {"message": "getaddrinfo failed"}}),
            (0, {"error": {"message": "getaddrinfo failed"}}),
            (500, {"error": {"message": "backend hiccup"}}),
            (200, {"done": False}),
            (200, {"done": True, "response": {"video": {"uri": "http://x/v.mp4"}}}),
        ]
        dem = {"i": 0}

        def theo_kich_ban(url):
            k = kich_ban[min(dem["i"], len(kich_ban) - 1)]
            dem["i"] += 1
            return k

        gv._get = theo_kich_ban
        (st, body), _ = _chay_im(gv.poll_operation, "operations/a", "K", timeout=600)
        kiem(
            "sống sót qua 2 lần mất mạng và 1 lỗi 500",
            st == 200 and body.get("done") is True,
            f"nhận status={st}",
        )

        # 2. Lỗi mạng liên tục thì phải đầu hàng, không lặp vô tận.
        gv._get = lambda url: (0, {"error": {"message": "mất mạng mãi"}})
        (st, _b), _ = _chay_im(gv.poll_operation, "operations/a", "K", timeout=600)
        kiem("đầu hàng sau khi lỗi mạng lặp quá ngưỡng", st in (0, 504), f"status={st}")

        # 3. Lỗi 400 là sai payload, thử lại vô ích nên phải dừng ngay.
        d2 = {"n": 0}

        def loi400(url):
            d2["n"] += 1
            return 400, {"error": {"message": "sai payload"}}

        gv._get = loi400
        (st, _b), _ = _chay_im(gv.poll_operation, "operations/a", "K", timeout=600)
        kiem("lỗi 400 dừng ngay sau đúng 1 lần gọi", st == 400 and d2["n"] == 1,
             f"status={st}, gọi {d2['n']} lần")

        # 4. done=true KÈM error là THẤT BẠI, không được coi là thành công.
        #    Quy ước Long-Running Operation của Google: xong thì mang hoặc
        #    `response` hoặc `error`. Bỏ sót nhánh này thì extract_uri sẽ báo
        #    "không thấy uri" và giấu mất lý do thật.
        gv._get = lambda url: (200, {"done": True, "error": {
            "code": 3, "status": "INVALID_ARGUMENT",
            "message": "prompt bị bộ lọc an toàn từ chối"}})
        (st, body), _ = _chay_im(gv.poll_operation, "operations/a", "K", timeout=600)
        kiem("done kèm error bị coi là thất bại chứ không phải thành công",
             st == gv.OPERATION_THAT_BAI, f"status={st}, đáng lẽ {gv.OPERATION_THAT_BAI}")
        _, in_ra = _chay_im(gv.handle_error, gv.OPERATION_THAT_BAI, body)
        kiem("thông báo lỗi nói đúng lý do thật",
             "bộ lọc an toàn" in in_ra, f"đã in: {in_ra[:80]}")
        quyet_dinh, _ = _chay_im(gv.handle_error, gv.OPERATION_THAT_BAI, body)
        kiem("và bảo dừng chứ không thử lại", quyet_dinh == "stop",
             f"trả về {quyet_dinh!r}")

        # 5. Hết giờ phải trả lại operation name, vì clip đã bị tính tiền rồi.
        gv._get = lambda url: (200, {"done": False})
        (st, body), _ = _chay_im(gv.poll_operation, "operations/xyz", "K", timeout=0.001)
        msg = (body.get("error") or {}).get("message", "")
        kiem("hết giờ vẫn trả operation name để hỏi lại", st == 504 and "operations/xyz" in msg,
             f"status={st}, thông báo: {msg[:60]}")
    finally:
        gv._get = that
        gv.time.sleep = ngu


def test_get_khong_nem() -> None:
    print("\nHàm _get không bao giờ được ném ngoại lệ")
    that = gv.urllib.request.urlopen

    def no_tung(*a, **kw):
        raise gv.urllib.error.URLError("mạng chết")

    gv.urllib.request.urlopen = no_tung
    try:
        st, body = gv._get("https://khong-ton-tai.invalid/x")
        kiem("lỗi mạng trả status 0 thay vì ném", st == 0, f"status={st}")
        kiem("kèm thông báo đọc được", bool((body.get("error") or {}).get("message")))
    except Exception as e:
        kiem("lỗi mạng trả status 0 thay vì ném", False, f"đã ném {type(e).__name__}: {e}")
    finally:
        gv.urllib.request.urlopen = that


def test_retry_delay() -> None:
    print("\nĐọc retryDelay theo chuẩn RetryInfo của Google")
    kiem(
        "đọc được '27s' thành 27.0",
        gv._retry_delay(
            {"error": {"details": [
                {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "27s"}
            ]}}
        ) == 27.0,
    )
    kiem("không có details thì trả None", gv._retry_delay({"error": {}}) is None)
    kiem("giá trị rác thì trả None chứ không nổ",
         gv._retry_delay({"error": {"details": [{"retryDelay": "abc"}]}}) is None)


def test_phu_de() -> None:
    print("\nChia phụ đề của render_hyperframes.py")
    import render_hyperframes as rh

    def tu(*ds):
        return [{"text": x, "t": k * 0.3, "e": k * 0.3 + 0.25} for k, x in enumerate(ds)]

    # edge-tts trả từ không kèm dấu câu; số từ khớp thì phải lấy lại chữ của kịch bản.
    cum = rh.gom_phu_de(tu("Ôn", "thi", "cert", "AWS", "đọc", "mãi"), "Ôn thi cert AWS, đọc mãi.")
    kiem("giữ dấu câu của kịch bản", cum[0][-1]["text"] == "AWS,", f"cụm đầu kết thúc bằng {cum[0][-1]['text']!r}")
    kiem("ngắt cụm ở dấu phẩy khi cụm đã đủ dài", [len(c) for c in cum] == [4, 2], f"{[len(c) for c in cum]}")
    kiem("thay chữ mà giữ nguyên mốc thời gian", cum[0][1]["t"] == 0.3 and cum[0][1]["e"] == 0.55)
    # edge-tts tách token thì dùng chữ của edge-tts, không được ghép sai chữ vào sai mốc.
    cum = rh.gom_phu_de(tu("SAP", "C02", "Hub"), "SAP-C02 Hub")
    kiem("lệch số từ thì giữ chữ của edge-tts", [w["text"] for w in cum[0]] == ["SAP", "C02", "Hub"])
    # Một token bị bỏ và một token bị tách bù nhau về số lượng: vẫn phải giữ chữ của edge-tts.
    cum = rh.gom_phu_de(tu("SAP", "C02", "Hub", "có"), "SAP-C02 Hub có thể")
    kiem("số từ khớp nhưng chữ lệch thì giữ chữ của edge-tts",
         [w["text"] for w in cum[0]] == ["SAP", "C02", "Hub", "có"])
    cum = rh.gom_phu_de(tu("ba", "website", "miễn", "phí"), "ba website – miễn phí.")
    kiem("bỏ token chỉ có dấu câu trước khi so", cum[0][-1]["text"] == "phí.", f"{cum[0][-1]['text']!r}")
    cum = rh.gom_phu_de(tu(*["từ"] * 23), " ".join(["từ"] * 23))
    kiem("không cụm nào vượt giới hạn số từ", max(len(c) for c in cum) <= rh.CAP_WORDS
         and sum(len(c) for c in cum) == 23, f"{[len(c) for c in cum]}")
    dai = ["certification-" + str(k) for k in range(8)]
    cum = rh.gom_phu_de(tu(*dai), " ".join(dai))
    kiem("không cụm nào vượt giới hạn ký tự",
         max(len(" ".join(w["text"] for w in c)) for c in cum) <= rh.CAP_CHARS, f"{[len(c) for c in cum]}")


def test_moc_thoi_gian() -> None:
    print("\nMốc thời gian của render_hyperframes.py, không gọi edge-tts hay ffprobe")
    import json
    import re
    import tempfile
    from pathlib import Path
    import render_hyperframes as rh

    am = {"Một hai ba bốn, năm sáu bảy.": 2.4, "Tám chín.": 1.1, "Mười mười một mười hai.": 1.7}

    def gia_doc_loi(text, giong, toc_do, mp3):
        mp3.write_bytes(text.encode())
        return [{"text": x, "t": k * 0.3, "e": k * 0.3 + 0.25} for k, x in enumerate(text.split())]

    goc = rh.doc_loi, rh.do_dai
    rh.doc_loi, rh.do_dai = gia_doc_loi, lambda f, luong=None: am[f.read_text(encoding="utf-8")]
    try:
        with tempfile.TemporaryDirectory() as thu_muc:
            proj = Path(thu_muc)
            spec = {"scenes": [{"title": f"Cảnh {k}", "say": x} for k, x in enumerate(am, 1)]}
            data = rh.dung_project(spec, proj / "kich-ban.json", proj)
            trang = (proj / "index.html").read_text(encoding="utf-8")
    finally:
        rh.doc_loi, rh.do_dai = goc

    canh = data["scenes"]
    kiem("các cảnh nối liền nhau", all(abs(a["start"] + a["dur"] - b["start"]) < 1e-6
                                       for a, b in zip(canh, canh[1:])))
    kiem("tổng thời lượng bằng tổng các cảnh", abs(sum(c["dur"] for c in canh) - data["total"]) < 1e-6,
         f"{data['total']}")
    kiem("cảnh 1 dài bằng giọng cộng nghỉ", abs(canh[0]["dur"] - (2.4 + rh.GAP)) < 1e-6)
    kiem("cảnh cuối giữ thêm TAIL", abs(canh[-1]["dur"] - (rh.LEAD + 1.7 + rh.TAIL)) < 1e-6)
    kiem("tấm chuyển cảnh bắt đầu trước nhát cắt nửa thời lượng",
         [w["start"] for w in data["wipes"]] == [round(c["start"] - rh.WIPE / 2, 3) for c in canh[1:]])
    clip = [(c, float(b), float(d)) for c, b, d in
            re.findall(r'id="(c\d+-\d+)" class="clip cap" data-start="([\d.]+)" data-duration="([\d.]+)"', trang)]
    for k, c in enumerate(canh, 1):
        cua = [x for x in clip if x[0].startswith(f"c{k}-")]
        lien = all(abs(a[1] + a[2] - b[1]) < 1e-9 for a, b in zip(cua, cua[1:]))
        kiem(f"phụ đề cảnh {k} nối liền, phủ đúng cả cảnh", lien and abs(cua[0][1] - c["start"]) < 1e-9
             and abs(cua[-1][1] + cua[-1][2] - c["start"] - c["dur"]) < 2e-3, f"{cua}")
    kiem("không còn placeholder nào trong HTML", not re.search(r"__(DURATION|ACCENT|BODY|DATA)__", trang))
    json.loads(re.search(r"const D = (\{.*\});", trang).group(1))


def main() -> int:
    p = argparse.ArgumentParser(description="Tu kiem logic offline cua skill")
    p.add_argument("-v", "--verbose", action="store_true")
    d = p.parse_args()

    print("Tự kiểm ai-video-studio (offline, không tốn credit)")
    test_poll(d.verbose)
    test_get_khong_nem()
    test_retry_delay()
    test_phu_de()
    test_moc_thoi_gian()

    print(f"\n{_DAT} đạt, {len(_LOI)} hỏng")
    if _LOI:
        print("\nCác mục hỏng:")
        for l in _LOI:
            print(f"  - {l}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
