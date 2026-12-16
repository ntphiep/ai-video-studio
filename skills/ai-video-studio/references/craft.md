# Tay nghề: để video không trông như máy làm

File `references/craft.md` gom luật về kịch bản, hình, chuyển động, âm thanh và số đo, mỗi luật kèm nguồn. Cột Xấu và Tốt là ví dụ thật từ video đã làm hoặc đã đo.

<!-- MUCLUC:BAT-DAU (sinh bang scripts/gen_toc.py, dung sua tay) -->
**Mục lục** (số dòng để đọc thẳng đúng đoạn, không cần nạp cả file)

- 1. Kịch bản và hook, dòng 18
- 2. Hình: xấu và tốt, dòng 42
- 3. Chuyển động, dòng 59
- 4. Ngưỡng đo, dòng 79
- 5. Checklist tự soát trước bàn giao, dòng 93
- 6. Âm thanh, dòng 104
- 7. Học style từ video mẫu, dòng 123
- 8. Vòng duyệt để sửa rẻ, dòng 134

<!-- MUCLUC:KET-THUC -->
## 1. Kịch bản và hook

Hook là 3 giây đầu, quyết định người xem lướt qua hay ở lại.

| Xấu | Tốt | Nguồn |
|---|---|---|
| Mở bằng tên bài: "Phân biệt A, B, C" | Mở bằng câu hỏi về thứ ai cũng gặp, hoặc nói thẳng 1 ngộ nhận là sai | 18 short nhóm view cao, 0 short mở bằng tên bài [nguon/vong-3 so-do-tong-hop.csv] |
| Giới thiệu kênh ở câu đầu: "Đây là bản tin nóng AI và Data Engineering" | Câu đầu là tin hoặc câu hỏi | CAC5ninOK5Q t=12.5s so với SM7c989ug1I t=0s |
| Câu đố bắt người xem chờ 2 giây | Trả lời nhỏ ở khoảng 30 tới 40% video, điều lạ lớn hơn ở 62 tới 78% | 7wdo_AOir4o t=31s; aSg9oXeknIw t=18.7s trên 49s |
| Liệt kê số: "140 câu quiz, 167 flashcard và 169 service AWS" | Câu có người nói: "Lấy cái ghi chú đầu tiên á, đổi thành một cái reminder dùm mình" | `1-cert-hub.mp4` t=6.5s so với SM7c989ug1I t=9s |
| Kết bằng lời mời comment chung | Câu cuối gọi lại câu hook, hoặc 1 lời khuyên cụ thể | aSg9oXeknIw t=41.9s; SM7c989ug1I t=172s |

- Lời bắt đầu ở 0,0 giây; câu hook tối đa 12 âm tiết; chữ hook to từ khung đầu.
- Khung 0 là 1 vật to trên nền trơn, cao khoảng 35% khung trở lên, và câu đầu nói đúng vật đó trong dưới 2 giây. Kênh The Story of Language: video `ss` mở bằng chữ ß cao 36,5% khung, câu đầu 1,31 giây, được YouTube Shorts feed phân phối 91,0% lượt xem; video `tieng-anh` mở bằng ảnh nhiều chi tiết, chữ cao khoảng 2,4% khung, câu đầu 3,14 giây, Shorts feed 0% (file `side-income/nguon/kenh/phan-tich-video.md`, commit `20fd63e`; quan hệ nhân quả là suy luận).
- Giọng TTS không có mặt người như các kênh lớn cùng ngách (RobWords, Langfocus, Name Explain), nên chữ hoặc vật ở giây 0 phải giữ mắt người xem thay cho mặt người (suy luận, cùng file).
- Câu hỏi để comment đặt ngay trong video, dạng 2 lựa chọn; câu hỏi chỉ nằm trong caption của `ss` được 0 comment trên Instagram (cùng file).
- Neo vào thứ người Việt đã biết trước khi sang chuyện nước ngoài: dấu thanh, chữ Quốc ngữ, từ Hán Việt.
- Khung 6 nhịp cho short 45 giây: hook 0 tới 3 giây, neo 3 tới 8, gốc chuyện 8 tới 18, bằng chứng thật 18 tới 28, twist 28 tới 35, kết vòng 35 tới 45.
- Field `speak` viết theo cách đọc, số thành chữ và viết tắt thành âm; field `say` giữ chữ gốc cho phụ đề. Chi tiết ở `voice.md` mục 3.
- Đếm từ theo cảnh: short 30 giây khoảng 15 từ mỗi cảnh, 76 từ cả bài, để lời không chồng lên cảnh sau [kgycqNmuw30 t=420-450s].
- Video dài mở 1 câu hỏi mới mỗi 60 tới 90 giây, trước khi trả lời xong câu cũ [DiZnbihU4NM t=360-390s].
- Giọng phục dựng hay tiếng nước ngoài luôn có chữ đồng bộ trên hình: 6 trên 6 video ngôn ngữ nhiều view làm vậy [WeW1eV7Oc5A t=200s, RPlaN1EB7gA t=1008s]. Đoạn phân loại, bảng âm dài 30 tới 90 giây là chỗ tụt; cắt ngắn hoặc cho người xem đọc theo [Gemini nhận xét, 16/12/2026].
- Viết 10 câu mở rồi giữ câu hay nhất trước khi dựng; chép cách edit của người khác không cứu được câu mở dở [7718138925432294678 t=6-22s].

