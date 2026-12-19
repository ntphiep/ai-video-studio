---
name: ai-video-studio
description: >
  Sản xuất video ngắn và video giải thích bằng AI, từ tư liệu thật: short dọc 9:16 giải thích
  1 chuyện, edit video có sẵn (cắt theo lời, phụ đề, đổi tỉ lệ, chuẩn độ to), explainer ngang
  16:9 và slideshow ảnh có lời, cảnh quay AI qua Google Flow, Veo, Gemini Omni, Nano Banana.
  Dựng bằng HyperFrames (HTML thành MP4 trên máy), giọng Gemini TTS, edge-tts hoặc giọng tự thu.
  Dùng khi người dùng muốn làm, sửa, đo hay soát 1 video, hoặc nhắc "HyperFrames", "short",
  "reels", "explainer", "slideshow", "phụ đề", "đổi tỉ lệ", "Google Flow", "Veo", "Omni",
  "Nano Banana", "giọng đọc", "AI slop". KHÔNG dùng cho chiến lược kênh, branding hay đăng bài.
compatibility: python 3.10+ (có module venv), ffmpeg, node 22.19+ cho render HyperFrames; venv ~/.ai-video-studio/venv tạo bằng scripts/setup.py; GEMINI_API_KEY cho giọng Gemini (hoặc Composio CLI đã nối toolkit gemini) và cảnh quay AI
---

# ai-video-studio

Plugin làm video ít token: script lo phần máy móc, template lo bố cục, Claude lo hỏi, viết kịch bản và soát. Nhãn bằng chứng giữ nguyên mức: `[live]` tự chạy, `[doc URL ngày]` đọc doc chính thức, `[<id> t=...s]` thấy trong video, `[chưa xác minh]` chưa ai thử.

Thư mục skill trên máy này là `${CLAUDE_SKILL_DIR}`. Trong mọi file `references/`, `<skill>` nghĩa là thư mục đó: cài qua plugin thì nằm trong cache plugin của Claude Code, cài bằng symlink thì nằm ở `~/.claude/skills/ai-video-studio`.

## Bước 0. Chọn loại video

| Người dùng muốn | Template | Đọc |
|---|---|---|
| Short dọc 30 tới 60 giây giải thích 1 chuyện từ nguồn thật | `assets/templates/short-9x16/` | `references/type-short-explainer.md` |
| Sửa video đã quay: cắt, phụ đề, đổi tỉ lệ, độ to, ảnh bìa | không cần | `references/type-edit.md` |
| Video ngang giải thích 1 ý, hoặc chuỗi ảnh tư liệu có giọng kể | `assets/templates/explainer-16x9/`, `assets/templates/slideshow/` | `references/type-explainer-16x9.md` |
| Cảnh quay hoặc ảnh do AI sinh | không cần | `references/type-ai-footage.md` |

Mọi loại đi cùng quy trình 9 bước ở `references/workflow.md`; đọc file đó trước tiên.

## Luật không được bỏ

1. Hỏi trước khi làm. Giọng, vùng miền, style, nhạc, hook, độ dài, nguồn hình phải hỏi bằng `AskUserQuestion` trước khi viết kịch bản; đọc `references/lessons.md` và `~/.ai-video-studio/lessons.md` trước đó.
2. Ưu tiên cái thật. Ảnh thật, bài viết thật chụp bằng `grab_web.py`, video thật; ảnh AI chỉ cho cảnh không có tư liệu.
3. Mỗi video sửa template, không viết HTML từ đầu. Template và `assets/kit/kit.js` đã có vùng an toàn, phụ đề, chuyển động.
4. Demo 10 tới 20 giây cho người dùng duyệt trước khi làm cả bài.
5. Đo file thật trước khi nói xong. Chạy `measure_video.py <video> <out> --sheet <sheet.jpg>`, xem ảnh ghép, đi checklist `references/craft.md` mục 5.
6. Không dấu chấm giữa câu U+00B7 và gạch ngang dài ở bất kỳ đâu: hình, phụ đề, mô tả, tài liệu.
7. Credit gom thành 1 dòng ngắn nhất hợp lệ, hoặc không có; xem `references/assets-and-licenses.md` mục 3.
8. Người dùng chê điều gì thì ghi ngay lời nguyên văn bằng `add_lesson.py add`, trạng thái chờ duyệt; gom cả lượt rồi đề xuất luật, người dùng đồng ý câu chữ thì `add_lesson.py agree`. Không ghi vào `references/lessons.md` của bản cài, vì cập nhật plugin xoá nó.
9. Báo số tiền hay credit trước mọi lần gọi API hay sinh clip tốn tiền.

## Bản đồ reference

Chỉ nạp file cần cho bước đang làm.

