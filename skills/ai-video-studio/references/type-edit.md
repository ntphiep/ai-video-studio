# Edit video có sẵn

Loại này nhận video người dùng đã quay hoặc đã có, rồi cắt, thêm phụ đề, đổi tỉ lệ, chỉnh độ to, làm bìa. Không cần template. Quy trình chung ở `workflow.md`.

## 1. Lệnh của `scripts/edit_video.py`

| Việc | Lệnh | Ghi chú |
|---|---|---|
| Chép lời có mốc từng từ | `edit_video.py transcribe in.mp4 t.json --lang vi` | Model mặc định `large-v3-turbo`; ghi thêm file `.srt` cạnh `t.json` |
| Phụ đề đốt vào hình | `edit_video.py subs in.mp4 t.json out.mp4 --size 64 --y 0.62` | Mỗi lần hiện 2 tới 3 từ, tô màu từ đang nói, font Be Vietnam Pro |
| Đổi tỉ lệ | `edit_video.py reframe in.mp4 out.mp4 --to 9:16 --mode crop --x 0.5` | `crop` giữ 1 cửa sổ, `--x` từ 0 (trái) tới 1 (phải); `blur` lấp nền bằng bản mờ |
| Chuẩn độ to | `edit_video.py loudness in.mp4 out.mp4 --lufs -14` | Đo 1 lần, áp 1 mức gain cố định và limiter, không bóp nhạc |
| Nối nhiều đoạn | `edit_video.py join out.mp4 a.mp4 b.mp4 --size 1080x1920` | |
| Ảnh bìa | `edit_video.py cover in.mp4 1.0 bia.jpg` | Lấy khung ở giây 1,0 |

- Tỉ lệ nhận được của `reframe` là 9:16, 16:9, 1:1 và 4:5.
- Lệnh `edit_video.py --selftest` thử script offline.

## 2. Cắt theo lời

| Cách | Lệnh | Khi nào |
|---|---|---|
| Script `transcript-cut.mjs` của skill `media-use` | `node <skills>/media-use/scripts/transcript-cut.mjs --input in.mp4 --transcript t.json --cut-silence 0.8 --out cut.mp4` | Mặc định; đọc đúng file `t.json` của `transcribe` |
| auto-editor 31.12.0, giấy phép Unlicense | `auto-editor in.mp4 --margin 0.2sec --edit audio:-19dB` | Cắt khoảng lặng theo độ to, không cần transcript |
| auto-editor xuất timeline | `auto-editor in.mp4 --export premiere` | Người dùng muốn sửa tiếp trong phần mềm dựng |

- Lệnh `transcript-cut.mjs` cần chạy với `--plan` trước, vì script lấy độ dài video từ mốc hết từ cuối, nên mọi thứ sau từ cuối bị cắt [docstring `edit_video.py`].
- auto-editor chưa có trong `requirements.txt` của plugin; cài riêng khi cần [repo WyattBlue/auto-editor, kiểm tra 15/12/2026].

## 3. Cắt talking head và video hướng dẫn

| Luật | Nguồn |
|---|---|
| Đưa kịch bản cùng video thô để agent so transcript với kịch bản và chọn lần nói trơn nhất | Gh1YHwx-wCU t=180-270s |
| Câu nói lặp nhiều lần thì thường lần cuối trơn nhất; chỗ nghi lặp thì hỏi người dùng giữ hay bỏ | Gh1YHwx-wCU t=240-270s; TW2d7ed7gYA t=570-590s |
| Video hướng dẫn có đoạn im dài lúc thao tác thì tua nhanh đoạn đó, không cắt bỏ | TW2d7ed7gYA t=960-990s |
| Bỏ "à", "ừ", nói lắp; giữ câu rõ và nói liền | TW2d7ed7gYA t=420-450s |
| Hiệu ứng dồn vào 1 tới 2 phút đầu; phần sau chỉ cắt và phụ đề | TW2d7ed7gYA t=1320-1370s |

- AI không nghe được giọng; nó chỉ đọc transcript có mốc từng từ và số đo khoảng lặng [Gh1YHwx-wCU t=210-240s].
- Trong ví dụ thật, 5 phút quay thô còn 74 giây sau cắt thô [TW2d7ed7gYA t=750-780s].

## 4. Thêm motion graphic lên footage

- Dựng graphic bằng HyperFrames, footage là clip nền trong composition; luật composition ở `hyperframes.md`.
- Khi phần lớn timeline là footage không đổi, chỉ render các đoạn có graphic rồi ghép lại bằng FFmpeg; render nhanh hơn nhiều [xbCKxfWlIO0 t=810-840s]. Plugin chưa có script cho cách này [chưa xác minh trên plugin].
- Phụ đề bằng HyperFrames dùng `captions_hf.py` khi đã có `work/voice.json`; video quay sẵn thì dùng `edit_video.py subs`.

## 5. Xuất ra timeline để người dùng tự sửa

| Đích | Cách | Trạng thái |
|---|---|---|
| CapCut | Agent đọc và ghi file JSON của thư mục project CapCut; phải đóng hẳn CapCut khi agent ghi | Gh1YHwx-wCU t=90-150s; tên file và cấu trúc [chưa xác minh] |
| Premiere, DaVinci Resolve | `auto-editor --export premiere` | doc auto-editor |
| DaVinci Resolve Studio | MCP server `samuelgursky/davinci-resolve-mcp` 7.1.2, giấy phép MIT (cho dùng và sửa tự do); Preferences > General > External scripting = Local | bản Resolve free chỉ chạy qua Workspace > Scripts |

Plugin mặc định xuất mp4; chỉ xuất timeline khi người dùng muốn tự sửa tiếp.

## 6. Kiểm tra trước bàn giao

- Ảnh ghép `measure_video.py <video> <out> --sheet <sheet.jpg>` không có khung đen, chữ đè mặt người; `freezes_over_2_5s` rỗng.
- Video hướng dẫn có tác giả quét khung mỗi 0,1 giây để tìm chữ dính mặt, nền đen, đứng hình [Gh1YHwx-wCU t=390-420s]; plugin làm việc này bằng `longest_freeze_s` của `measure_video.py` và ảnh ghép.
- Phụ đề tối đa 4 tới 5 từ mỗi lần; dài hơn thì bị nút của app đè [Gh1YHwx-wCU t=440-470s].
- Độ to -14 LUFS (Loudness Units Full Scale), true peak dưới -1 dBFS.

## 7. Lệnh FFmpeg đã chạy thật

```bash
# 16:9 to 9:16, crop both sides (1280x720 in, 720x1280 out)
ffmpeg -i final.mp4 -vf "crop=ih*9/16:ih,scale=720:1280" -c:a copy final_916.mp4
# 9:16 to 16:9, keep the whole frame, black bars (720x1280 in, 1920x1080 out)
ffmpeg -i vertical.mp4 -vf "scale=-2:1080,pad=1920:1080:(ow-iw)/2:0" -c:a copy out_169.mp4
# platform-safe re-encode
ffmpeg -i final.mp4 -c:v libx264 -pix_fmt yuv420p -c:a aac -ar 48000 -ac 2 -movflags +faststart out.mp4
```

- Lệnh pad cũ `pad=iw+2*trunc(oh*iw/ih/2):iw*9/16` báo lỗi "Padded dimensions cannot be smaller than input dimensions" và ra file rỗng; đừng dùng lại.
- File Flow xuất ra là MP4, H.264, đúng 24 fps, âm thanh AAC (Advanced Audio Coding) 48 kHz stereo, đăng được không cần encode lại [đo 04/09 tới 06/09/2026].
