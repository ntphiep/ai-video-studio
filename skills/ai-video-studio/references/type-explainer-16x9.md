# Explainer ngang 16:9 và slideshow ảnh có lời

Loại này gồm video ngang giải thích 1 ý (YouTube dạng dài) và slideshow ảnh tư liệu có giọng kể. Quy trình chung ở `workflow.md`; luật hình và chuyển động ở `craft.md`.

## 1. Template

| Template | Khung | Dùng khi | Ghi chú |
|---|---|---|---|
| `assets/templates/explainer-16x9/` | 1920x1080, 30 fps | Giải thích 1 cơ chế, 1 chuyện, có sơ đồ lớn dần | Mỗi nhịp là 1 clip `#sc1`, `#sc2`, `#sc3`, mỗi clip có 1 wrapper `.in` để kit di chuyển [comment đầu `index.html`] |
| `assets/templates/slideshow/` | 1920x1080 | Chuỗi ảnh thật có giọng kể, như tranh, ảnh lịch sử | Ảnh mẫu public domain: `great-wave.jpg`, `red-fuji.jpg`, `earthrise.jpg`, `blue-marble.jpg` |

- Chữ nằm trong khung title-safe 80%: x từ 192 tới 1728, y từ 108 tới 972 [comment đầu `explainer-16x9/index.html`].
- Mỗi nhịp bắt đầu ở dòng `script.json` có `"scene": "sc2"`; `captions_hf.py` ghi `data-start`, `data-duration` của clip theo `work/voice.json`, code đọc lại qua `K.S()`.
- Phụ đề, giọng và biến màu dùng chung cách với `short-9x16`, xem `type-short-explainer.md` mục 1.

## 2. Explainer: 1 ý, 1 ví dụ đi hết

Luật lấy từ `references/types/explainer.md` của skill `hyperframes`.

| Xấu | Tốt |
|---|---|
| Đi 1 vòng qua nhiều fact rời | 1 ví dụ thật đi qua mọi bước tới câu trả lời |
| Sơ đồ hoàn chỉnh thả xuống 1 lần | Sơ đồ bắt đầu từ hình đơn giản nhất, mỗi nhịp thêm 1 phần đúng lúc giọng gọi tên |
| Slide bullet, có legend | Nhãn nằm trên đúng bộ phận, có đường dẫn khi cần |
| Mở bằng khái niệm trừu tượng | Mở ở chỗ người xem đã biết: 1 người, 1 nơi, 1 câu họ hay hỏi |
| Thẻ thương hiệu ở cuối | Kết bằng 1 câu nói lại ý chính |

- Mỗi cảnh có giọng giữ khoảng 19 từ nói.
- Mọi con số trên hình lấy từ nguồn; số nguồn không cho thì bỏ, hoặc ghi rõ là minh hoạ.
- Kiểm tra logic từng bước trước khi làm animation; sơ đồ đẹp mà sai còn tệ hơn không có.
- Video dạng danh sách chỉ làm khi có 1 câu hỏi xuyên suốt: các mục xếp tăng dần độ lạ, mục cuối được nhắc trong 45 giây đầu nhưng chưa trả lời [X15ClJ62NaA, đỉnh heatmap ở mục số 1].

## 3. Slideshow không thành bản trình chiếu

