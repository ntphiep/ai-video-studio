# Cảnh quay AI: Google Flow, Veo, Gemini Omni, Nano Banana

Loại này sinh cảnh quay hoặc ảnh bằng model của Google, rồi ghép vào video dựng bằng HyperFrames hoặc `edit_video.py join`. Dùng cảnh AI cho cảnh không có tư liệu thật; không dùng để giả tư liệu lịch sử hay người thật.

<!-- MUCLUC:BAT-DAU (sinh bang scripts/gen_toc.py, dung sua tay) -->
**Mục lục** (số dòng để đọc thẳng đúng đoạn, không cần nạp cả file)

- 1. Nhãn AI bắt buộc, dòng 18
- 2. Model và giá credit, dòng 28
- 3. Model nào làm được chế độ nào, dòng 52
- 4. Giới hạn cứng, dòng 68
- 5. Luật khi sinh clip, dòng 83
- 6. Gọi qua API, dòng 94
- 7. Viết prompt, dòng 114
- 8. Giữ nhân vật và style qua nhiều clip, dòng 124

<!-- MUCLUC:KET-THUC -->
## 1. Nhãn AI bắt buộc

| Nền tảng | Luật | Nguồn, đọc 15/12/2026 |
|---|---|---|
| YouTube | Khai báo nội dung AI "that seems realistic"; không cần cho kịch bản, caption, hoạt hình không giống thật | https://support.google.com/youtube/answer/14328491 |
| TikTok | Bắt buộc gắn nhãn cảnh hoặc người trông thật do AI tạo hay sửa nhiều | Community Guidelines, hiệu lực 24/09/2026 |
| Meta | Từ 02/12/2026 nội dung AI trông thật không gắn nhãn không được đề xuất | about.fb.com, bài 02/12/2026 |

Video có cảnh AI trông thật thì ghi `ai_generated: true` trong `ban-giao.json`; khai báo không làm giảm reach hay kiếm tiền trên YouTube.

## 2. Model và giá credit

Credit đọc ở nhãn `Generating will use N credits` của panel cài đặt trước khi bấm sinh; trang `one.google.com/ai/activity` hiện `AI credits: 0` nên không dùng làm số dư [live 08/09/2026].

Từ 15/12/2026 menu model video trong Flow chỉ còn 2 model `Omni 1.2 Flash` và `Veo 3.1 - Lite` [live 15/12/2026]; Veo 3.1 Fast, Veo 3.1 Quality và Omni Flash 1.1 không còn trong menu và trong trang credit.

