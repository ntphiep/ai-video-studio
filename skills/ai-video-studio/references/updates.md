# Giữ plugin mới

Mảng video AI đổi gần như mỗi tuần: model mới, giá credit mới, luật nhãn AI mới. File `references/updates.md` ghi cách kiểm tra hằng tháng và cách đưa cái mới vào plugin.

## 1. Kiểm tra bản của tool

```bash
PY=~/.ai-video-studio/venv/bin/python        # Windows: ~/.ai-video-studio/venv/Scripts/python.exe
$PY <skill>/scripts/check_updates.py
$PY <skill>/scripts/check_updates.py --json --out work/updates.json
```

`<skill>` là thư mục skill mà `SKILL.md` ghi. Kết quả chạy ngày 15/12/2026 trên máy Ubuntu của người giữ plugin:

| Tool | Đang dùng | Mới nhất | Việc cần làm |
|---|---|---|---|
| ai-video-studio | 2.0.0 và commit local | commit mới nhất trên GitHub | bản cài qua plugin: `/plugin update ai-video-studio`; bản clone: `git pull` |
| hyperframes | 0.10.41 | 0.10.44 | Đọc release notes, thử theo `hyperframes.md` mục 5 rồi mới nâng bản ghim |
| edge-tts | 7.4.2 | 7.4.2 | không |
| faster-whisper | 1.2.1 | 1.2.1 | không |
| yt-dlp | 2026.12.12 | 2026.12.12 | không |
| node | 24.16.0 | 26.15.0 LTS | không bắt buộc; HyperFrames cần 22.19 trở lên |
| ffmpeg | 6.1.1 bản Ubuntu | | script không so bản distro |
| remotion-dev/skills, WyattBlue/auto-editor | | commit 14/12/2026; 31.12.0 | đọc thay đổi, chỉ ghi vào reference khi có ích |

- Script chỉ đọc, không cài gì; nó gọi registry npm, PyPI, nodejs.org và GitHub API, giới hạn 60 lần gọi mỗi giờ khi không có token.
- yt-dlp cũ bị YouTube chặn HTTP 403; bản 2026.06.09 hỏng, bản 2026.12.12 chạy được với `--js-runtimes node` [live 15/12/2026].

## 2. Nguồn kiểm tra lại mỗi tháng

| Nguồn | Xem gì | Ghi vào |
|---|---|---|
| https://github.com/heygen-com/hyperframes/releases | Lệnh mới, luật composition đổi, lỗi render | `hyperframes.md` |
| https://support.google.com/flow/answer/16526234 | Bảng credit theo model | `type-ai-footage.md` mục 2 |
| https://support.google.com/flow/answer/16352836 | Model nào làm được chế độ nào | `type-ai-footage.md` mục 3 |
| `flow.google.com/changelogs` | Model mới, khuyến mãi 0 credit | `type-ai-footage.md` |
| https://ai.google.dev/gemini-api/docs/veo, https://ai.google.dev/gemini-api/docs/omni | Tham số API, giới hạn | `type-ai-footage.md` mục 6 |
| Danh sách model Gemini, gọi `GET /models` | Tên model TTS, ảnh, video còn gọi được | `config.py` của người giữ `scripts/`, `voice.md` |
| https://support.google.com/youtube/answer/14328491 | Luật khai báo nội dung AI | `type-ai-footage.md` mục 1 |
| https://support.google.com/youtube/answer/1311392 | Luật nội dung lặp lại, gây khó chịu và nhân vật AI của YouTube Partner Program, 3 mục từ bản đọc 16/12/2026 | `type-explainer-16x9.md` mục 3 |
| https://github.com/zhuyansen/awesome-claude-video-skills | Repo skill video mới đã được chấm bảo mật | `sources.md` |
| TikTok Community Guidelines, about.fb.com | Nhãn AI của TikTok và Meta | `type-ai-footage.md` mục 1 |
| https://github.com/remotion-dev/skills, https://github.com/WyattBlue/auto-editor, https://github.com/samuelgursky/davinci-resolve-mcp | Tool edit bằng agent | `type-edit.md` |
| YouTube, tìm "Claude video edit", "HyperFrames", "motion graphics Claude" trong tháng | Cách làm mới | `sources.md` rồi file chủ đề |
| YouTube @Chase-H-AI, @HyperFrames_Official, @vaibhavsisinty, @quocanh10x | Quy trình duyệt, Reverse, Antigravity, CapCut tự động | `craft.md` mục 7, 8 |
| TikTok @samdespo, @sabrina_ramonov, @coder1910, @morfeoacademy | Bộ tool mới, kiểu edit mới, repo open source mới bằng tiếng Việt | `craft.md`, `sources.md` |
| Instagram @jasoncooperson, @jens.heitmann, @duyailab, @harrisonniap | Skill chép style, repo miễn phí, bộ SFX (hiệu ứng âm thanh ngắn) | `craft.md` mục 6, 7 |
| https://github.com/Leonxlnx/earshot, https://github.com/pnnbao97/VieNeu-TTS, https://github.com/JuneYaooo/rea-video | Bản mới, đổi giấy phép; VieNeu v4 hiện chỉ qua API | `craft.md` mục 6, 7; `voice.md` của người giữ file đó |

