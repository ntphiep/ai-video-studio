# Đường HyperFrames: kịch bản JSON thành video dọc

HyperFrames của HeyGen, bản 0.10.31, license Apache-2.0, render HTML, CSS và animation GSAP
(thư viện animation GreenSock) thành MP4 ngay trên máy bằng headless Chrome và FFmpeg `[doc,
github.com/heygen-com/hyperframes README, 11/12/2026]`. Skill dùng nó làm đường mặc định cho
video faceless, explainer, motion graphics, chữ động. Script `scripts/render_hyperframes.py`
đi từ file JSON tới MP4 1080x1920, nên mỗi video mới Claude chỉ viết JSON, không viết HTML.

<!-- MUCLUC:BAT-DAU (sinh bang scripts/gen_toc.py, dung sua tay) -->
**Mục lục** (số dòng để đọc thẳng đúng đoạn, không cần nạp cả file)

- 1. Cài đặt — dòng 20
- 2. Cách chạy — dòng 38
- 3. Template làm gì — dòng 71
- 4. Sửa template mà không phá luật của HyperFrames — dòng 102
- 5. Số đo thật — dòng 127
- Tự soát nguồn — dòng 142

<!-- MUCLUC:KET-THUC -->
## 1. Cài đặt

| Thứ cần | Ghi chú |
|---|---|
| Node 22.19 trở lên, FFmpeg | `[doc]` README mục "By hand, with the CLI" |
| `pip install edge-tts` | Giọng đọc miễn phí, xem `api-guide.md` mục `10.` |
| CLI `hyperframes` | Không cài global. Script gọi `npx --yes hyperframes@0.10.31`, lần đầu npm tải package về cache |
| Chrome để render | Lần render đầu tự tải `chrome-headless-shell` 158.0.8127.107 `[live, hyperframes doctor 11/12/2026]` |
| Bộ skill HyperFrames | Không cần. Lệnh `npx skills add heygen-com/hyperframes` chỉ cần khi muốn Claude tự viết composition mới từ đầu |

Rủi ro của giọng đọc: edge-tts gọi dịch vụ Read Aloud của Edge, không phải API có cam kết;
trước bản 1.8.0 skill chỉ dùng nó cho bản nháp. Ở đây nó là giọng duy nhất vì chỉ nó trả mốc
từng từ cho phụ đề. Lỗi 1006 thì script tự thử lại 5 lần; hỏng hẳn thì đổi mạng hoặc `voice`,
hoặc chuyển sang đường Gemini API hay Remotion, vì script chưa nhận file giọng ngoài.

Script đặt environment variable `HYPERFRAMES_NO_TELEMETRY=1` và `HYPERFRAMES_NO_UPDATE_CHECK=1`,
tên lấy từ hằng số `TELEMETRY_OPT_OUT_VARIABLES` trong source code CLI 0.10.31 `[live]`.

## 2. Cách chạy

```bash
python scripts/render_hyperframes.py kich-ban.json video.mp4
python scripts/render_hyperframes.py kich-ban.json video.mp4 --chat-luong draft
python scripts/render_hyperframes.py kich-ban.json video.mp4 --project D:/hf/video-1
```

| Trường JSON | Bắt buộc | Mặc định | Ý nghĩa |
|---|---|---|---|
| `scenes[].title` | có | | Tiêu đề lớn, hiện từng từ. Nên dưới 40 ký tự: dài hơn thì đè lên ảnh, bước soát bố cục báo lỗi và script dừng |
| `scenes[].say` | có | | Lời đọc, cũng là phụ đề |
| `scenes[].image` | không | | Ảnh thật, đường dẫn tính từ thư mục chứa JSON. Không có ảnh thì cảnh thành cảnh chữ to, hợp cho lời kêu gọi cuối |
| `voice` | không | `vi-VN-HoaiMyNeural` | Giọng edge-tts. `vi-VN-NamMinhNeural` hay bị đóng kết nối |
| `rate` | không | `+0%` | Tốc độ đọc, ví dụ `+8%` |
| `brand` | không | rỗng | Dòng tên kênh trên đầu mỗi cảnh |
| `accent` | không | `#ffb000` | Màu nhấn, phải là mã dạng `#rrggbb` hoặc `#rgb` |

