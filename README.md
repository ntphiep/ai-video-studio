# AI Video Studio

Plugin cho Claude Code, gói 1 skill sản xuất video ngắn và video giải thích từ tư liệu thật. Script lo phần máy móc như giọng, phụ đề, đo; template HyperFrames lo bố cục và chuyển động; Claude lo hỏi, viết kịch bản và soát. Mọi con số trong tài liệu kèm nhãn cho biết nó từ đâu ra.

## Cài đặt

```bash
/plugin marketplace add ntphiep/ai-video-studio
/plugin install ai-video-studio@ntphiep-ai-video-studio
python3 ~/.claude/skills/ai-video-studio/scripts/setup.py
python3 ~/.claude/skills/ai-video-studio/scripts/doctor.py
```

- Lệnh `setup.py` tạo venv `~/.ai-video-studio/venv`, cài các gói trong `requirements.txt`, và cài 4 skill HyperFrames `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use` theo bản ghim 0.10.41.
- Lệnh `doctor.py` báo thứ còn thiếu và lệnh cài cho đúng hệ điều hành.
- Đường dẫn trên là chỗ cài khi chép skill vào `~/.claude/skills/`; cài qua plugin thì đường dẫn nằm trong cache plugin của Claude Code.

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
| Bắt buộc | Python 3.10 trở lên, `ffmpeg` và `ffprobe`, Node 22.19 trở lên |
| Giọng Gemini, cảnh quay AI qua API | Environment variable `GEMINI_API_KEY` |
| Giọng miễn phí | edge-tts, cài sẵn trong venv |
| Tuỳ chọn | `yt-dlp` để tải video mẫu; khoá Pexels, Cloudflare cho B-roll và ảnh nháp |

Skill không nhúng khoá vào file nào, và không chứa đường dẫn riêng của máy nào.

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
| `references/lessons.md` | Lời chê của người dùng, mỗi lời thành 1 luật |
| `references/updates.md` | Kiểm tra bản mới và nguồn xem lại hằng tháng |
| `references/sources.md` | Video, doc và repo đã học |
| `assets/templates/` | 3 template `short-9x16`, `explainer-16x9`, `slideshow` |
| `assets/kit/` | Thư viện chuyển động `kit.js`, hiệu ứng âm thanh, nhạc nền |
| `assets/fonts/` | Be Vietnam Pro, giấy phép Open Font License (cho dùng, nhúng và chia sẻ font tự do) |
| `scripts/` | Script Python, mỗi script có `--help` |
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
