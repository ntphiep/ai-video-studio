# Quy trình làm 1 video, 9 bước

Mọi loại video đi qua 9 bước dưới, theo đúng thứ tự. Bước nào chưa đạt thì chưa sang bước sau. Phần riêng của từng loại nằm ở file `type-*.md`.

<!-- MUCLUC:BAT-DAU (sinh bang scripts/gen_toc.py, dung sua tay) -->
**Mục lục** (số dòng để đọc thẳng đúng đoạn, không cần nạp cả file)

- 1. Chọn loại video, dòng 18
- 2. 9 bước, dòng 29
- 3. Câu hỏi bắt buộc ở bước 2, dòng 43
- 4. Lệnh mẫu cho 1 short, dòng 61
- 5. Bàn giao, dòng 89
- 6. Giữ token thấp, dòng 103
- 7. Khi người dùng chê, dòng 113
- 8. Chọn chủ đề, tiêu đề, thumbnail, dòng 121

<!-- MUCLUC:KET-THUC -->
## 1. Chọn loại video

| Người dùng muốn | Loại | Template | Đọc tiếp |
|---|---|---|---|
| Short dọc giải thích 1 chuyện, dựa trên tư liệu thật | short giải thích | `assets/templates/short-9x16/` | `type-short-explainer.md` |
| Sửa video đã quay: cắt, phụ đề, đổi tỉ lệ, chỉnh độ to | edit | không cần | `type-edit.md` |
| Video ngang 16:9 giải thích, hoặc slideshow ảnh có lời | explainer 16:9, slideshow | `assets/templates/explainer-16x9/`, `assets/templates/slideshow/` | `type-explainer-16x9.md` |
| Cảnh quay do AI sinh: Google Flow, Veo, Nano Banana | cảnh quay AI | không cần | `type-ai-footage.md` |

Một video có thể trộn loại: short giải thích chèn 2 cảnh quay AI thì đọc cả `type-short-explainer.md` và `type-ai-footage.md`.

## 2. 9 bước

| Bước | Việc | Lệnh hoặc file | Đạt khi |
|---|---|---|---|
| 1 Brief | Chọn chủ đề theo mục 8, rồi ghi 6 dòng: chủ đề, người xem, nền tảng, tỉ lệ, độ dài, ngôn ngữ | đầu file `ghi-chep.md` của project, `scan_outliers.py` | Chủ đề có outlier cùng ngách; người dùng đọc và đồng ý |
| 2 Hỏi quyết định sáng tạo | Hỏi bằng `AskUserQuestion`, mỗi câu 2 tới 3 phương án, phương án khuyên đứng đầu | bảng ở mục 3 | Có câu trả lời cho mọi dòng của bảng mục 3 |
| 3 Nghiên cứu nguồn thật | Mỗi câu khẳng định có 1 nguồn kèm URL; tải ảnh, scan, bản ghi thật; đo 3 video mẫu cùng loại | `nguon.md`, `grab_web.py`, `measure_video.py` | Không câu nào trong kịch bản thiếu nguồn |
| 4 Kịch bản | Viết `script.json`: `say` là phụ đề, `speak` là chữ cho TTS (text-to-speech, máy đọc chữ) đọc | `craft.md` mục 1 | Người dùng duyệt bằng chữ trước khi sinh giọng; người dùng bận thì duyệt bản 5 dòng: ý chính 1 câu, câu mở, các chặng, câu kết, câu hỏi bình luận. Không duyệt thì chưa dựng |
| 5 Giọng | Sinh giọng, Whisper nghe lại, dòng nghe kém thì sinh lại | `make_voice.py`, `voice.md` | Không dòng nào dưới 80%; người dùng nghe giọng mẫu |
| 6 Dựng | Chép template, ghi `"scene"` vào dòng mở mỗi cảnh, chạy `captions_hf.py` để ghi phụ đề và đặt giờ cảnh theo giọng; làm demo 10 tới 20 giây trước | `new_project.py`, `captions_hf.py`, `hf.py`, `hyperframes.md` | `hf.py <dir> check --json` không lỗi; người dùng duyệt demo |
| 7 Đo | Render, đo số và xem ảnh ghép 30 khung | `measure_video.py <video> <out> --sheet <sheet.jpg>`, `edit_video.py loudness` | Đạt ngưỡng ở `craft.md` mục 4 |
| 8 Checklist tự soát | Đi từng dòng checklist, sửa rồi đo lại | `craft.md` mục 5 | Mọi dòng đạt |
| 9 Bàn giao | Ghi file bàn giao, nhắn người dùng 1 câu kết quả kèm đường dẫn | `ban-giao.json` ở mục 5 | Người dùng duyệt video |

## 3. Câu hỏi bắt buộc ở bước 2