Làm một video theo 5 bước sau.

1. Đọc `style-rules.md`.
2. Viết JSON, đưa người dùng duyệt bằng chữ trước khi render, theo https://youtu.be/LIM3P4rWG2U.
3. Chạy script. Bản nháp dùng `--chat-luong draft`. Script chạy `hyperframes check` trước
   khi render, chữ đè nhau hay tràn khung là dừng.
4. Mở ít nhất 3 khung script in ra bằng Read ảnh: dấu đúng, chữ không tràn, có chuyển động.
5. Chạy `review_video.py <file> --nen-tang shorts`.

Project HyperFrames mặc định nằm ở `%TEMP%/ai-video-studio/hf-<tên file MP4>-<mã>`, trong đó
mã lấy từ đường dẫn file JSON. Giọng đã sinh được giữ ở đó theo nội dung lời, nên sửa template
rồi render lại cùng tên file MP4 thì không gọi edge-tts lần nữa. Lệnh
`npx hyperframes@0.10.31 preview` trong thư mục project chỉ để xem: mỗi lần chạy script ghi
đè `index.html`, nên muốn đổi giao diện thì sửa template.

## 3. Template làm gì

Template `assets/hyperframes/short-9x16.html` chứa toàn bộ giao diện và chuyển động. Script
chỉ thay 4 placeholder.

| Placeholder | Script điền gì |
|---|---|
| placeholder `__DURATION__` | Tổng thời lượng, giây |
| placeholder `__ACCENT__` | Màu nhấn từ trường `accent` |
| placeholder `__BODY__` | Markup các clip: cảnh, phụ đề, tấm chuyển cảnh, giọng |
| placeholder `__DATA__` | Mốc thời gian dạng JSON cho timeline |

| Phần | Chuyển động |
|---|---|
| Nền | Lưới mảnh trôi dọc, 2 quầng màu trôi chậm suốt video |
| Thanh tiến độ trên cùng | Mỗi cảnh một đoạn, chạy đầy theo thời lượng cảnh |
| Tiêu đề | Từng từ trồi lên lần lượt; cảnh 1 có sẵn chữ ở khung đầu vì khung đầu là thumbnail |
| Ảnh | Thẻ bo góc trồi lên, rồi trượt dọc trang và zoom nhẹ suốt cảnh |
| Phụ đề | Cụm tối đa 10 từ, từng từ sáng màu nhấn đúng lúc được đọc, theo sự kiện `WordBoundary` của edge-tts |
| Chuyển cảnh | Tấm màu nhấn quét từ dưới lên che nhát cắt, 0,6 giây |
| Nửa dưới | Số cảnh cỡ lớn viền mảnh trôi ngược chiều, chỉ là trang trí |

Bố cục giữ chữ trong vùng an toàn chung của TikTok, Reels và Shorts trên khung 1080x1920:
y từ 288 tới 1248, x từ 120 tới 888, và chỉ tới 780 khi thấp hơn y 840 `[doc,
skills/hyperframes/references/types/vertical.md, 11/12/2026]`. Vì vậy khung phụ đề rộng 660px.

Font Be Vietnam Pro bản Medium và ExtraBold nằm trong `assets/hyperframes/fonts/`, tải từ
`github.com/google/fonts/ofl/bevietnampro`, kèm `OFL.txt`. HyperFrames chỉ tự nhận một danh
sách font có sẵn; font khác phải khai báo `@font-face` tới file trong `assets/fonts/` `[doc,
skills/hyperframes/references/format.md, 11/12/2026]`.

