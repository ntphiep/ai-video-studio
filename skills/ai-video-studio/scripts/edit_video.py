"""Edit an existing video with ffmpeg: transcribe, burn word-by-word subtitles, reframe, loudness, join, cover.

Usage:
  python edit_video.py transcribe <video> <out.json> [--lang vi] [--model large-v3-turbo]
  python edit_video.py subs <video> <transcript.json> <out.mp4> [--size 64] [--y 0.62] [--color FFE800] [--max-letters 16]
  python edit_video.py reframe <video> <out.mp4> --to 9:16|16:9|1:1|4:5 [--mode crop|blur] [--x 0.5]
  python edit_video.py loudness <video> <out.mp4> [--lufs -14]
  python edit_video.py join <out.mp4> <video> <video> ... [--size 1080x1920]
  python edit_video.py cover <video> <seconds> <out.jpg>
  python edit_video.py --selftest

transcribe writes the media-use transcript format {"text", "words": [{"text", "start", "end"}]} plus an .srt next to it.
Cutting by transcript (remove ranges, fillers, silences) is media-use's transcript-cut.mjs, which reads that JSON:
  node <hyperframes skills>/media-use/scripts/transcript-cut.mjs --input in.mp4 --transcript t.json --cut-silence 0.8 --out cut.mp4
  It takes the video length from the last word's end, so anything after the last word is cut: check with --plan first.
subs groups 2 or 3 words like the HyperFrames captions (captions_hf.chunks) and colors the spoken word.
reframe crop keeps a window at --x (0 left, 1 right) of the source; blur fills the new frame with a blurred copy.
loudness measures once, then applies one fixed gain and a limiter (two-pass loudnorm squashes the mix when the gain
would push the true peak over its limit).
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252

sys.path.insert(0, str(Path(__file__).parent))
FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
RATIOS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def ff(*args, cwd=None):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, args)], check=True, cwd=cwd)


def probe(video):
    """Display size (phone videos store landscape pixels plus a 90/270 rotation that ffmpeg applies on decode)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", str(video)],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0] if j.get("streams") else {}
    w, h = s.get("width"), s.get("height")
    if any(abs(int(sd.get("rotation", 0))) in (90, 270) for sd in s.get("side_data_list", [])):
        w, h = h, w
    return w, h, float(j["format"]["duration"])


def has_audio(video):
    return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip())