| Quyết định | Phương án hay gặp | Mặc định khi người dùng bảo tự chọn |
|---|---|---|
| Giọng | Gemini Iapetus, edge-tts `vi-VN-HoaiMyNeural`, giọng tự thu | Gemini Iapetus, giọng Bắc |
| Vùng miền và nhịp | Bắc, Nam; nhịp nhanh như người nói 250 âm tiết mỗi phút | Bắc, nhịp nhanh |
| Style hình | giấy và mực risograph, nền tối kinetic type, ảnh tư liệu cắt dán | style của template đang dùng |
| Nhạc | không nhạc, nhạc nền nhỏ, nhạc theo nhịp có SFX | nhạc nền nhỏ dưới lời 12 tới 17 dB |
| Hook | câu hỏi về thứ quen, bóc ngộ nhận, neo chuyện Việt | xem `craft.md` mục 1 |
| Độ dài và tỉ lệ | 40 tới 60 giây 9:16; 3 tới 8 phút 16:9 | 45 giây 9:16 |
| Nguồn hình | ảnh public domain, chụp website, cảnh quay AI | public domain trước |

- Thử style mới: viết 1 trang style có bảng giây, luật hình, danh sách lỗi; giao `agy` (Gemini, hạn mức riêng) dựng demo 8 tới 20 giây, rồi 1 lượt phê bình riêng đếm lỗi và sửa [JmR5zS42Bt8 t=870s, 1110s].
- Video dài, bước 3: lấy field `heatmap` của 3 video cùng ngách bằng `yt-dlp --skip-download --write-info-json <url>`, ghi mốc đỉnh và lý do; bỏ đỉnh ngay sau đoạn quảng cáo.
- Câu có đáp án trong doc, giấy phép hay số đo thì tự tra rồi chốt, không hỏi.
- Câu hỏi đứng riêng được: người dùng có thể chỉ thấy hộp câu hỏi.
- SFX là hiệu ứng âm thanh ngắn như click, whoosh.

## 4. Lệnh mẫu cho 1 short

Chạy mọi script bằng Python của venv do `scripts/setup.py` tạo; CLI HyperFrames gọi qua `scripts/hf.py`. `<skill>` là thư mục skill mà `SKILL.md` ghi; `<project>` là folder của video.

```bash
PY=~/.ai-video-studio/venv/bin/python        # Windows: ~/.ai-video-studio/venv/Scripts/python.exe
S=<skill>/scripts
P=<project>

$PY $S/new_project.py short-9x16 $P --engine gemini --voice Iapetus
# edit $P/script.json ("scene" on the line that opens each scene), $P/web.json, $P/index.html
$PY $S/grab_web.py $P
$PY $S/make_voice.py $P
$PY $S/captions_hf.py $P                      # captions, scene times, root and data-kit-full length from the voice
$PY $S/hf.py $P check --json
$PY $S/hf.py $P snapshot --at 1,5,10
$PY $S/hf.py $P render -o work/render.mp4 --quiet
$PY $S/edit_video.py loudness $P/work/render.mp4 $P/ten-video.mp4 --lufs -14
$PY $S/measure_video.py $P/ten-video.mp4 $P/work/do --sheet $P/work/sheet.jpg
$PY $S/edit_video.py cover $P/ten-video.mp4 1.0 $P/bia.jpg
```

- Khối lệnh chạy được trong bash và zsh; PowerShell đặt `$PY = "$HOME\.ai-video-studio\venv\Scripts\python.exe"` rồi gọi `& $PY $S\hf.py $P check --json`.
- `new_project.py` không có `--engine` thì giữ giọng của template (`edge`); `--engine gemini --voice Iapetus` đổi engine, giọng, model và style trong `script.json`.
- Độ dài video bằng giọng cộng 0,3 giây mà không sửa tay: `captions_hf.py` ghi `data-duration` của root và mọi clip `data-kit-full`, đặt `data-start` mỗi cảnh theo dòng có `"scene"`, đặt SFX theo `data-at`.
- Xem ảnh `work/sheet.jpg` thay vì đọc từng khung: 1 ảnh thấy cả video, ít token.
- `snapshot` ghi PNG vào `.hyperframes/artifacts/snapshots/` của project, theo skill `hyperframes-cli`.

## 5. Bàn giao

File `ban-giao.json` ở gốc project chỉ chứa phần sản xuất; phần đăng bài thuộc việc khác.

| Field | Ví dụ |
|---|---|
| `slug` | `"chu-v"` |
| `video_path`, `thumbnail` | đường dẫn tuyệt đối tới mp4 và `bia.jpg` |
| `duration_s`, `aspect`, `language` | `48.2`, `"9:16"`, `"vi"` |
| `credits` | 1 dòng duy nhất hoặc rỗng, xem `assets-and-licenses.md` mục 3 |
| `ai_generated` | `true` khi có giọng hay hình do AI sinh |
| `measures` | LUFS (Loudness Units Full Scale, đơn vị đo độ to), true peak, khoảng nghỉ dài nhất, đứng hình dài nhất (`longest_freeze_s` của `measure_video.py`) |
| `approved_by_user` | `false` cho tới khi người dùng duyệt |

## 6. Giữ token thấp

