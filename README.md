# AI Video Studio

Plugin cho Claude Code, gói 1 skill sản xuất video ngắn và video giải thích từ tư liệu thật. Script lo phần máy móc như giọng, phụ đề, đo; template HyperFrames lo bố cục và chuyển động; Claude lo hỏi, viết kịch bản và soát. Mọi con số trong tài liệu kèm nhãn cho biết nó từ đâu ra.

## Cài đặt

Trong Claude Code:

```text
/plugin marketplace add ntphiep/ai-video-studio
/plugin install ai-video-studio@ntphiep-ai-video-studio
```

Claude Code chép plugin vào cache `~/.claude/plugins/cache/ntphiep-ai-video-studio/ai-video-studio/<version>/`, nên thư mục skill là `<cache>/skills/ai-video-studio/` và đổi theo bản. Rồi chạy 1 lần trong terminal:

```bash
SKILL=$(ls -d ~/.claude/plugins/cache/ntphiep-ai-video-studio/ai-video-studio/*/skills/ai-video-studio | sort -V | tail -1)
python3 "$SKILL/scripts/setup.py"
~/.ai-video-studio/venv/bin/python "$SKILL/scripts/doctor.py"
```

- Windows dùng `python` thay cho `python3`, và Python của venv là `~/.ai-video-studio/venv/Scripts/python.exe`.
- Lệnh `setup.py` tạo venv `~/.ai-video-studio/venv`, cài các gói trong `requirements.txt`, và cài 4 skill HyperFrames `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use` theo bản ghim 0.10.41. Ubuntu và Debian cần gói `python3-venv` trước: `sudo apt install python3-venv`.
- Lệnh `doctor.py` báo thứ còn thiếu, lệnh cài cho đúng hệ điều hành, và skill HyperFrames nào lệch bản ghim.
- Trong phiên Claude Code, skill tự biết thư mục của nó qua `${CLAUDE_SKILL_DIR}`, không cần đường dẫn trên.

Phát triển plugin thì clone repo rồi symlink thư mục skill, để sửa file là thấy ngay:

```bash
git clone https://github.com/ntphiep/ai-video-studio ~/src/ai-video-studio
ln -s ~/src/ai-video-studio/skills/ai-video-studio ~/.claude/skills/ai-video-studio
```

## 4 loại video

| Loại | Template | Ví dụ |
|---|---|---|
| Short dọc 9:16 giải thích 1 chuyện từ nguồn thật | `short-9x16` | Vì sao chữ v đọc khác nhau ở mỗi thứ tiếng |
| Edit video có sẵn | không cần | Cắt video quay màn hình 5 phút còn 74 giây, thêm phụ đề |
| Explainer ngang 16:9 và slideshow ảnh có lời | `explainer-16x9`, `slideshow` | Chuỗi ảnh Earthrise, Blue Marble có giọng kể |
| Cảnh quay AI | không cần | Cảnh không có tư liệu, sinh bằng Google Flow hay Veo |

## Điều kiện chạy

| Mức | Cần gì |
|---|---|
| Bắt buộc | Python 3.10 trở lên kèm module `venv`, `ffmpeg` và `ffprobe` |
| Render HyperFrames, nghĩa là mọi video dựng từ template | Node 22.19 trở lên |
| Giọng Gemini, cảnh quay AI qua API | Environment variable `GEMINI_API_KEY` |
| Giọng miễn phí | edge-tts, cài sẵn trong venv |
| Tuỳ chọn | `yt-dlp` để tải video mẫu; khoá Pexels, Cloudflare cho B-roll và ảnh nháp |

Skill không nhúng khoá vào file nào. Lệnh trong tài liệu dùng `<skill>` cho thư mục skill và `<project>` cho folder video; nhãn nguồn `side-income/...` trỏ vào ghi chép private của người giữ plugin, giải thích ở `references/sources.md`.

## Nội dung

| Đường dẫn trong `skills/ai-video-studio/` | Nội dung |
|---|---|
| `SKILL.md` | Bản đồ điều hướng và 9 luật không được bỏ |
| `references/workflow.md` | Quy trình 9 bước từ brief tới bàn giao |
| `references/craft.md` | Kịch bản, hình, chuyển động, số đo, checklist chống AI slop |
| `references/voice.md` | Gemini TTS (text-to-speech, đọc chữ thành giọng), edge-tts, giọng tự thu, từ nước ngoài |
| `references/hyperframes.md` | Cài và gọi HyperFrames, luật composition |
| `references/type-short-explainer.md` | Short dọc 9:16 |
| `references/type-edit.md` | Edit video có sẵn |
| `references/type-explainer-16x9.md` | Explainer ngang và slideshow |
| `references/type-ai-footage.md` | Google Flow, Veo, Omni, Nano Banana |
| `references/assets-and-licenses.md` | Nguồn hình, nhạc, font và dòng credit |
| `references/lessons.md` | Luật rút từ lời chê, đi theo plugin; lời chê của từng người dùng ghi ở `~/.ai-video-studio/lessons.md` bằng `scripts/add_lesson.py`, nên cập nhật plugin không xoá |
| `references/updates.md` | Kiểm tra bản mới và nguồn xem lại hằng tháng |
| `references/sources.md` | Video, doc và repo đã học |
| `assets/templates/` | 3 template `short-9x16`, `explainer-16x9`, `slideshow` |
| `assets/kit/` | Thư viện chuyển động `kit.js`, hiệu ứng âm thanh, nhạc nền; nguồn và giấy phép ở `assets/kit/README.md` |
| `assets/fonts/` | Be Vietnam Pro, giấy phép Open Font License (cho dùng, nhúng và chia sẻ font tự do) |
| `scripts/` | Script Python, mỗi script có `--help`; `hf.py` gọi CLI HyperFrames bản ghim |
| `evals/evals.json` | Bộ eval của bản 2.0.0 |

## Nhãn bằng chứng

| Nhãn | Nghĩa |
|---|---|
| `[live]` | Tự chạy, tự đo trên máy hay tài khoản thật |
| `[doc URL ngày]` | Đọc doc chính thức ở URL đó, ngày đó |
| `[<id video> t=...s]` | Thấy trong video YouTube có ID đó, ở giây đó |
| `[chưa xác minh]` | Chưa tự thử, chưa đọc được doc |

## Bản 2.0.0 khác bản 1.x

- Bản 1.x đi 5 đường Flow, Gemini API, NotebookLM, Remotion, HyperFrames và file reference dài nhất là `flow-core.md` với 617 dòng; bản 2.0.0 chia theo loại video, mỗi file tối đa 150 dòng.
- Script `render_hyperframes.py` của bản 1.x, render từ file `kich-ban.json`, được thay bằng template, `kit.js` và CLI HyperFrames bản ghim.
- Giọng, phụ đề, đo và edit video có script riêng; đo xong mới báo xong.
- Tài liệu bản 1.x vẫn xem được bằng `git show 1145c0e:skills/ai-video-studio/references/<file>.md`.

## Giấy phép

MIT. Xem file `LICENSE`.