def transcribe(video, out, lang, model):
    import numpy as np
    from faster_whisper import WhisperModel
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit(f"cannot read audio of {video}: {r.stderr.decode(errors='replace')[:300] or 'no audio stream'}")
    raw = r.stdout
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language=lang, word_timestamps=True, vad_filter=True,
                           condition_on_previous_text=False)
    segs = list(segs)
    words = [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)}
             for s in segs for w in s.words if w.word.strip()]
    out = Path(out)
    out.write_text(json.dumps({"text": " ".join(w["text"] for w in words), "words": words}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    out.with_suffix(".srt").write_text("".join(f"{i}\n{srt_t(s.start)} --> {srt_t(s.end)}\n{s.text.strip()}\n\n"
                                               for i, s in enumerate(segs, 1)), encoding="utf-8")
    print(f"{len(words)} words -> {out} and {out.with_suffix('.srt')}")


def srt_t(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def ass_t(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass(words, w, h, size, y, color, max_letters):
    """One Dialogue per spoken word: the whole group shows, the spoken word in color. Groups break at long pauses."""
    from captions_hf import chunks
    size = round(size * h / 1920) if w < h else round(size * h / 1080)  # --size is px at 1080x1920 or 1920x1080
    rgb = color.lstrip("#")
    hi = "{\\c&H%s%s%s&}" % (rgb[4:6], rgb[2:4], rgb[0:2])  # ASS colors are BGR
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV\n"
            f"Style: Cap,Be Vietnam Pro ExtraBold,{size},&H00FFFFFF,&H00000000,&H80000000,0,1,{max(size // 14, 3)},0,8,60,60,"
            f"{int(h * y)}\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n")
    runs, cur = [], []
    for wd in words:  # a pause over 0.6 s starts a new run, so a group never spans a silence
        if cur and wd["start"] - cur[-1]["end"] > 0.6:
            runs.append(cur); cur = []
        cur.append(wd)
    runs += [cur] if cur else []
    ev = []
    for run in runs:
        say = [x["text"] for x in run]
        for g in chunks(say, set(), max_letters):
            for k, i in enumerate(g):
                t0 = run[i]["start"] if k else run[g[0]]["start"]
                t1 = run[g[k + 1]]["start"] if k + 1 < len(g) else run[g[-1]]["end"]
                text = " ".join((hi + say[j] + "{\\c&HFFFFFF&}") if j == i else say[j] for j in g)
                ev.append([t0, max(t1, t0 + 0.05), text])
    for a, b in zip(ev, ev[1:]):  # a zero-length Whisper word must not overlap the next event (libass stacks them)
        a[1] = min(a[1], b[0]) if b[0] > a[0] else a[1]
    return head + "\n".join(f"Dialogue: 0,{ass_t(a)},{ass_t(b)},Cap,{x}" for a, b, x in ev) + "\n"


def subs(video, transcript, out, a):
    w, h, _ = probe(video)
    words = json.loads(Path(transcript).read_text(encoding="utf-8"))["words"]
    import shutil, tempfile
    out = Path(out).resolve()
    text = ass(words, w, h, a.size, a.y, a.color, a.max_letters)
    out.with_suffix(".ass").write_text(text, encoding="utf-8")  # kept next to the video for later edits
    # ffmpeg runs in a temp folder holding the .ass and the fonts: relative names need no Windows path escaping
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "s.ass").write_text(text, encoding="utf-8")
        shutil.copytree(FONTS, Path(tmp) / "fonts")
        ff("-i", Path(video).resolve(), "-vf", "subtitles=s.ass:fontsdir=fonts", "-c:a", "copy", "-c:v", "libx264",
           "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", out, cwd=tmp)
    print("wrote", out)


def reframe_filter(w, h, to, mode, x):
    W, H = RATIOS[to]
    if mode == "blur":
        return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,"
                f"eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")
    if w / h > W / H:  # source wider: keep full height, slide a window across
        cw = round(h * W / H / 2) * 2
        return f"crop={cw}:{h}:{round((w - cw) * x)}:0,scale={W}:{H},setsar=1"
    ch = round(w * H / W / 2) * 2
    return f"crop={w}:{ch}:0:{round((h - ch) * x)},scale={W}:{H},setsar=1"


def loudness(video, out, lufs):
    if not has_audio(video):
        sys.exit(f"{video} has no audio stream")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vn", "-af", "loudnorm=print_format=json", "-f", "null",
                          "-"], capture_output=True, text=True, encoding="utf-8").stderr
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    gain = lufs - float(m["input_i"])
    ff("-i", video, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
    print(f"{m['input_i']} LUFS -> gain {gain:+.2f} dB -> {out}")


def join(out, videos, size):
    W, H = map(int, size.split("x"))
    ins, f = [], []
    silent = []
    for i, v in enumerate(videos):
        ins += ["-i", v]
        if not has_audio(v):
            silent.append((i, probe(v)[2]))
    for k, (i, dur) in enumerate(silent):  # a clip without sound gets silence, so concat finds an audio stream
        ins += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    src = {i: len(videos) + k for k, (i, _) in enumerate(silent)}
    for i, v in enumerate(videos):
        f.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                 f"fps=30,format=yuv420p[v{i}];[{src.get(i, i)}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
    f.append("".join(f"[v{i}][a{i}]" for i in range(len(videos))) + f"concat=n={len(videos)}:v=1:a=1[v][a]")
    ff(*ins, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
    print("wrote", out)


def selftest():
    assert srt_t(3725.5) == "01:02:05,500" and ass_t(65.25) == "0:01:05.25"
    words = [{"text": t, "start": s, "end": s + .3} for t, s in (("Một", 0), ("hai", .4), ("ba", .8), ("bốn", 3.0))]
    a = ass(words, 1080, 1920, 64, .62, "FFE800", 16)
    ev = [l for l in a.splitlines() if l.startswith("Dialogue")]
    assert srt_t(2.9996) == "00:00:03,000"
    assert len(ev) == 4 and "00E8FF" in ev[0] and ev[-1].endswith("Cap,{\\c&H00E8FF&}bốn{\\c&HFFFFFF&}"), ev  # pause splits
    assert reframe_filter(1920, 1080, "9:16", "crop", .5).startswith("crop=608:1080:656:0")
    assert reframe_filter(1080, 1920, "16:9", "crop", 0).startswith("crop=1080:608:0:0")
    print("edit_video selftest ok")


def main():
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("transcribe"); t.add_argument("video"); t.add_argument("out")
    t.add_argument("--lang", default="vi"); t.add_argument("--model", default="large-v3-turbo")
    s = sp.add_parser("subs"); s.add_argument("video"); s.add_argument("transcript"); s.add_argument("out")
    s.add_argument("--size", type=int, default=64); s.add_argument("--y", type=float, default=0.62)
    s.add_argument("--color", default="FFE800"); s.add_argument("--max-letters", type=int, default=16)
    r = sp.add_parser("reframe"); r.add_argument("video"); r.add_argument("out")
    r.add_argument("--to", choices=RATIOS, required=True); r.add_argument("--mode", choices=("crop", "blur"), default="crop")
    r.add_argument("--x", type=float, default=0.5)
    l = sp.add_parser("loudness"); l.add_argument("video"); l.add_argument("out"); l.add_argument("--lufs", type=float, default=-14)
    j = sp.add_parser("join"); j.add_argument("out"); j.add_argument("videos", nargs="+"); j.add_argument("--size", default="1080x1920")
    c = sp.add_parser("cover"); c.add_argument("video"); c.add_argument("t", type=float); c.add_argument("out")
    a = p.parse_args()
    if a.cmd == "transcribe":
        transcribe(a.video, a.out, a.lang, a.model)
    elif a.cmd == "subs":
        subs(a.video, a.transcript, a.out, a)
    elif a.cmd == "reframe":
        w, h, _ = probe(a.video)
        ff("-i", a.video, "-vf" if a.mode == "crop" else "-filter_complex", reframe_filter(w, h, a.to, a.mode, a.x),
           "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", a.out)
        print("wrote", a.out)
    elif a.cmd == "loudness":
        loudness(a.video, a.out, a.lufs)
    elif a.cmd == "join":
        join(a.out, a.videos, a.size)
    elif a.cmd == "cover":
        ff("-ss", a.t, "-i", a.video, "-frames:v", 1, "-q:v", 2, a.out)
        print("wrote", a.out)


if __name__ == "__main__":
    main()