| Model | Credit | Dùng cho |
|---|---|---|
| Omni Flash 1.2 360p, 3 tới 10 giây | 1 credit mỗi giây | Nháp rẻ nhất, chọn được độ phân giải và thời lượng |
| Omni Flash 1.2 720p, 3 tới 10 giây | 3 credit mỗi giây; đo live 3 giây 9 credit, 4 giây 12 credit | Bản dùng thật |
| Omni Flash 1.2, giây 11 tới 15 | 360p 2, 720p 6 credit mỗi giây thêm; chỉ gói Plus, Pro, Ultra | Clip dài 1 cảnh |
| Omni sửa video | cùng giá sinh mới theo giây | Sửa clip tối đa 10 giây (15 giây với gói trả phí) |
| Omni Extend 3 tới 10 giây | 360p 1, 720p 3 credit mỗi giây thêm; chỉ gói trả phí | Nối dài clip |
| Veo 3.1 Lite 720p, 4/6/8 giây | 10 credit; gói Ultra 5 | Thử hướng khác; panel Flow không có ô thời lượng, sinh ra 8 giây [live 15/12/2026] |
| Upscale lên 720p hoặc 1080p | 0 credit tới 10 giây, rồi 1 credit mỗi giây thêm; chỉ gói trả phí | Nâng clip sau khi sinh |
| Upscale 4K | 50 credit tới 10 giây; chỉ gói Ultra | Nâng clip sau khi sinh |
| Ảnh Nano Banana 3 | nhãn hiện 0 credit trên tài khoản Free [live 15/12/2026]; Nano Banana 2.1 và 2 Lite chưa đo | Nano Banana Pro chỉ còn cho gói Ultra và ngừng ngày 22/12/2026 [https://support.google.com/flow/answer/16352836] |

- Bảng giá đọc ở https://support.google.com/flow/answer/16526234 ngày 15/12/2026; số đo live cùng ngày trên tài khoản Free.
- Mọi tài khoản có 50 credit mỗi ngày, không cộng dồn; gói Plus thêm 200, Pro thêm 1.000, Ultra $100 thêm 10.000, Ultra $200 thêm 25.000 credit mỗi tháng [cùng trang, 15/12/2026].
- Tài khoản không trả phí có thể không sinh được video trong giờ cao điểm, khoảng 14:00 tới 17:00 UTC [cùng trang].
- Số dư credit xem ở menu avatar trên trang Flow, ví dụ `50 Google Flow credits` [live 15/12/2026].
- Clip rẻ nhất là Omni 360p 3 giây, 3 credit.

## 3. Model nào làm được chế độ nào

Nguồn https://support.google.com/flow/answer/16352836, đọc 15/12/2026.

| Chế độ | Veo 3.1 Lite | Omni Flash 1.2, không trả phí | Omni Flash 1.2, gói Plus, Pro, Ultra |
|---|---|---|---|
| Text to Video | 4, 6, 8 giây | 3 tới 10 giây | 3 tới 15 giây |
| Frames to Video | khung đầu, hoặc khung đầu và cuối; 4, 6, 8 giây | 3 tới 10 giây, chỉ bản web | 3 tới 15 giây, chỉ bản web |
| Ingredients to Video | chỉ 8 giây | 3 tới 10 giây | 3 tới 15 giây |
| Sửa video có sẵn | không | 3 tới 10 giây | 3 tới 15 giây |
| Extend | không | không | 3 tới 10 giây mỗi lần, chỉ bản web |

- Ô `Start` và `End` của chế độ Frames nhận khung đầu và khung cuối cho cả Omni 1.2 Flash [live 15/12/2026].
- Trong Flow chỉ Omni có ô độ phân giải (360p, 720p) và thanh `Length`; Veo 3.1 Lite không có 2 ô này [live 15/12/2026].
- Thanh nhập prompt mặc định bật `Flow agent`; bấm nút `Flow agent` để tắt agent thì mới hiện `Settings trigger` với tab Image, Video, Frames, Ingredients [live 15/12/2026].

## 4. Giới hạn cứng

| Giới hạn | Giá trị | Nguồn |
|---|---|---|
| Tỉ lệ video | chỉ 16:9 và 9:16; tỉ lệ khác qua tool Video Resizer, không tốn credit | live, doc Veo |
| Tỉ lệ ảnh | 16:9, 4:3, 1:1, 3:4, 9:16 | live |
| Độ phân giải | sinh 360p hoặc 720p, nâng lên 1080p hoặc 4K trong menu `Download media` | live 08/09/2026 |
| Video tải lên Flow | `.mov`, `.mp4`, `.avi`, `.wmv`; tối đa 60 giây, 1 GB | https://support.google.com/flow/answer/16935718 |
| Thoại trong 1 clip | khoảng 10 giây, 2 dòng | xfLoVaQxvv8 (mã b22), chưa tự đo |
| Sửa liên tiếp | khoảng 4 lượt, từ lượt 5 nhân vật trôi | jxp.com 21/05/2026, chưa tự đo |
| Watermark | bắt buộc watermark hiển thị ở Việt Nam, góc dưới phải; menu avatar ghi "Visible watermarking is required in your region" | https://support.google.com/flow/answer/16353333; live 06/09/2026 và 15/12/2026 |

- Tin tắt được watermark hiển thị từ 14/08/2026 là nguồn bên thứ ba [chưa xác minh]; SynthID vô hình và metadata C2PA vẫn còn.
- Crop hay đặt chữ thì chừa góc dưới phải; cắt trúng watermark không phải cách gỡ hợp lệ.

## 5. Luật khi sinh clip

| Luật | Lý do |
|---|---|
| Nháp ở Omni 360p, rồi nâng lên 1080p chứ không sinh lại | Nâng 1080p miễn phí cho gói trả phí |
| Báo số credit cho người dùng trước khi bấm sinh | Nhãn trong panel là nguồn duy nhất đáng tin |
| Prompt là 1 đoạn liền, không xuống dòng | Xuống dòng làm Flow hiểu thành nhiều lệnh, sinh dư |
| Chữ cần đúng từng ký tự thì không để model vẽ | Model đảo thứ tự cụm từ (n=1); dựng chữ bằng HyperFrames |
| Tải về rồi chạy `ffprobe` trước khi nói xong | Nhãn kích thước trên giao diện Flow có chỗ sai |
| Duyệt kịch bản và ảnh tham chiếu trước khi sinh hàng loạt | ezhxedVFbrs t=60-65s |

## 6. Gọi qua API

Base URL là `https://generativelanguage.googleapis.com/v1beta`; Google chạy 3 họ API khác cú pháp, nhầm họ là ra lỗi 400 hoặc 404.

| Việc | Endpoint | Script |
|---|---|---|
| Veo 3.1 | `models/<model>:predictLongRunning`, poll `GET /<name>` tới `done` | `scripts/generate_video.py --model fast` |
| Omni | `POST /interactions`, field snake_case | `scripts/generate_video.py` |
| Nano Banana | `models/<model>:generateContent`, `responseModalities: ["IMAGE"]` | `scripts/generate_image.py` |
| TTS (Gemini 3.8) | `POST /models/<model>:generateContent` với `profile` (kênh dùng), hoặc `POST /interactions` với style ở `speech_metadata`; `GET /voices` liệt kê giọng | `scripts/make_voice.py`, `scripts/list_voices.py` |
| Ảnh nháp miễn phí | Cloudflare Workers AI FLUX.1 schnell, 10.000 Neuron mỗi ngày | `scripts/generate_image_cf.py` |
| B-roll stock | Pexels, dùng thương mại không bắt buộc ghi công | `scripts/fetch_stock.py` |

- Khi gọi Veo qua API, `resolution` 1080p hay 4k, `referenceImages` và nối dài đều bắt buộc `durationSeconds` là `"8"`; tối đa 3 ảnh tham chiếu; 24 fps; video lưu trên server Google 2 ngày [https://ai.google.dev/gemini-api/docs/veo, 08/09/2026].
- Nối dài qua API ngược với Flow: Veo 3.1 và Fast nối được tới 148 giây, Lite thì không.
- Omni qua API sửa hay nối video tối đa 10 giây, tổng đầu ra tối đa 40 giây, chỉ nối vào cuối; không nhận `temperature`, system instruction [https://ai.google.dev/gemini-api/docs/omni].
- Model live ngày 14/12/2026 qua Composio gồm `gemini-3.8-flash-tts`, `gemini-3.8-flash-lite-tts`, `gemini-3.1-flash-image`, `gemini-3-pro-image`, `gemini-omni-1.2-flash`, `lyria-3.5`; không thấy model `veo` nào.
- `config.py` ghi `OMNI = "gemini-omni-1.2-flash"` từ 15/12/2026, khớp bản thấy live; id Veo, `gemini-3.1-flash-lite-image`, `lyria-3-clip-preview`, `lyria-3-pro-preview`, `gemini-3.5-flash` trong `config.py` không có trong danh sách trên [chưa xác minh còn sống hay không].
- Giá API theo giây từ phiên cũ chưa đối chiếu trang giá chính thức [chưa xác minh]; hỏi người dùng trước mọi lần gọi tốn tiền.

## 7. Viết prompt

- Veo dùng công thức `[Cinematography] + [Subject] + [Action] + [Context] + [Style & Ambiance]` [doc Google, 08/09/2026].
- Google gợi ý từ khoá máy quay `dolly shot`, `tracking shot`, `crane shot`, `aerial view`, `slow pan`, `POV shot`; từ khoá bố cục `wide shot`, `close-up`, `low angle`; từ khoá ống kính `shallow depth of field`, `macro lens`.
- Thoại để trong ngoặc kép; hiệu ứng âm thanh mở bằng `SFX:`; âm nền mở bằng `Ambient noise:`.
- Tả thứ muốn có thay vì phủ định: `a desolate landscape with no buildings or roads`, không viết `no man-made structures`.
- Mốc thời gian của Veo viết `[00:00-00:02]`; của Omni viết `[0-3s]`; 2 cú pháp không gộp.
- Omni có 4 thẻ `<FIRST_FRAME>`, `<LAST_FRAME>` (phải đi kèm `<FIRST_FRAME>`), `<IMAGE_REF_N>`, `<VIDEO_REF_N>`, N đếm từ 0.
- Quy trình Google khuyên có 3 bước: làm giàu prompt bằng Gemini, sinh ảnh đầu và cuối rồi nội suy, sinh ảnh tham chiếu rồi dùng Ingredients để giữ nhân vật.

## 8. Giữ nhân vật và style qua nhiều clip

- Khoá nhân vật bằng câu cụ thể như "IDENTICAL character design: ... do NOT change face, hair, outfit, or art style" [mCnR9j-Qk9Y, mã b17].
- Khoá sản phẩm bằng câu như "Retain the details of the dryer, do not alter the product's appearance. Ensure 100% representation of the dryer." [3o8SlHavQmQ, mã b03].
- Dùng lại đúng 2 tới 3 cụm mô tả ánh sáng cho cả project, ví dụ "golden hour, soft rim light, film grain".
- Mỗi lần sinh chỉ đổi máy quay, hoặc hành động, hoặc bối cảnh, không đổi 2 thứ cùng lúc.
- Clip AI rời rạc không liên quan nhau thuộc diện YouTube không cho kiếm tiền; mọi clip phải phục vụ 1 câu chuyện [https://support.google.com/youtube/answer/1311392].