## 4. Sửa template mà không phá luật của HyperFrames

Luật lấy từ mục Contract của `skills/hyperframes/SKILL.md` và `references/format.md` của HyperFrames.

- Mọi chuyển động nằm trên một timeline GSAP `paused`, đăng ký vào object `window.__timelines["main"]`.
- Không tween thuộc tính CSS `display`, `visibility` hay thuộc tính GSAP `autoAlpha` của phần tử có class `.clip`; tween phần tử con.
- Không đặt thuộc tính CSS `transform` lên phần tử mà GSAP sẽ transform.
- Không gọi hàm `Date.now()`, không gọi hàm `Math.random()` không seed, không timer.
- Không gọi hàm `fetch()` hay tải gì qua mạng lúc chạy, không đặt `repeat: -1`.
- Dùng hàm `fromTo()` của GSAP, không dùng hàm `from()`, vì HyperFrames seek lùi nhiều lần.
- Trạng thái cuối của mỗi chuyển động đặt xong trước điểm kết thúc của clip chứa nó.
- Mỗi thẻ `<audio>` phải có thuộc tính `id`; không gọi hàm `play()`, `pause()` hay seek media.

Sau khi sửa template, chạy `npx --yes hyperframes@0.10.31 check <project-dir> --json`.
Trên video mẫu ngày 11/12/2026, lệnh trả `ok: true` kèm 3 loại cảnh báo đã chấp nhận; 2
dòng cuối bảng là loại đã sửa.

| Cảnh báo | Số lần | Vì sao giữ |
|---|---|---|
| `nested_structure_needs_subcomposition` | 23 | Khuyên tách mỗi cảnh ra file riêng để sửa trong Studio; video ở đây sinh lại từ JSON nên không cần |
| `line_unread` | 3 | Phụ đề theo lời đọc đổi nhanh hơn ngưỡng 0,5 giây cộng 0,3 giây mỗi từ của HyperFrames |
| `timeline_track_too_dense` | 1 | Cùng lý do với dòng đầu |
| `text_occluded`, mức lỗi | 14 trước khi sửa, 0 sau | Tấm chuyển cảnh che chữ ở nhát cắt; đã gắn thuộc tính `data-layout-allow-occlusion` lên tấm đó |
| `outside_safe_zone` | 5 trước khi sửa, 0 sau | Mép phải phụ đề lấn thanh nút TikTok; đã thu khung phụ đề về rộng 660px |

## 5. Số đo thật

Video mẫu `side-income/video/1-cert-hub/1-cert-hub.mp4`, 5 cảnh, đo ngày 11/12/2026 `[live]`:

| Đo | Kết quả |
|---|---|
| Độ dài dự kiến, hình, tiếng | 37,90 giây cả 3 |
| Render chất lượng `looks` | 64 giây kể cả bước soát bố cục; cả script 66,3 giây khi giọng đã có trong cache |
| Dung lượng | 28,0 MB |
| `review_video.py`, tỉ lệ đứng hình | 0,0% |
| `review_video.py`, độ ồn tích hợp | -15,8, đơn vị Loudness Units Full Scale |

Bản slide tĩnh cũ không giữ làm đường dự phòng: nó cũng cần mạng cho edge-tts và Google
Fonts, chỉ tránh được Node, và kiểu video đó từng đo 77,3% thời lượng đứng hình.

## Tự soát nguồn

- README và cách cài: https://github.com/heygen-com/hyperframes, đọc qua `gh api` ngày 11/12/2026.
- Contract, font, vùng an toàn: `skills/hyperframes/SKILL.md`, `references/format.md`, `references/types/vertical.md` của repo trên, tag v0.10.31.
- Cờ CLI: `npx hyperframes@0.10.31 render --help`, `check --help`, `init --help` `[live]`.
- Số đo ở mục `5. Số đo thật`: chạy thật trên máy Windows 11, Node 24.16.0, ffmpeg 9.0.1.
