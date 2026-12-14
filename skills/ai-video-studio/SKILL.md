---
name: ai-video-studio
description: >
  Sản xuất video AI mọi nội dung, style và format. Năm đường: HyperFrames (HTML thành MP4
  render trên máy, mặc định cho faceless, explainer, motion graphics, chữ động, mỗi video chỉ
  viết JSON), Google Flow qua giao diện (Playwright, cho cảnh quay AI có nhân vật), Gemini API
  (Veo 3.1, Omni, Nano Banana, TTS, Lyria), Gemini Notebook tức NotebookLM (video từ tài
  liệu), và Remotion. Gồm story nhiều nhân vật thoại tiếng Việt, TikTok, Reels, ASMR, hoạt
  hình 2D, video đa ngôn ngữ. Dùng khi người dùng muốn TẠO VIDEO AI cho bất kỳ nền
  tảng, style hay mục đích nào, hoặc khi họ nhắc "HyperFrames", "Google Flow",
  "flow.google.com", "veo", "omni", "nano banana", "shorts", "faceless", "UGC", "kinetic
  typography", "clone style", "multi-scene", "nhân vật nhất quán", "đổi tỉ lệ video", "MV",
  "lip sync", "Remotion", "NotebookLM", "Gemini Notebook". KHÔNG dùng cho dựng phim thủ công
  trên video có sẵn, hay chiến lược kênh thuần tuý.
compatibility: python 3, ffmpeg, node 22.19+, edge-tts, Gemini API key (env GEMINI_API_KEY) cho đường API, Playwright MCP cho đường Flow
---

# ai-video-studio

Giữ đúng mức bằng chứng khi trả lời, không nâng mức: `[live]` tự chạy hoặc tự đo, `[doc]`
đọc doc chính thức kèm URL và ngày, `[bNN t=...s]` thấy trong video hướng dẫn, `[chưa xác
minh]` chỉ nghe nói.

## Bước 0. Chọn đường sản xuất

| Đường | Dùng khi | Chi phí | Reference |
|---|---|---|---|
| HyperFrames, mặc định | Faceless, explainer, motion graphics, chữ động, video dọc từ screenshot thật | 0 đồng, render trên máy | `hyperframes.md` |
| Google Flow qua giao diện | Cảnh quay AI có nhân vật, thoại, giữ nhân vật qua nhiều cảnh | Credit Flow | `flow-core.md` |
| Gemini API | Tự động hoá bằng code, sinh hàng loạt | Tiền theo giây hoặc token | `api-guide.md` |
| Gemini Notebook | Biến tài liệu dài thành video giảng giải | `[chưa xác minh]` | `other-routes.md` |
| Remotion | Chỉ khi sửa tiếp project Remotion có sẵn | Tốn token vì mỗi video viết lại component React | `other-routes.md` |

Nhiều video thật ghép 2 loại: cảnh quay AI từ Flow, chữ và đồ hoạ từ HyperFrames.

## Luật vàng

1. **Mỗi video HyperFrames chỉ viết JSON.** Đổi giao diện chung thì sửa template
   `assets/hyperframes/short-9x16.html`, không viết HTML riêng cho từng video.
2. **Đọc `style-rules.md` trước khi viết kịch bản.** Người dùng chê video thì ghi luật mới vào
   file đó ngay trong lượt, theo mục `Thêm luật khi người dùng chê`.
3. **Duyệt kịch bản bằng chữ trước khi render hay sinh clip.** Đưa JSON hoặc danh sách cảnh
   cho người dùng duyệt.
4. **Trên Flow: báo giá trước khi sinh, nháp ở Omni 360p rồi nâng cấp.** Đọc nhãn
   `Generating will use N credits`. Chi tiết ở `flow-core.md` mục `10. Luật vàng khi sinh clip`.
5. **Chữ cần chính xác từng ký tự thì đừng để model vẽ.** Dựng chữ bằng HyperFrames.
6. **Đo file thật trước khi nói xong.** `ffprobe` cho kích thước, thời lượng, có tiếng;
   mở ít nhất 3 khung xem dấu tiếng Việt và chữ tràn; báo số credit đã tiêu. Bước nào chưa
   làm được thì nói chưa xác minh.

## Bản đồ reference

Chỉ nạp đúng file cần dùng.

| File | Nạp khi |
|---|---|
| `hyperframes.md` | Đi đường HyperFrames: JSON, template, cài đặt, số đo |
| `style-rules.md` | Mọi video, trước khi viết kịch bản; khi người dùng chê |
| `flow-core.md` | Làm trên Flow: giao diện, model, bảng năng lực ở mục `4.0`, bảng giá credit ở mục `2.2`, giới hạn cứng, kịch bản thường gặp |
| `flow-tools.md` | Dùng hoặc tự tạo công cụ trong Flow |
| `prompt-library.md` | Viết prompt, cần prompt mẫu nguyên văn |
| `style-library.md` | Cần một phong cách cụ thể, hoặc clone style từ ảnh |
| `format-and-export.md` | Đổi tỉ lệ, ghép, xuất cho một nền tảng |
| `other-routes.md` | Remotion, Gemini Notebook, dịch đa ngôn ngữ, làm video ca nhạc |
| `api-guide.md` | Gọi API bằng code; bảng đủ mọi script ở mục `10.` |
| `troubleshooting.md` | Gặp lỗi, hoặc kết quả ra sai |
| `changelog.md` | Tính năng Flow có tồn tại không, từ bao giờ, cho gói nào; quy tắc tra nhiều nguồn |
| `content-playbook.md` | Chọn dạng nội dung, ước chi phí, lịch sản xuất, chính sách |

## Chạy bằng script

Script bản 2 chạy bằng Python của venv `~/.ai-video-studio/venv` (`bin/python` trên Linux,
`Scripts/python.exe` trên Windows), tạo bằng `python3 scripts/setup.py`. Mỗi script có `--selftest`
và `--help`.

| Lệnh | Khi nào |
|---|---|
| `python3 scripts/setup.py` | Máy mới: tạo venv, cài `requirements.txt`, kiểm tra ffmpeg và Node |
| `make_voice.py <dir>` | Giọng đọc từ `<dir>/script.json` (Gemini, edge-tts, hay file thu sẵn), ra `work/voice.wav` và `work/voice.json` có mốc từng từ |
| `captions_hf.py <dir>` | Phụ đề tô từng từ vào composition HyperFrames có marker `<!--CAPTIONS-->` và `/*CAPTION_TL*/` |
| `edit_video.py transcribe\|subs\|reframe\|loudness\|join\|cover` | Edit video có sẵn: chép lời, phụ đề, đổi tỉ lệ, -14 LUFS, nối, ảnh bìa |
| `measure_video.py <video> <out> --sheet x.jpg` | Đo cắt cảnh, độ to, khoảng lặng, tốc độ nói; ảnh ghép 30 khung |
| `grab_web.py <dir>` | Chụp đoạn văn của web page thật kèm vị trí cụm từ cần tô |
| `python scripts/doctor.py` | Máy mới: báo thiếu gì và cài bằng lệnh nào |
| `python scripts/render_hyperframes.py kich-ban.json out.mp4` | JSON thành MP4 dọc 1080x1920; tự đo độ dài và trích khung để mở ra xem |
| `python scripts/review_video.py out.mp4 --nen-tang shorts` | Số đo trước khi đăng, không cho điểm tổng |
| `python scripts/selftest.py` | Sau khi sửa script |
| `python scripts/gen_toc.py` | Sau khi sửa file trong `references/` |

Script đường Gemini API như `pipeline.py` tốn tiền ở mỗi bước, nên chạy từng bước một.