## 2. Hình: xấu và tốt

| Xấu | Tốt | Nguồn |
|---|---|---|
| Chữ đen trên thẻ trắng suốt 36 giây, chỉ đổi màu thẻ | Xen tài liệu thật, website thật, bản đồ, tay và vật thật | ghi chép `thu-c`, mục "Chỗ còn giống AI làm" |
| Ảnh web tĩnh nhỏ, chữ trong ảnh không đọc được | Chụp đúng đoạn văn bằng `grab_web.py`, phóng to, tô cụm từ đang nói | `1-cert-hub.mp4` t=6-29s |
| Icon chung, hình minh hoạ chung chung | Logo chính thức, ảnh gốc, scan trang sách | `lessons.md`, luật 1 tới 6 |
| Phụ đề chồng lên chữ khác trên hình | Phụ đề 2 tới 3 chữ, trong vùng an toàn, không đè chữ của cảnh | ghi chép `thu-c` |
| Cùng 1 đoạn hình dùng lại 3 lần | Mỗi cảnh 1 hình riêng | ghi chép `thu-c` |
| Dấu chấm giữa U+00B7 và gạch ngang dài U+2014 trong chữ trên hình | Dấu phẩy, dấu chấm, xuống dòng | `lessons.md` 13/12/2026 |
| Minh hoạ đè lên mặt, người, đồ vật trong footage | Dò từng khung kể cả lúc zoom, đặt vào chỗ trống gần nhất, thiếu chỗ thì thu còn 80 tới 90% | 72gSlA7W3hc t=480-510s |
| Minh hoạ là tranh hay cảnh đẹp chung chung | Thẻ, số liệu, nhãn bước, chữ nhấn chạy theo lời; tìm 5 tới 8 mẫu theo từ khoá "typography motion graphic" | 72gSlA7W3hc t=300-390s |
| Tiêu đề, người, phụ đề cùng 1 lớp phẳng | Tách người khỏi nền, xếp tiêu đề sau người và phụ đề trước người | 7718826713374870815 t=0-27s |

- Template trong `assets/templates/` dùng chất liệu giấy, mực, ảnh dán; giữ 1 bộ màu và 1 bộ font cho cả series.
- Màu nhấn chỉ dùng để tô từ đang nói hoặc chi tiết đang chỉ.

## 3. Chuyển động

Thư viện chuyển động chung là `assets/kit/kit.js`; dùng helper có sẵn trước khi viết tween mới.

| Kỹ thuật | Cách làm | Nguồn |
|---|---|---|
| Easing | Không chuyển động tuyến tính; `power3.inOut` cho di chuyển, nảy nhẹ khi chữ rơi | `side-income/08` |
| Overlap | Các phần tử lệch nhau 60 tới 120 ms, không hiện cùng lúc | `side-income/08` |
| Máy quay luôn chạy | 1 chuyển động chậm suốt cảnh, mỗi cảnh 1 hướng khác | video Remotion 09/09/2026: đoạn bất động có 2,4% pixel đổi mỗi giây sau khi sửa |
| Chuyển cảnh chồng lấn | 2 cảnh cùng có mặt khoảng 0,4 giây; chuyển cảnh có nguyên nhân trên hình như zoom qua nút, vật thành nền | skill `hyperframes`, file `references/motion.md` |
| Match-cut | Chữ cuối cảnh này thành chữ đầu cảnh sau | `side-income/08` |
| Light sweep, kinetic type | Vệt sáng quét chữ khi nói từ khoá; từ khoá rất to, hiện theo nhịp giọng | fTuxA5dJKXg t=0-18.8s |

