# Short dọc giải thích từ tư liệu thật

Loại này là video 9:16, 40 tới 60 giây, kể 1 chuyện có thật bằng tài liệu thật: trang sách scan, website, ảnh gốc, bản ghi người bản xứ. Quy trình chung ở `workflow.md`; file `references/type-short-explainer.md` chỉ ghi phần riêng.

## 1. Template `assets/templates/short-9x16/`

| File | Vai trò |
|---|---|
| `index.html` | Composition HyperFrames 1080x1920, 30 fps; máy quay đi trên 1 tấm giấy, mỗi trạm là 1 clip cảnh `#s1`, `#s2`, `#s3`, `#s4` |
| `script.json` | Lời mẫu 4 dòng, mỗi dòng mở 1 trạm (`"scene"`), engine `edge`, đọc bởi `make_voice.py` và `captions_hf.py` |
| `assets/media/` | Ảnh mẫu public domain như `earthrise.jpg`, `aldrin.jpg` |
| `web.json`, `assets/web/web.js`, `earthrise-nasa.png` | Thẻ website mẫu: `web.json` ghi trang và cụm cần tô, `grab_web.py` sinh ảnh và `web.js` |
| `assets/say/` | 2 bản ghi người bản xứ CC0 của Lingua Libre |
| `hyperframes.json` | Cấu hình project của HyperFrames |

- Lệnh `new_project.py short-9x16 <dir>` chép template, thêm font từ `assets/fonts/`, cả folder `assets/kit/` (`kit.js`, `sfx/`, `music/`), GSAP vào `assets/vendor/`, `meta.json` và folder `work/`.
- Giờ của trạm theo giọng: `captions_hf.py` đặt `data-start` mỗi trạm ở dòng có `"scene"`, giữ 0,6 giây chồng lấn, đặt root và clip `data-kit-full` dài bằng giọng cộng 0,3 giây, đặt SFX và bản ghi có `data-at="s4:+0.8"`; code đọc lại qua `K.S("s2")` nên không gõ số giây vào script [comment đầu `index.html`].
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
- Phụ đề của template cao 88 px, mép trên y 1150, mép dưới y 1238; thẻ ảnh của trạm kết thúc trên y 1130 để phụ đề không che dòng credit.
- Flow ở Việt Nam đóng watermark góc dưới phải; cảnh quay Flow chèn vào thì chừa góc đó.

## 3. Các bước riêng

1. Ghi file `nguon.md` trong project, mỗi câu khẳng định 1 dòng, kèm URL và giấy phép của hình đi kèm.
2. Ghi file `web.json` cho từng website cần hiện; field `find` là đoạn chữ chỉ đoạn văn cần chụp mới có, field `marks` là các cụm cần tô, chép đúng từng chữ trên trang.
3. Lệnh `grab_web.py <dir>` ghi ảnh 2x ở `assets/web/<name>.png` và toạ độ từng cụm ở `assets/web/web.js`.
4. Viết `script.json` theo khung 6 nhịp ở `craft.md` mục 1, rồi người dùng duyệt chữ.
5. Ghi `"scene": "<id trạm>"` vào dòng mở mỗi trạm, rồi chạy `make_voice.py <dir>`.
6. Chạy `captions_hf.py <dir>`: phụ đề, giờ từng trạm, độ dài root bằng giọng cộng 0,3 giây, SFX theo `data-at`.
7. Gắn chuyển động bằng helper của `kit.js`, mốc tính từ `K.S("<id trạm>")`, không gõ số giây tuyệt đối.
8. `hf.py <dir> check --json`, `hf.py <dir> snapshot --at ...`, demo 10 tới 20 giây, rồi `hf.py <dir> render -o work/render.mp4`.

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

- HyperFrames render 10 giây video mất 35 giây trên máy Windows; trên máy Ubuntu Ryzen 7 5700G, template này với giọng `edge` 14,03 giây render 14,33 giây video trong 54 giây [live 15/12/2026].
- Bản render thô thường nhỏ hơn -14 LUFS; luôn chạy `edit_video.py loudness` sau render.

## 6. Lỗi hay gặp

| Lỗi | Cách tránh |
|---|---|
| Phụ đề lệch sau 1 clip bản xứ chèn giữa | `captions_hf.py --gap <giây>:<độ dài clip>` |
| Chữ đè cột nút TikTok | Giữ chữ phía dưới y 840 trong x 120 tới 780 |
| Tween trên phần tử có CSS `transform` bị nhảy | Dùng thuộc tính CSS `rotate` cho góc nghiêng, như template |
| Video còn chạy lâu sau từ cuối, hoặc bị cắt khi giọng dài hơn | Chạy lại `captions_hf.py` sau mỗi lần sinh giọng; nó đặt độ dài theo giọng cộng `--tail` 0,3 giây; không thẻ "link ở comment" |
| Hình đứng yên giữa 2 lần chữ hiện | Thêm `kenBurns` hoặc `cam` chạy suốt cảnh |