- Lần đầu làm 1 loại video, dùng model mạnh để phân tích mẫu và viết khuôn; lần sau chạy theo khuôn bằng model rẻ hơn [V8gQpY-v8uw t=200-300s].
- Làm demo 10 tới 20 giây, duyệt style rồi mới làm bản dài [wLCtK0xmvbE t=150-165s].
- Lời sửa ghi mốc giây và thứ cần đổi, ví dụ "giây 12,4: phụ đề tối đa 4 từ", không ghi "làm hay hơn" [V8gQpY-v8uw t=630-665s].
- Xem ảnh ghép và `snapshot` trước khi render cả video [V8gQpY-v8uw t=735-750s].
- Xong 1 video thì ghi bàn giao và mở phiên mới [V8gQpY-v8uw t=660-720s].
- Cắt, phụ đề, zoom tốn ít token; motion graphic và cảnh AI tốn nhiều, nên dồn hiệu ứng vào đoạn đầu [Gh1YHwx-wCU t=540-570s] [TW2d7ed7gYA t=1320-1370s].
- Khi phần lớn timeline là footage gốc, chỉ render lớp overlay rồi ghép bằng FFmpeg [xbCKxfWlIO0 t=810-840s].

## 7. Khi người dùng chê

1. Ghi ngay lời chê nguyên văn: `add_lesson.py add "<lời>"`, trạng thái chờ duyệt, vào `~/.ai-video-studio/lessons.md`.
2. Sửa đúng chỗ bị chê, đo lại, gửi lại.
3. Hết lượt duyệt, đề xuất luật và cách kiểm tra cho từng lời; người dùng đồng ý câu chữ thì `add_lesson.py agree <số> --rule ... --check ...`.
4. Luật nên áp cho mọi người dùng thì `add_lesson.py export` rồi đưa vào `references/lessons.md` của repo, hoặc mở issue ở https://github.com/ntphiep/ai-video-studio/issues.
5. Lỗi lặp ở template thì báo người giữ `assets/templates/` sửa khuôn, không vá riêng từng project.

## 8. Chọn chủ đề, tiêu đề, thumbnail

Video dài đầu tiên của kênh mẫu flop: 7 view sau 1 ngày, người xem ở lại trung bình 20% độ dài. Chủ đề tiếng Anh cho người xem Việt, tiêu đề do máy đặt không dựa trên video nào đã thắng. Các luật dưới chặn lỗi đó.

| Việc | Cách làm | Đạt khi |
|---|---|---|
| Tìm chủ đề đã thắng trong ngách | `scan_outliers.py --query "<cụm 1>" --query "<cụm 2>" --out <dir>/nguon/outliers.json`, 5 tới 10 cụm | Chủ đề chọn giống ít nhất 1 video gấp 20 lần trung vị kênh của nó |
| Hỏi chính YouTube | YouTube Studio, tab Nghiên cứu: tìm cụm, lọc Video, bấm Phân tích video để lấy mẫu tiêu đề; Hỏi Studio: "khán giả kênh này muốn xem video dài nào về X" | Chép nguyên văn vào `nguon/` |
| Mổ video outlier | Lấy phụ đề `yt-dlp --skip-download --write-auto-subs --sub-langs vi <url>`, ghi câu mở 30 giây, các chặng, câu kết | Kịch bản mượn cấu trúc, không chép lời |
| Đặt tiêu đề | Mỗi tiêu đề chỉ ra outlier cùng ngách dùng cùng công thức; dưới 60 ký tự; có 1 từ cụ thể người xem chưa biết, đặt trong ngoặc kép; chỉ hứa điều video làm được | 3 tiêu đề, mỗi tiêu đề 1 công thức khác nhau |
| Thumbnail | 1 tư liệu thật khoanh 1 chi tiết, chữ trên hình tối đa 4 từ, không lặp tiêu đề | 3 thumbnail đi cặp với 3 tiêu đề |
| Đăng | Chạy Test & compare của YouTube Studio với 3 cặp tiêu đề và thumbnail | Studio chọn bản thắng theo thời gian xem |

- Chủ đề người xem tự thấy mình trong đó thắng chủ đề về nước khác: video tiếng Anh cao nhất cho người Việt trong lần quét 43 kênh kiến thức chỉ 245.007 view, video tiếng Việt cổ cao nhất 1,5 triệu view.
- Tiêu đề outlier ngách ngôn ngữ đều có từ cụ thể trong ngoặc kép: "Văn" và "Thị" 166 lần trung vị, "Xỏ Lá Ba Que" 101 lần.
- Kênh dưới 1.000 subscriber chỉ được YouTube thử với rất ít người; tỉ lệ nhấp và thời gian xem của 100 lượt hiển thị đầu quyết định video có được đẩy tiếp không (suy luận từ số đo của kênh mẫu).
- Luật tiêu đề lấy từ skill `title-formulas` của repo https://github.com/TubeLabHQ/youtube-research-skills; phần tra số liệu của skill đó cần TubeLab, `scan_outliers.py` thay được.