- Xem nhiều video YouTube thì dùng `scripts/ask_video.py`: 15 video ngày 16/12/2026, khi IP bị chặn HTTP 429 [live]. Nhận xét là lời của model, kiểm tra lại khung hình trước khi thành luật.
- Lấy bài mới của 1 creator TikTok bằng `yt-dlp --flat-playlist -I 1:8 --print "%(id)s|%(title).110B" https://www.tiktok.com/@<user>`; trang search và trang tag TikTok trong trình duyệt headless hiện CAPTCHA [live 15/12/2026].
- Instagram cần đăng nhập: đọc trang hashtag trong 1 profile trình duyệt đã đăng nhập; tải reel bằng `yt-dlp --cookies <file>` với file cookie dạng Netscape xuất từ profile đó [live 15/12/2026]. Chỉ đọc, không like, follow hay comment.

## 3. Đưa cái mới vào plugin

1. Đọc doc chính thức đúng bản, hoặc xem video thật bằng skill `watch` (khung hình và transcript), không chỉ đọc transcript.
2. Thử trên 1 project thật hoặc template; ghi số đo.
3. Ghi vào đúng file chủ đề, kèm nhãn bằng chứng ở mục 4; sửa dòng cũ thay vì thêm dòng nói ngược.
4. Thêm nguồn vào `sources.md`.
5. Đụng `scripts/` hay `assets/templates/` thì báo người giữ phần đó; nâng bản ghim thì chạy `scripts/selftest.py` và render lại 1 template.
6. Mỗi file reference giữ tối đa 150 dòng; dài hơn thì cắt chỗ cũ, không mở file mới.

## 4. Nhãn bằng chứng

| Nhãn | Nghĩa |
|---|---|
| `[live]`, `[live dd/mm/yyyy]` | Tự chạy hoặc tự đo trên máy hay tài khoản thật |
| `[doc URL ngày]` | Đọc doc chính thức ở URL đó, ngày đó |
| `[<id video> t=...s]` | Thấy trong video có ID đó, ở giây đó, đã xem cả khung hình; ID YouTube 11 ký tự, ID TikTok 19 chữ số, ID Instagram là mã trong `/p/<id>/` |
| `[bNN t=...s]` | Video trong lô học Flow của plugin bản 1.x, mã `b01` tới `b49` |
| `[chưa xác minh]` | Chưa tự thử, chưa đọc được doc; không dùng làm căn cứ chắc |

## 5. Lịch

- Đầu mỗi tháng chạy `check_updates.py` và đi bảng mục 2; mỗi nguồn ghi ngày đọc.
- Routine tự chạy hằng tháng bằng `/schedule` chưa tạo; tạo khi người dùng đồng ý.