YouTube không cho kiếm tiền với "Image slideshows, templated storylines, or scrolling text with minimal or no narrative" [https://support.google.com/youtube/answer/1311392, đọc 15/12/2026]. Slideshow của plugin vì vậy luôn có giọng kể, có ý riêng, và hình chuyển động suốt.

| Dấu hiệu bản trình chiếu | Cách chữa | Số đo |
|---|---|---|
| Khung đứng yên giữa 2 lần hiện chữ | Máy quay chạy suốt cảnh bằng `kenBurns` hoặc `cam`, không chỉ lúc vào và ra | Đoạn bất động có 2,4% pixel đổi mỗi giây sau khi sửa [live 09/09/2026, Remotion] |
| Cảnh thay cảnh tức thì | 2 cảnh cùng có mặt khoảng 0,4 giây | 12 khung giao nhau ở 30 fps |
| Mọi cảnh căn giữa, đối xứng | Mỗi cảnh 1 hướng: đẩy vào, lùi ra, lia ngang, trượt chéo | |
| Ảnh như nhau về cỡ | Xen cận chi tiết, toàn cảnh, ảnh cắt dán | |

- Ken Burns thông thường chạy 1 tới 2% mỗi giây; 0,25% mỗi giây ở bản Remotion cũ là lựa chọn, không phải chuẩn [live 09/09/2026].
- Hạt nhiễu đổi mỗi 3 khung làm file nặng gấp 3, từ 11 MB lên 35 MB; chỉ bật khi style cần.
- Phóng to làm mất nội dung ở rìa; render khung đầu và cuối mỗi cảnh rồi xem dải 8 px sát rìa.
- Bảng dữ liệu dày đứng gần yên để người xem đọc kịp.
- Người dùng nói "giống slide" thì vào cảnh sau qua 1 vật trên hình, cắt giữa lúc đang chuyển động [skill `hyperframes`, `references/motion.md`].

## 4. Các bước riêng

1. Chọn 1 ý chính, viết thành 1 câu ở đầu `kich-ban.md`; câu đó có mặt trong 45 giây đầu, được nhắc lại sau mỗi chặng và là câu kết. Chặng nào không trả lời câu hỏi ở tiêu đề thì bỏ, để dành làm short. Video `top-su-that` ngày 17/12/2026 chỉ có 3 trên 10 chặng trả lời tiêu đề, người dùng xem xong không nhớ được gì.
2. Chọn 1 ví dụ thật làm xương sống; ghi nguồn vào `nguon.md`.
3. Gom ảnh public domain trước, theo `assets-and-licenses.md`.
4. Viết `script.json`, rồi sinh giọng bằng `make_voice.py`; đặt mỗi nhịp theo mốc dòng trong `work/voice.json`.
5. Dựng sơ đồ lớn dần bằng helper `kit.js`; nhịp nào gọi tên bộ phận thì bộ phận đó hiện ở nhịp đó.
6. Demo 20 giây đầu, người dùng duyệt, rồi làm cả bài.
7. Đo bằng `measure_video.py <video> <out> --sheet <sheet.jpg>` và đi checklist `craft.md` mục 5.
8. Video trên 3 phút: render từng phần khoảng 2 phút bằng `--start` và `--end`, luôn ghi đủ 2 mốc; phần nào hỏng thì render lại phần đó. Ghép riêng hình bằng `ffmpeg -f concat`, rồi đặt 1 file tiếng của cả bài; ghép cả tiếng thì trễ 21 tới 56 ms mỗi chỗ nối [live 16/12/2026, 2 phần].
9. Video từ 8 phút có bảng chapter trong mô tả, lấy mốc từ `work/voice.json`.
10. Màn hình kết thúc trên khung 1920x1080: YouTube Studio chỉ cho đặt thành phần trong vùng x 42 tới 1872, y 139 tới 913. Đĩa tròn chừa cho nút đăng ký 300 px đặt góc trên trái ở x 96, y 150; ô video ở x 1010 tới 1830, y 180 tới 640. Video `top-su-that` đặt đĩa ở y 84 nên nút đăng ký lệch xuống khoảng 57 px [đo trong YouTube Studio 18/12/2026].

## 5. Độ dài và nền tảng

| Nền tảng | Tỉ lệ | Độ dài hợp lý | Nguồn |
|---|---|---|---|
| YouTube ngang | 16:9 | 3 tới 15 phút tuỳ nội dung | kinh nghiệm cộng đồng, giới hạn hiện hành [chưa xác minh] |
| Facebook, Instagram feed | 16:9 hoặc 1:1 | | [chưa xác minh] |

- Cần bản dọc từ bản ngang thì dùng `edit_video.py reframe --to 9:16 --mode blur`, nhưng chữ phải nằm giữa; tốt hơn là dựng riêng bằng `short-9x16`.
- Ảnh bìa 16:9 lấy bằng `edit_video.py cover <video> <giây> bia.jpg`.

## 6. Thumbnail 16:9

- Chốt tiêu đề và thumbnail trước kịch bản [cL4DDHREfeM t=720s].
- 1 vật, trống ít nhất 50%, tối đa 2 màu, chữ 3 tới 4 từ [Yv6RLQv889M t=90s, 780s].
- Làm 3 bố cục khác hẳn nhau, xem ở bề ngang 320 px rồi mới chọn.
- Khung 0 của video là đúng vật trên thumbnail, câu đầu nhắc lại lời hứa của tiêu đề [Byorn1PzkBs t=180s].