- Mỗi 1,5 tới 2,5 giây phải có 1 thay đổi hình; dòng cần đọc giữ 0,5 giây cộng 0,3 giây mỗi từ.
- Mặc định trông như máy sinh, theo `references/motion.md` của skill `hyperframes`: chữ cứ trôi hoặc phồng sau khi đã đứng; mọi cảnh vào cùng 1 kiểu; nảy trên UI; vòng chạm khi bấm.
- Người dùng nói "giống slide" thì vào cảnh sau qua 1 vật trên hình, cắt giữa lúc đang chuyển động.
- Trước khi phóng vào chi tiết, giữ toàn cảnh đủ lâu để người xem thấy chi tiết nằm ở đâu [6i4doBrD98s t=360-390s].
- Bảng dữ liệu dày là ngoại lệ, đứng gần yên để người xem đọc kịp.
- Bảng 20 hiệu ứng có nhãn công dụng: zoom through, pop in, mask transition, count up, parallax, line draw, overshoot, light sweep, impact shake và 11 hiệu ứng khác [fTuxA5dJKXg t=0-18.8s]; xem danh sách đủ ở `nguon/vong-7/tong-hop.md` của repo side-income.

## 4. Ngưỡng đo

Ngưỡng lấy từ video người làm có view cao; đo bằng `scripts/measure_video.py`.

| Đo | Đạt | Video người làm | Video AI bị chê | Nguồn |
|---|---|---|---|---|
| Âm tiết mỗi phút, tiếng Việt | 230 trở lên | 250 tới 295 | 200 tới 223 | `side-income/05` bảng so sánh |
| Khoảng nghỉ dài nhất giữa 2 từ | tối đa 0,6 giây | trung vị 0,42 | 1,42 | `side-income/07`, `05` |
| Im tuyệt đối dưới -80 dB trên 0,2 giây | 0 lần | 0 | 6 tới 10 lần | `silencedetect`, `side-income/05` |
| Còn chạy sau từ cuối | tối đa 0,4 giây | 0,15 tới 0,43 | 2,04 tới 11,59 | Whisper, `side-income/05` |
| Độ to | -14 LUFS (Loudness Units Full Scale, đơn vị đo độ to), true peak dưới -1 dBFS | -21,3 tới -12,7 | | `ebur128`; skill `hyperframes` `references/sound.md` |
| Độ dài cảnh, video dài 16:9 | trung vị khoảng 4 giây, p90 tối đa 11 giây | 4,1 và 10,8 giây | | RobWords cSsyG2pE-GY, đo bằng `select=gt(scene,0.25)` |
| Đứng hình liên tục | tối đa 2,5 giây: `freezes_over_2_5s` rỗng | | 77,3% thời lượng ở bản slide cũ | `longest_freeze_s` của `measure_video.py` (`freezedetect`), ảnh ghép `--sheet` |

## 5. Checklist tự soát trước bàn giao

1. Ảnh ghép `--sheet` cho thấy khung 0 có chữ hook, không khung nào trống, không chữ tràn vùng an toàn.
2. Đạt mọi dòng bảng mục 4.
3. Mỗi câu khẳng định có nguồn trong `nguon.md`; tên người, năm, số khớp nguồn.
4. Chữ trên hình đúng dấu tiếng Việt; không U+00B7, không U+2014.
5. Người nghe cả bài thấy 1 giọng, 1 vùng miền từ đầu tới cuối, tên riêng đọc đúng.
6. Nhạc thấp hơn lời 12 tới 17 dB; hiệu ứng âm thanh không lấn lời.
7. Credit gom 1 dòng hoặc không cần, theo `assets-and-licenses.md`.
8. Video có cảnh hoặc người trông thật do AI sinh thì ghi `ai_generated: true` để bên đăng gắn nhãn AI.

## 6. Âm thanh

| Luật | Nguồn |
|---|---|
| SFX (hiệu ứng âm thanh ngắn) vang 1 frame sau hình, cao hơn nền 3 tới 6 dB, xoay vòng 2 tới 3 biến thể | skill `hyperframes`, `references/sound.md` |
| Nhạc dưới giọng khoảng volume 0,14; mỗi file true peak tối đa -1 dBTP | cùng nguồn |
| Khoảng nghỉ có room tone hoặc nhạc, không bao giờ im đen | `side-income/05` ảnh phổ |
| Âm thanh theo nhịp: nhạc 120 BPM (nhịp mỗi phút), file `beats.json`, click khi bấm, whoosh khi chuyển, rồi canh hình theo nhịp | 747ZnEtsRbg t=870-930s |
| Video trên 3 phút đổi lớp nhạc theo mục; nhạc nhường lời bằng `sidechaincompress=threshold=0.05:ratio=2:attack=15:release=350` trước khi đưa vào `#music` | [live 16/12/2026] giảm 6,8 dB dưới lời; aZ4jehTzoQw t=360-480s |
| Bản nháp đầu thường để nhạc quá to; nghe lại và hạ nhạc trước khi duyệt | xbCKxfWlIO0 t=540-560s |
| Mỗi video 1 mức to: chuẩn hoá cả bài về -14 LUFS | `lessons.md` 13/12/2026 |
| SFX lấy từ 1 thư viện đã lọc còn 10 tới 15 tiếng người dùng duyệt; model tự nghĩ SFX thì kém | EYzW3slyG24 t=900-990s |
| Trên talking head, SFX thấp hơn giọng khoảng 20 dB, 1 tiếng mỗi lần minh hoạ vào, 2 tiếng cách nhau tối thiểu 0,35 giây | 72gSlA7W3hc t=540-570s |
| Camera click đúng chỗ cắt, riser ngay trước cú lộ, impact ở cú chốt | DgtZ1GzEyI- t=0-9.9s |
| 1 khoảng gần im khoảng 0,25 giây ngay trước khoảnh khắc lớn | kgycqNmuw30 t=360-450s |
| SFX ngắn hơn 0,4 giây chỉ đo peak; `ebur128` đo LUFS (đơn vị đo độ to) theo khối 400 ms nên ra -70 LUFS với file ngắn | [live 15/12/2026] earshot whoosh 0,39 giây |

