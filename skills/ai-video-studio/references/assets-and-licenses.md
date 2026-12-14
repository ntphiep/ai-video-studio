# Hình, âm thanh, font và giấy phép

Người dùng chê khối credit dài trong mô tả ngày 15/12/2026 [`lessons.md`]. Cách tránh là chọn nguồn không cần credit ngay từ đầu, và khi phải credit thì gom thành 1 dòng.

## 1. Thứ tự ưu tiên nguồn

CC (Creative Commons) là bộ giấy phép mở: CC0 từ bỏ mọi quyền, CC BY (Attribution) bắt buộc ghi tên tác giả, CC BY-SA (Attribution ShareAlike) thêm điều kiện chia sẻ cùng giấy phép.

| Hạng | Loại | Ví dụ | Credit |
|---|---|---|---|
| 1 | Public domain | Scan sách in trước 1900, ảnh NASA (cơ quan hàng không vũ trụ Mỹ), tranh cổ trên Wikimedia Commons | Không bắt buộc |
| 2 | CC0 | Âm thanh Freesound gắn "zero (cc0)", một số bản ghi Lingua Libre | Không bắt buộc |
| 3 | Thứ tự làm | Chụp website bằng `grab_web.py`, ảnh do người dùng chụp, nhạc tự tổng hợp | Ghi nguồn website trong hình |
| 4 | Stock cho dùng không cần ghi công | Pexels qua `scripts/fetch_stock.py` | Không bắt buộc, theo https://www.pexels.com/license/ |
| 5 | CC BY | Nhạc Kevin MacLeod CC BY 4.0, ảnh Wikimedia CC BY | 1 dòng, xem mục 3 |
| 6 | CC BY-SA | Ảnh Wikimedia CC BY-SA, chữ trích Wikipedia CC BY-SA 4.0 | 1 dòng, và có thể kéo theo điều kiện chia sẻ cùng giấy phép |
| Loại | NC (phi thương mại), ElevenLabs gói Free, nguồn không rõ giấy phép | Freesound "attribution noncommercial (by-nc)" | Không dùng cho kênh có kiếm tiền |

- Freesound chỉ có 3 giấy phép "zero (cc0)", "attribution (by)" và "attribution noncommercial (by-nc)", cộng Sampling+ cũ ở vài âm thanh [https://freesound.org/help/faq/, đọc 15/12/2026].
- Mỗi file trên Wikimedia Commons và Lingua Libre có giấy phép riêng ở trang file; đọc trang file, không đoán theo website.
- Giấy phép bản ghi Forvo chưa đọc được (trang điều khoản trả HTTP 403 ngày 15/12/2026) [chưa xác minh]; chưa dùng Forvo khi chưa đọc điều khoản.

## 2. Ghi nguồn trong project

Mỗi hình, âm thanh, bản ghi đưa vào project có 1 dòng trong `nguon.md` của project.

| Cột | Ví dụ |
|---|---|
| File trong project | `assets/media/earthrise.jpg` |
| Tác giả | NASA, Bill Anders |
| Giấy phép | public domain |
| URL trang gốc | trang file trên Wikimedia Commons |
| Có sửa không | crop 9:16 |

Dòng này là nguồn cho credit ở mục 3 và cho câu hỏi "ảnh này lấy ở đâu" của người dùng.

## 3. Dòng credit ngắn nhất hợp lệ

CC BY 4.0 bắt giữ tên tác giả, thông báo giấy phép, link tới tác phẩm nếu có, và ghi rõ nếu đã sửa [https://creativecommons.org/licenses/by/4.0/legalcode.en, mục 3(a)(1), đọc 15/12/2026]. Mục 3(a)(2) cho làm việc đó "in any reasonable manner", ví dụ "by providing a URI or hyperlink to a resource that includes the required information".

| Trường hợp | Dòng credit |
|---|---|
| Chỉ public domain, CC0, Pexels, tự làm | Không cần dòng nào |
| 1 tác phẩm CC BY | `Nhạc: Kevin MacLeod, CC BY 4.0` kèm link trang gốc |
| Nhiều tác phẩm CC BY hoặc CC BY-SA | `Nguồn hình và nhạc: <link tới trang credit>`; trang đó liệt kê đủ tác giả, giấy phép, link, chỗ đã sửa |
| Giọng AI | Không đưa vào credit; khai báo AI theo luật nền tảng ở `type-ai-footage.md` mục 1 |

- Không dán khối credit nhiều dòng dính liền trong mô tả; người dùng gọi đó là "AI slop" ngày 15/12/2026.
- Field `credits` trong `ban-giao.json` chứa đúng dòng trên, hoặc rỗng.
- CC BY-SA 4.0 bắt bản chuyển thể dùng giấy phép "with the same License Elements" [legalcode by-sa 4.0, mục 3(b)(1)]; ghép 1 ảnh BY-SA vào video có tính là chuyển thể không thì [chưa xác minh], nên ưu tiên tránh BY-SA.

## 4. Font

| Font | File | Giấy phép | Dùng cho |
|---|---|---|---|
| Be Vietnam Pro Medium, ExtraBold | `assets/fonts/BeVietnamPro-Medium.ttf`, `assets/fonts/BeVietnamPro-ExtraBold.ttf` | SIL Open Font License, file `assets/fonts/OFL.txt` | Chữ Việt mặc định của mọi template |

- Không dùng Caveat cho chữ Việt vì lệch dấu [`lessons.md`].
- Font khác phải hỗ trợ đủ dấu tiếng Việt; kiểm tra bằng `snapshot` một câu có đủ dấu như "Ở đâu ỡm ờ, cũng phải lấy ước mơ".
- Font tải về để cạnh template trong `assets/fonts/` của project và khai báo `@font-face`, kèm file giấy phép.

## 5. Nhạc và hiệu ứng âm thanh

- Kit có sẵn 4 hiệu ứng âm thanh `assets/kit/sfx/tick.wav`, `assets/kit/sfx/pop.wav`, `assets/kit/sfx/stamp.wav`, `assets/kit/sfx/whoosh.wav` và nhạc nền `assets/kit/music/bed.m4a`; giấy phép xem ghi chú của người giữ `assets/kit/` [chưa xác minh ở bản này].
- Nhạc tự tổng hợp bằng code không cần credit: tổng hợp nhạc 120 BPM (nhịp mỗi phút) và SFX (hiệu ứng âm thanh ngắn) click, whoosh trong Node rồi canh hình theo nhịp [747ZnEtsRbg t=870-930s].
- Nhạc Suno hay nhạc AI khác: đọc điều khoản của gói đang dùng trước khi đưa vào video kiếm tiền [chưa xác minh].
- Freesound lọc giấy phép "Creative Commons 0" trước khi tải.

## 6. Hình của người thật và thương hiệu

- Logo chính thức chỉ dùng để nhắc đúng thương hiệu đó, không làm như được tài trợ.
- Ảnh người thật lấy từ nguồn có giấy phép; không sinh ảnh AI giả người thật.
- Học style video mẫu thì lấy ngữ pháp hình, không lấy nội dung, logo hay nhân vật [747ZnEtsRbg t=700-720s].