| File | Nạp khi |
|---|---|
| `references/workflow.md` | Mọi video, trước bước đầu: 9 bước, câu hỏi bắt buộc, lệnh mẫu, `ban-giao.json` |
| `references/craft.md` | Viết kịch bản, chọn hình, làm chuyển động, đo, tự soát: ví dụ tốt và xấu |
| `references/voice.md` | Chọn engine giọng, viết `script.json`, đọc từ nước ngoài, nghe lại |
| `references/hyperframes.md` | Cài HyperFrames, gọi CLI, luật composition, cảnh báo của `check` |
| `references/type-short-explainer.md` | Short dọc 9:16 |
| `references/type-edit.md` | Edit video có sẵn |
| `references/type-explainer-16x9.md` | Explainer ngang và slideshow |
| `references/type-ai-footage.md` | Flow, Veo, Omni, Nano Banana: credit, giới hạn, API, prompt |
| `references/assets-and-licenses.md` | Chọn hình, nhạc, font; viết credit |
| `references/lessons.md`, `~/.ai-video-studio/lessons.md` | Trước khi viết kịch bản: luật của plugin và luật riêng của người dùng |
| `references/updates.md` | Kiểm tra bản tool mới, nguồn xem lại hằng tháng |
| `references/sources.md` | Cần nguồn gốc của 1 luật hay 1 con số |

## Script

Script chạy bằng Python của venv: `~/.ai-video-studio/venv/bin/python` trên Linux và macOS, `~/.ai-video-studio/venv/Scripts/python.exe` trên Windows. Máy mới chạy `python3 "${CLAUDE_SKILL_DIR}/scripts/setup.py"` 1 lần (Windows: `python`). Mỗi script nằm ở `${CLAUDE_SKILL_DIR}/scripts/` và có `--help`.

| Lệnh | Khi nào |
|---|---|
| `scripts/setup.py`, `scripts/doctor.py` | Máy mới: tạo venv, cài 4 skill HyperFrames, báo thiếu gì |
| `scripts/new_project.py <template> <dir> [--engine gemini --voice Iapetus]` | Tạo project từ template, kèm font, kit, GSAP, `script.json` mẫu; cờ giọng thay giọng của template |
| `scripts/scan_outliers.py --query "<cụm>" --out <json>` | Trước khi chọn chủ đề: quét kênh trong ngách, chấm video theo view chia trung vị kênh, in outlier; chỉ cần yt-dlp |
| `scripts/grab_web.py <dir>` | Chụp đoạn văn của website thật theo `web.json`, kèm vị trí cụm từ cần tô |
| `scripts/check_accent.py <dir>...` | Chấm từng câu giọng Bắc, Trung hay Nam; `make_voice.py` tự gọi khi lời là tiếng Việt, thoát mã 1 khi giọng trôi |
| `scripts/make_voice.py <dir> [--check-accent]` | Sinh giọng từ `script.json` (Gemini 3.8 TTS; kênh dùng `profile` + `per_line` false, 1 lần gọi `generateContent` cho cả bài, từ nước ngoài giữ chính tả gốc; không có `profile` thì từng câu qua Interactions API; gọi bằng key, không có key thì qua Composio), ra `work/voice.wav` và `work/voice.json` có mốc từng từ; `--check-accent` xuất file nghe từng câu |
| `scripts/list_voices.py --lang vi-VN [--gender] [--pitch] [--sample "câu"]` | Liệt kê giọng Gemini trong Extended Voice Library; `--sample` sinh mỗi giọng 1 file nghe thử, tốn 1 lần gọi mỗi giọng |
| `scripts/captions_hf.py <dir>` | Phụ đề tô từng từ, và đặt giờ cảnh, root, clip `data-kit-full`, SFX theo `work/voice.json` |
| `scripts/hf.py <dir> check --json`, `snapshot`, `render` | CLI HyperFrames bản ghim, chạy trong project, tắt telemetry; chạy được ở mọi shell |
| `scripts/edit_video.py transcribe\|subs\|reframe\|loudness\|join\|cover` | Edit video có sẵn |
| `scripts/ask_video.py craft <url> [...] --out <folder>` | Gemini xem video YouTube công khai qua URL rồi ghi nhận xét có mốc giây; không tải về; thêm `tutorial` cho video hướng dẫn, `ask --prompt` cho câu hỏi riêng |
| `scripts/measure_video.py <video> <out> --sheet <sheet.jpg>` | Đo cắt cảnh, đứng hình, độ to, khoảng lặng, tốc độ nói; ảnh ghép 30 khung |
| `scripts/generate_video.py`, `scripts/generate_image.py` | Veo, Omni, Nano Banana qua Gemini API; tốn tiền |
| `scripts/generate_image_cf.py`, `scripts/fetch_stock.py` | Ảnh nháp miễn phí qua Cloudflare; B-roll Pexels |
| `scripts/check_updates.py` | Đầu tháng: so bản plugin và bản tool đang dùng với bản mới |
| `scripts/add_lesson.py add\|agree\|list\|export` | Ghi lời chê vào `~/.ai-video-studio/lessons.md`, chốt luật, xuất luật để đưa vào repo |
| `scripts/selftest.py`, `scripts/gen_toc.py` | Sau khi sửa script; sau khi sửa file reference dài hơn 100 dòng |

Render, soát và chụp khung dùng `scripts/hf.py`, xem `references/hyperframes.md` mục 2.

## Giữ token thấp

- Không xem video bằng cách nạp hàng trăm khung; dùng ảnh ghép `--sheet <sheet.jpg>` và `snapshot` ở vài giây.
- Không đọc lại reference đã đọc trong phiên; đọc đúng mục cần.
- Sửa theo mốc giây người dùng chỉ, không render lại cả bài khi chỉ đổi 1 cảnh.
