# AI Video Studio

Plugin cho Claude Code, gói một skill sản xuất video AI qua 5 đường khác nhau.
Điểm khác biệt của skill này nằm ở **kỷ luật bằng chứng**: mọi con số trong tài
liệu đều kèm nhãn cho biết nó đến từ đâu, và những chỗ chưa kiểm chứng được ghi
thẳng là chưa kiểm chứng thay vì đoán cho đủ.

## Cài đặt

```bash
/plugin marketplace add ntphiep/ai-video-studio
/plugin install ai-video-studio@ntphiep-ai-video-studio
```

Sau khi cài, kiểm tra môi trường trước khi dùng:

```bash
python skills/ai-video-studio/scripts/doctor.py
```

Lệnh này liệt kê thứ đang có, thứ còn thiếu, và thiếu thì cài bằng lệnh nào trên
đúng hệ điều hành của bạn.

## 5 đường sản xuất

| Đường | Dùng khi | Chi phí |
|---|---|---|
| HyperFrames, mặc định | Faceless, explainer, motion graphics, chữ động; mỗi video chỉ viết file kịch bản JSON | 0 đồng, render trên máy |
| Google Flow qua giao diện | Cảnh quay AI có nhân vật, thoại, giữ nhân vật qua nhiều cảnh | Credit Flow |
| Gemini API | Tự động hoá bằng code, sinh hàng loạt | Tính theo giây hoặc token |
| Gemini Notebook | Biến tài liệu dài thành video giảng giải | Chưa xác minh |
| Claude Code với Remotion | Sửa tiếp project Remotion có sẵn | Tốn token vì mỗi video viết lại component React |

Script `skills/ai-video-studio/scripts/render_hyperframes.py` đi từ file kịch bản JSON tới
MP4 dọc 1080x1920:

```bash
python skills/ai-video-studio/scripts/render_hyperframes.py kich-ban.json video.mp4
```

Script đọc lời bằng edge-tts, sinh composition từ template có sẵn, render bằng
`hyperframes` 0.10.31, rồi đo độ dài và trích khung để kiểm tra. Chi tiết ở
`references/hyperframes.md`.

## Điều kiện chạy

| Mức | Cần gì |
|---|---|
| Bắt buộc | Python 3.9 trở lên; `ffmpeg` và `ffprobe` trong PATH |
| Đường HyperFrames | Node 22.19 trở lên cùng `npx`; `pip install edge-tts` |
| Đường Gemini API | Khoá Gemini API ở environment variable `GEMINI_API_KEY` hoặc file `~/.gemini_key` |
| Tuỳ chọn | `yt-dlp` để tải video tham khảo; `curl` để tải file từ URL ký tên của Flow |

Skill không nhúng cứng khoá vào bất kỳ file nào, và không chứa đường dẫn riêng
của máy nào.

## Nội dung

| Đường dẫn trong `skills/ai-video-studio/` | Nội dung |
|---|---|
| `SKILL.md` | Bản đồ điều hướng, nạp mỗi phiên, khoảng 5 KB |
| `references/hyperframes.md` | Đường HyperFrames: JSON, template, cài đặt, số đo thật |
| `references/style-rules.md` | Luật style của người dùng, thêm dòng mới mỗi lần bị chê |
| `references/flow-core.md` | Giao diện Flow, model, credit, Character, Agent, giới hạn cứng |
| `references/flow-tools.md` | 62 công cụ trong Flow và cách tự tạo công cụ mới |
| `references/prompt-library.md` | Thư viện prompt nguyên văn, gom theo mục đích |
| `references/style-library.md` | Phong cách hình ảnh và cách sao chép style |
| `references/format-and-export.md` | Tỉ lệ khung hình, đổi tỉ lệ, lệnh ffmpeg đã chạy thử |
| `references/other-routes.md` | Remotion, Gemini Notebook, dịch đa ngôn ngữ, video ca nhạc |
| `references/api-guide.md` | Veo, Omni, Nano Banana, Gemini text-to-speech, Lyria, bảng mọi script |
| `references/troubleshooting.md` | Lỗi và cạm bẫy, tra cứu nhanh |
| `references/changelog.md` | Dòng thời gian chính thức của Google Flow |
| `references/content-playbook.md` | Chọn dạng nội dung và ước chi phí |
| `assets/hyperframes/` | Template `short-9x16.html` và font Be Vietnam Pro kèm license OFL |
| `scripts/` | 16 script Python |
| `evals/evals.json` | 49 bản ghi eval, giữ cả những lần từng sai |

## Cách đọc nhãn bằng chứng

Tài liệu dùng bốn mức, và không mức nào được nâng lên cho đẹp:

| Nhãn | Nghĩa |
|---|---|
| `[live]` | Tự mở giao diện đọc DOM, tự đo bằng `ffprobe`, hoặc tự gọi API |
| `[doc]` | Đọc trực tiếp tài liệu chính thức của Google, kèm URL và ngày đọc |
| `[changelog]` | Đọc trực tiếp trang thay đổi chính thức của Google |
| `[bNN t=...s]` | Nhìn thấy trên khung hình một video hướng dẫn, kèm mốc giây |
| `[chưa xác minh]` | Chỉ một nguồn nói, chưa ai kiểm chứng lại |

## Vài thứ skill này biết mà tài liệu thường không nói

Bảng giá credit của Flow đo trực tiếp từ nhãn mà chính Flow hiện ra trước khi
sinh, nên lấy được mà không tốn đồng nào, và số đo đó khớp chính xác với bảng giá
chính thức. Video sinh ra chỉ có 16:9 và 9:16, mọi tỉ lệ khác phải đi qua công cụ
Video Resizer, và công cụ đó luôn xuất chiều rộng 1280 bất kể bạn gõ số pixel nào.

Bảng năng lực chính thức phơi ra bốn điều ngược trực giác. Chỉ Veo 3.1 Lite, bản
rẻ nhất, mới nối dài được clip. Veo 3.1 Quality, bản đắt nhất, lại không nhận
Ingredients nên không giữ được nhân vật nhất quán. Chỉ Gemini Omni Flash mới sửa
được video, và một lần sửa tốn 40 credit trong khi sinh mới một clip 10 giây chỉ
tốn 15. Còn 1080p và 4K không phải mức để sinh mà là mức để nâng clip đã có.

Không có nguồn nào một mình là đủ. Trang `flow.google.com/changelogs` cho biết một
tính năng giao diện có từ bao giờ và cho gói nào, nhưng nó đi chậm hơn blog chính
thức: ngày 08/09/2026 trang đó vẫn dừng ở mục ngày 26/08/2026 trong khi blog và
changelog của Gemini API đã có sáu mục mới. Bản mirror ở `labs.google` còn thiếu
mục mới nhất. Vì vậy skill đọc bốn nguồn song song, liệt kê đầy đủ trong `references/changelog.md` mục "Quy tắc sử dụng trang này".

## Bộ eval

49 bản ghi, trong đó mười tám bản mang trạng thái `FAIL rồi mới PASS`. Chữ FAIL được
giữ nguyên có chủ đích, để không xoá dấu vết một bản ghi từng sai. Hai nguyên tắc
cho mọi eval về script. Thứ nhất, parse được cú pháp **không phải** bằng chứng,
phải chạy thật và kiểm file đầu ra. Thứ hai, một agent báo PASS cũng **không phải**
bằng chứng: đã có trường hợp bài kiểm của agent khớp với code chứ không khớp với
tài liệu, nên nó không bao giờ chạm vào nhánh hỏng.

## Giấy phép

MIT. Xem file LICENSE.
