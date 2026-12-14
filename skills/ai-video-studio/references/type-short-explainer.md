# Short dọc giải thích từ tư liệu thật

Loại này là video 9:16, 40 tới 60 giây, kể 1 chuyện có thật bằng tài liệu thật: trang sách scan, website, ảnh gốc, bản ghi người bản xứ. Quy trình chung ở `workflow.md`; file `references/type-short-explainer.md` chỉ ghi phần riêng.

## 1. Template `assets/templates/short-9x16/`

| File | Vai trò |
|---|---|
| `index.html` | Composition HyperFrames 1080x1920, 30 fps; máy quay đi trên 1 tấm giấy, mỗi trạm là 1 clip cảnh `#s1`, `#s2`, `#s3` |
| `script.json` | Lời mẫu 3 dòng, engine `edge`, đọc bởi `make_voice.py` và `captions_hf.py` |
| `assets/media/` | Ảnh mẫu public domain như `earthrise.jpg`, `aldrin.jpg` |
| `assets/web/web.js`, `earthrise-vi.png` | Thẻ website mẫu do `grab_web.py` sinh |
| `hyperframes.json` | Cấu hình project của HyperFrames |

- Lệnh `new_project.py short-9x16 <dir>` chép template, thêm font từ `assets/fonts/`, cả folder `assets/kit/` (`kit.js`, `sfx/`, `music/`), `meta.json` và folder `work/`.
- Mỗi cảnh đổi giờ bằng `data-start` và `data-duration` của clip; code đọc qua `K.S("s2")` nên không sửa số trong script [comment đầu `index.html`].
- Màu và font là các biến composition khai báo trên thẻ `<html>`, gồm biến màu `paper`, `ink`, `accent`, `highlight`, `accent3` và biến font `fontDisplay`, `fontBody`.
- Phụ đề do `captions_hf.py` ghi giữa marker `<!--CAPTIONS-->` và `/*CAPTION_TL*/`; không sửa tay vùng này.

## 2. Vùng an toàn 9:16

Chữ nằm trong dải mà TikTok, Reels và Shorts đều để trống trên khung 1080x1920 [skill `hyperframes`, `references/types/vertical.md`].

| Vùng | Toạ độ, px |
|---|---|
| Dải chữ | y từ 288 tới 1248 |
| Bề ngang phía trên y 840 | x từ 120 tới 888 |
| Bề ngang phía dưới y 840 | x từ 120 tới 780, chừa cột nút bên phải |

- Phụ đề video `chu-v` dời lên trong vùng an toàn, cỡ 56 px, lệch trái 40 px, để khỏi đè cột nút TikTok [`side-income/nguon/phien-win/ai-video-studio-v2.md`].
- Flow ở Việt Nam đóng watermark góc dưới phải; cảnh quay Flow chèn vào thì chừa góc đó.

## 3. Các bước riêng

1. Ghi file `nguon.md` trong project, mỗi câu khẳng định 1 dòng, kèm URL và giấy phép của hình đi kèm.
2. Ghi file `web.json` cho từng website cần hiện; field `find` là đoạn chữ chỉ đoạn văn cần chụp mới có, field `marks` là các cụm cần tô, chép đúng từng chữ trên trang.
3. Lệnh `grab_web.py <dir>` ghi ảnh 2x ở `assets/web/<name>.png` và toạ độ từng cụm ở `assets/web/web.js`.
4. Viết `script.json` theo khung 6 nhịp ở `craft.md` mục 1, rồi người dùng duyệt chữ.
5. Chạy `make_voice.py <dir>`; đọc mốc `lines[].start` trong `work/voice.json`.
6. Đặt `data-start` của từng cảnh bằng mốc dòng đầu của cảnh; cảnh cuối hết trong 0,4 giây sau từ cuối.
7. Gắn chuyển động bằng helper của `kit.js` theo mốc từng từ trong `work/voice.json`.
8. Chạy `captions_hf.py <dir>`, rồi `check --json`, `snapshot`, demo 10 tới 20 giây, render.

## 4. Helper của `assets/kit/kit.js` cho tài liệu thật

| Cần | Helper | Ghi chú |
|---|---|---|
| Ảnh có khung giấy và dòng credit nhỏ | `photo(target)` | khối `.k-frame > .k-layer > img` |
| Khoanh 1 chữ trên trang scan | `ring(target, {x, y, rx, ry}, t)` | toạ độ theo pixel của ảnh khi `.k-layer` có `data-iw` |
| Tô vàng 1 dòng | `marker(target, [[x, y, w, h]], t)` | |
| Zoom vào 1 vùng ảnh | `focus(target, [x, y, w, h], t, d)`, `kenBurns(target, t, d)` | |
| Thẻ website thật, tô cụm đang nói | `webCard(id, name)`, `mark(id, phrase, t)` | đọc `assets/web/web.js` |
| Chữ to hiện theo giọng | `words(sel, t, {mode})`, `type(sel, t)`, `count(sel, t, d, a, b)` | `mode` là `ink`, `blur` hoặc `rise` |
| Máy quay đi giữa các trạm | `cam(world, t, d, {x, y, s})`, `whip(out, in, t)` | |

- Bảng helper đủ nằm ở comment đầu file `kit.js`.
- Mọi helper nhận thời điểm tuyệt đối t, nên seek tới khung nào cũng ra đúng hình; không trỏ helper vào phần tử `.clip`, chỉ vào phần tử con.

## 5. Số đo của các short đã làm

| Video | Dài | Giọng | Độ to | Nguồn |
|---|---|---|---|---|
| `chu-v` | 62,11 giây lời, 10 trạm | Gemini Iapetus, `tempo` 1,12, 228 từ, Whisper nghe 0,92 | -14,0 LUFS sau chuẩn hoá, bản render đầu -18,8 | `side-income/nguon/phien-win/ai-video-studio-v2.md` |
| `ene` | | 232 âm tiết mỗi phút | | `side-income/07` |
| `tieng-anh` | 80,88 giây | Gemini | | `side-income/video/tieng-anh/ban-giao.json` |

- HyperFrames render 10 giây video mất 35 giây trên máy Windows; trên AS-P33 render thử 6,2 giây ra 1080x1920, -13,9 LUFS [`ai-video-studio-v2.md`].
- Bản render thô thường nhỏ hơn -14 LUFS; luôn chạy `edit_video.py loudness` sau render.

## 6. Lỗi hay gặp

| Lỗi | Cách tránh |
|---|---|
| Phụ đề lệch sau 1 clip bản xứ chèn giữa | `captions_hf.py --gap <giây>:<độ dài clip>` |
| Chữ đè cột nút TikTok | Giữ chữ phía dưới y 840 trong x 120 tới 780 |
| Tween trên phần tử có CSS `transform` bị nhảy | Dùng thuộc tính CSS `rotate` cho góc nghiêng, như template |
| Video còn chạy lâu sau từ cuối | Cảnh cuối hết trong 0,4 giây sau từ cuối; không thẻ "link ở comment" |
| Hình đứng yên giữa 2 lần chữ hiện | Thêm `kenBurns` hoặc `cam` chạy suốt cảnh |
