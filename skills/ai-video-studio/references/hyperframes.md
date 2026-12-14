# HyperFrames trong plugin

HyperFrames của HeyGen, giấy phép Apache-2.0, render HTML, CSS và timeline GSAP (thư viện animation GreenSock) thành MP4 trên máy bằng headless Chrome và FFmpeg. Plugin dùng nó cho mọi template trong `assets/templates/`; plugin không chép lại HyperFrames mà cài 4 skill của nó.

## 1. Cài đặt

| Thứ cần | Cách có | Nguồn |
|---|---|---|
| Node 22.19 trở lên, FFmpeg | cài theo lệnh `doctor.py` in ra | `config.py` `NODE_MIN = (22, 19)` |
| 4 skill `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use` | `python3 scripts/setup.py` cài vào `~/.claude/skills/` theo tag của hằng số `HYPERFRAMES_CLI` | docstring `setup.py` |
| CLI bản ghim | `HYPERFRAMES_CLI = "0.10.41"` trong `config.py` | `config.py` dòng 105 |
| Chrome để render | lần render đầu tự tải `chrome-headless-shell` | live 11/12/2026 |

- Lệnh `setup.py` gỡ khỏi `SKILL.md` của 4 skill phần usage note, lệnh `usage --json`, lời xin feedback, và ghim `--cli-version`.
- Đặt 3 environment variable trong `~/.claude/settings.json` hoặc shell: `HYPERFRAMES_NO_TELEMETRY=1`, `HYPERFRAMES_NO_UPDATE_CHECK=1`, `HYPERFRAMES_SKIP_SKILLS=1`.
- Node cài bằng nvm chỉ có trong shell interactive; script chạy không qua shell đó thì gọi node bằng đường dẫn đầy đủ.

## 2. Gọi CLI

Mọi lệnh `npx hyperframes <lệnh>` trong skill `hyperframes` nghĩa là chạy launcher dưới đây trong folder project [`~/.claude/skills/hyperframes/SKILL.md` dòng 6].

```bash
HF="node $HOME/.claude/skills/hyperframes/scripts/plugin-cli.mjs --cli-version 0.10.41"
$HF check --json
$HF snapshot --at 1,5,10
$HF render -o work/render.mp4 --quiet
```

| Lệnh | Làm gì | Ghi chú |
|---|---|---|
| `check --json` | Soát luật composition, chữ tràn, chữ bị che, vùng an toàn | Chạy sau mỗi lần sửa HTML |
| `snapshot --at t1,t2` | Chụp PNG ở các giây cho trước vào `.hyperframes/artifacts/snapshots/` | Xem ảnh thay vì render cả video |
| `render -o out.mp4` | Render MP4 | 10 giây video mất khoảng 35 giây trên máy Windows [live 13/12/2026] |
| `transcribe` | Chép lời bằng whisper-cpp | Mặc định `small.en`; tiếng Việt phải truyền `--model small --language vi`; máy không có whisper-cpp thì báo `whisper_unavailable`, dùng `edit_video.py transcribe` |
| `audio <file> --json` | Liệt kê transient để canh SFX | skill `hyperframes`, `references/sound.md` |

## 3. Luật composition

Luật lấy từ mục Contract của skill `hyperframes` và `references/format.md`.

- Mọi chuyển động nằm trên 1 timeline GSAP `paused`, đăng ký vào object `window.__timelines`; template dùng `K.done("main")` của `kit.js`.
- Không tween thuộc tính CSS `display`, `visibility` hay thuộc tính GSAP `autoAlpha` của phần tử `.clip`; tween phần tử con.
- Không đặt CSS `transform` lên phần tử GSAP sẽ transform; nghiêng bằng thuộc tính CSS `rotate`.
- Không gọi `Date.now()`, `Math.random()` không seed, timer, `fetch()`; không đặt `repeat: -1`.
- Dùng `fromTo()`, không dùng `from()`, vì HyperFrames seek lùi nhiều lần.
- Mỗi thẻ `<audio>` có `id`; không gọi `play()`, `pause()` hay seek media.
- Font ngoài danh sách có sẵn phải khai báo `@font-face` tới file trong `assets/fonts/`.

## 4. Cảnh báo của `check` đã gặp

| Cảnh báo | Xử lý |
|---|---|
| `text_occluded`, mức lỗi | Tấm chuyển cảnh che chữ ở nhát cắt; gắn `data-layout-allow-occlusion` lên tấm đó |
| `outside_safe_zone` | Thu khung chữ vào vùng an toàn của tỉ lệ đang dùng |
| `line_unread` | Phụ đề đổi nhanh hơn ngưỡng 0,5 giây cộng 0,3 giây mỗi từ; chấp nhận với phụ đề theo giọng |
| `nested_structure_needs_subcomposition`, `timeline_track_too_dense` | Gợi ý tách cảnh ra file riêng để sửa trong Studio; chấp nhận khi composition sinh từ template |

## 5. Phiên bản

| Mốc | Nội dung | Nguồn |
|---|---|---|
| 0.10.41 | Bản plugin ghim | `config.py` |
| 0.10.43 | `init` liệt kê skill sẽ cài và hỏi trước; `check` chỉ copy đoạn video mà cut dùng tới; thêm font Trung, Hàn | GitHub release notes, đọc 15/12/2026 |
| 0.10.44, ngày 14/12/2026 | Community skill cài theo yêu cầu; render không còn treo khi preview im lặng | npm và GitHub release, đọc 15/12/2026 |

- Nâng bản ghim thì sửa `HYPERFRAMES_CLI` trong `config.py`, chạy lại `setup.py`, chạy `selftest.py`, render lại 1 template và so ảnh `snapshot`.
- Lệnh `scripts/check_updates.py` so bản ghim với npm; xem `updates.md`.

## 6. Mẹo từ người dùng HyperFrames khác

- HyperFrames hợp làm lớp hoàn thiện sau khi cắt thô ở công cụ khác, "kind of like After Effects" [xbCKxfWlIO0 t=780-810s].
- Footage dài không đổi thì chỉ render cửa sổ có graphic rồi ghép lên footage bằng FFmpeg [xbCKxfWlIO0 t=810-840s].
- Không nhắc framework thì model tự viết 1 file HTML và render bằng Playwright; nói rõ "dùng HyperFrames và template của plugin" ngay trong yêu cầu [747ZnEtsRbg t=140-175s].
- Thư viện kiểu edit riêng có editorial rule và motion rule cho từng kiểu, như "hook montage" mở bằng 1 giây mặt người [xbCKxfWlIO0 t=690-780s].