- Earshot (repo `Leonxlnx/earshot`, giấy phép open source MIT) sinh SFX bằng code từ 1 câu mô tả, không model, không mạng; lệnh `earshot make "a soft whoosh for a text transition" -o whoosh.wav` ra file `whoosh.wav` stereo 48 kHz trong 2,6 giây [live 15/12/2026]. Cài vào `~/.ai-video-studio/venv` bằng `pip install "earshot @ git+https://github.com/Leonxlnx/earshot"`.

## 7. Học style từ video mẫu

1. Lấy 3 tới 4 video mẫu nhiều view nhất của kênh mẫu [wLCtK0xmvbE t=90-110s].
2. Chạy `measure_video.py --sheet` cho từng video; tách khung mỗi 0,5 giây ở đoạn cần học.
3. Viết style guide: palette, font, độ dài shot, kiểu chuyển cảnh, máy quay, grain, cách chữ vào ra [747ZnEtsRbg t=690-720s].
4. Lấy ngữ pháp của mẫu, không lấy nội dung, logo hay nhân vật: "Take the grammar of the reference, never its content, logos, or characters" [747ZnEtsRbg t=700-720s].
5. Trình bảng nhịp (beat grid) trước khi viết code; làm demo 10 tới 20 giây; tự chấm theo style guide, sửa điểm thấp [747ZnEtsRbg t=790-820s, 1100-1160s].
6. Mỗi luật trong style guide có 1 con số kiểm tra được, như "cứ khoảng 2 giây có thứ mới" hay "0 lần fade trong 125 lần cắt" [kgycqNmuw30 t=390-420s, 780-810s].
7. Muốn tách cảnh tự động thì dùng repo `JuneYaooo/rea-video` (Apache-2.0); nó xuất `VIDEO.md`, timeline mỗi cảnh 1 dòng, khung đầu và cuối, phụ đề từng chữ, 4 track tiếng tách sẵn [7708776306330176788 t=10-88s]. HyperFrames Reverse làm việc tương tự trong gói Pro 25 USD mỗi tháng, kèm file `reverse.md` ghi phần nào giống hệt và phần nào gần đúng [IWqJhESAbKU t=90-120s, 270-330s].
8. Người thật trong video mẫu thì không chép; giữ nguyên footage của mình hoặc dựng lại bằng ảnh có sự đồng ý [IWqJhESAbKU t=420-450s].

## 8. Vòng duyệt để sửa rẻ

Sửa càng muộn càng tốn: sửa sau khi đã có motion và sound mất hàng giờ [EYzW3slyG24 t=90-150s].

| Tầng | Người dùng duyệt gì | Nguồn |
|---|---|---|
| Rough cut | Chỉ timing và khớp môi, trên player trong browser | EYzW3slyG24 t=390-480s |
| Storyboard | Ảnh tĩnh từng beat, làm song song với rough cut; chưa render gì tới khi duyệt cả 2 | EYzW3slyG24 t=360-420s, 530-600s |
| Edit | Mỗi beat render thành 1 clip riêng, sửa beat nào render lại beat đó; 1 subagent không tham gia dựng kiểm tra khung | EYzW3slyG24 t=650-720s |
| Ghi chú | Gắn vào giây trên timeline, gửi cả lô 1 lần; agent không sửa giữa chừng | EYzW3slyG24 t=800-840s; 7714058373255253268 t=69-91s |
| Render cuối | Agent kiểm tra phần cứng rồi chọn cách render, không mặc định CPU | EYzW3slyG24 t=990-1050s |
