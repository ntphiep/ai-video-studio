# Bài học từ lời chê của người dùng

Mỗi dòng là 1 lời chê thật, chép nguyên văn kèm ngày, và luật rút ra. Luật phải kiểm tra được bằng lệnh, khung hình, hoặc 1 câu hỏi cho người dùng. File này đi theo plugin; lời chê của người dùng nằm ở `~/.ai-video-studio/lessons.md`, đọc cả 2 file trước khi viết kịch bản.

## Cách thêm bài học mới

1. Người dùng chê thì ghi ngay lời nguyên văn và ngày: `add_lesson.py add "<lời>"`, trạng thái chờ duyệt, vào `~/.ai-video-studio/lessons.md`; câu có từ thô thì chép đoạn không thô, đánh dấu chỗ lược bằng `...`.
2. Gom góp ý của cả 1 lượt duyệt rồi mới đề xuất luật, không đề xuất sau từng câu; luật thành 1 câu làm theo được, kèm cách kiểm tra [72gSlA7W3hc t=660-690s], [Dg6Mwjhx8v- t=39-47s].
3. Người dùng đồng ý câu chữ thì `add_lesson.py agree <số> --rule "..." --check "..."`; dòng chờ duyệt chưa phải luật.
4. Luật nên áp cho mọi người dùng thì `add_lesson.py export`, chép dòng vào đúng mục của file này trong repo rồi commit, hoặc mở issue ở https://github.com/ntphiep/ai-video-studio/issues; không sửa file này trong bản cài, vì cập nhật plugin thay cả folder.
5. Luật mới ngược luật cũ thì sửa dòng cũ, không để 2 dòng nói ngược nhau.
6. Luật đụng template trong `assets/templates/` thì báo người giữ template sửa trong cùng lượt, rồi render lại và xem khung.
7. Quy trình giữ file luật tự lớn lên theo mỗi lần bị chê lấy từ video https://youtu.be/HzXD4GVqXwM.

## Hỏi trước, làm sau

| Ngày | Lời nguyên văn | Luật | Kiểm tra |
|---|---|---|---|
| 12/12/2026 | "tôi không thấy bạn hỏi tôi về nhiều quyết đinh??? ví dụ giọng, style, nhạc,.... giờ muốn sửa lại tốn công ra??" | Trước khi viết kịch bản, hỏi bằng `AskUserQuestion` đủ các quyết định sáng tạo ở bước 2 của `workflow.md` | Bàn giao có dòng ghi người dùng đã chọn giọng, style, nhạc |
| 14/12/2026 | "ê, tôi muốn cái "sản xuất video" chung chung trước?? ... còn việc xây dựng thương hiệu, xây dựng các kenh, publish ... lại cái khác." | Plugin này chỉ lo sản xuất video; đăng bài, kênh, thương hiệu để việc khác | Không file nào trong `references/` hướng dẫn đăng bài |
| 14/12/2026 | "ôi thôi chỉ cần nói với tôi là được hay chưa mà? trời ơi" | Người dùng hỏi tình trạng thì câu đầu là được hay chưa, kèm 1 bằng chứng | Câu đầu của câu trả lời |
| 15/12/2026 | "chả biết? này là việc nghiên cứu của bạn mà ??? mà nhất thiết là phải có credit hay sao???" | Câu có đáp án trong doc hay giấy phép thì tự tra rồi chốt, không hỏi lại người dùng | Câu hỏi gửi người dùng chỉ còn quyết định sáng tạo |

## Hình và chuyển động

| Ngày | Lời nguyên văn | Luật | Kiểm tra |
|---|---|---|---|
| trước 11/12/2026 | Luật 1 tới 6 của file `style-rules.md` cũ, người dùng chốt | Không hình minh hoạ chung chung; ảnh thật hoặc logo chính thức; không dịch thuật ngữ IT; mặc định không emoji; không nền trắng chữ đen nhạt; chữ Việt dùng Be Vietnam Pro, không dùng Caveat vì lệch dấu | Xem ảnh ghép `measure_video.py <video> <out> --sheet <sheet.jpg>` |
| 12/12/2026 | "video tệ ... quá nhiều chỗ từ hình ảnh đến âm thanh, trông AI slop vô cùng" | Chạy đủ checklist ở `craft.md` mục 5 trước khi bàn giao, cả hình lẫn tiếng | Bảng số đo trong bàn giao |
| 12/12/2026 | "style UI thì đừng AI slop, design các thứ cho thông minh đẹp lên." | Không dùng mặc định trông như máy sinh: chữ căn giữa trên gradient, thẻ bo góc đổ bóng mờ, icon chung | Đối chiếu ảnh ghép với bảng xấu và tốt ở `craft.md` mục 2 |
| 12/12/2026 | "motion graphic sống động lên" | Mỗi 1,5 tới 2,5 giây có 1 thay đổi hình; máy quay không đứng yên; chuyển cảnh chồng lấn | `measure_video.py`: `freezes_over_2_5s` rỗng |
| 12/12/2026 | "ưu tiên cái "thật" như ảnh thật, bài viết thât, video thật ....." | Nhắc tới thứ gì thì hiện chính thứ đó: website thật chụp bằng `grab_web.py`, ảnh gốc, scan tài liệu | Mỗi khẳng định trên màn hình có nguồn trong `nguon.md` của project |
| 13/12/2026 | "mấy cái đo vừa tốn toke vừa nghèo chuyển động, audio thì không đồng nhất." | Dùng kit chung `assets/kit/kit.js` thay vì viết animation mới mỗi video; cả video 1 mức to -14 LUFS (Loudness Units Full Scale, đơn vị đo độ to theo tai người) | `edit_video.py loudness`; số LUFS trong bàn giao |
| 13/12/2026 | "hạn chế tối đa cái dấu . này, ở mọi chỗ từ hình ảnh, video, text .... .nó AI slop lắm, nó như cái dấu [gạch ngang dài] hồi xưa AI hay dùng ấy" | Cấm dấu chấm giữa U+00B7 và gạch ngang dài U+2014 ở chữ trên hình, phụ đề, mô tả, tên file | `grep -rnP '\x{00B7}\|\x{2014}'` trên project ra rỗng |
| 15/12/2026 | "mà tôi không quan tâm [logo là nhãn hiệu]????? bắt buộc luôn luôn phải có những thứ "thật", tôi không muốn nó chỉ là đống AI gen slop, bắt bụôc phải có những thành phần thật" | Video nhắc thương hiệu, sản phẩm, nơi chốn hay tài liệu nào thì hiện logo chính thức, ảnh thật, scan thật hay bản ghi thật của chính thứ đó; không né logo vì là nhãn hiệu | Mỗi trạm trong kịch bản có ít nhất 1 thành phần thật ghi trong `nguon.md` |
| 15/12/2026 | "motion graphic, transition ..... tôi cần thực sự sáng tạo hơn, cuốn hút bắt mắt" | Trước khi dựng, nghiên cứu chuyển động của video mẫu mới nhất và đưa demo chuyển cảnh cho người dùng duyệt | Bàn giao có link demo người dùng đã duyệt |
| 15/12/2026 | "không, kiểu khác đi, sáng tạo lên?? giữ style thôi chứ? sao cái nào cũng cái kiểu này trông vô cùng thiếu sáng tạo. chỉ giữ cái style thôi chứ, còn lại phải linh hoạt sáng tạo lên" (chê bộ 4 bìa đúc 1 khuôn) | Giữ chung style (màu, font, chất liệu) cho cả kênh, nhưng mỗi video và mỗi bìa có bố cục và ý hình riêng; chữ hook trên bìa đọc được ở cỡ icon | Đặt ảnh ghép khung hoặc bìa của 2 video cạnh nhau: bố cục không trùng |

## Nội dung và sự thật

| Ngày | Lời nguyên văn | Luật | Kiểm tra |
|---|---|---|---|
| 11/12/2026 | "cứ phải đọc và nghiên cứ so sánh thử nghiệm đối chiếu kỹ lại moih thứ đã" | Trước khi dựng loại video mới, đo 3 video mẫu cùng loại bằng `measure_video.py` rồi so số với bản của mình | File số đo của mẫu nằm trong project |
| 12/12/2026 | "thấy các cái video AI mà bạn và tôi thử làm nó có ... slop, khác với người thường tự làm nhiều không???" | So bản dựng với video người làm theo bảng số đo ở `craft.md` mục 4 | Bảng so sánh trong bàn giao |
| 13/12/2026 | "tránh mọi sai lầm cơ bản, ví dụ [ảnh 31: câu sai về quốc tịch Alexandre de Rhodes; ảnh 32: xoá nhầm connection ElevenLabs] như này là tệ lắm." | Mỗi câu khẳng định trong kịch bản có nguồn kèm URL; không xoá connection, file hay tài khoản khi chưa hỏi | `nguon.md` có 1 dòng nguồn cho mỗi câu khẳng định |
| 14/12/2026 | "tôi cũng không thấy rõ các sự khác nhau trong cách phát âm chữ v giữa các ngôn ngữ?" | Video về phát âm phải cho nghe bản ghi người bản xứ, lặp lại chậm, kèm chữ phiên âm trên hình | `voice.md` mục 5 |

## Giọng và âm thanh

| Ngày | Lời nguyên văn | Luật | Kiểm tra |
|---|---|---|---|
| 14/12/2026, lặp lại 17/12/2026 | "lúc đàu thì giọng miền bắc, nhưng từ chỗ "sài gòn" rồi về sau lại giọng miền nam hẳn??"; "lại bị lỗi audi rồi? lúc giọng nam lúc giọng bắc??? trời ơi không biết rút kinh nhiệm à" | Lời nhắc và tai nghe của Gemini không đủ: đo vùng miền từng câu bằng `check_accent.py` ngay sau khi sinh giọng, sửa hết câu lệch rồi mới dựng hình | `check_accent.py <dir>` in "accent OK" |
| 15/12/2026 | Người dùng chốt giọng kênh "Gemini Iapetus, lọc từng câu" | Giọng mặc định Gemini Iapetus; câu nào Whisper nghe dưới 80% thì sinh lại câu đó | Dòng "listen to these lines" của `make_voice.py` rỗng |
| 15/12/2026 | "lỗi giọng đọc nhiều đấy, đặc biệt là khi để giọng Việt đọc các từ tiếng nước ngoài???? nhiều chỗ phát âm tệ lắm, mà giọngtôi thấy cũng không giống như 4 video trước đó, không tụ nhiên" | Giọng kênh là `profile` + 1 lần gọi `generateContent` như video `tieng-anh`; từ nước ngoài giữ chính tả gốc, cách đọc bản xứ ghi ở dòng Pronunciation; không phiên âm ra âm tiết Việt; không đổi cách sinh giọng của kênh khi chưa so với video đã đăng | Gemini nghe mù (không kèm kịch bản) chép đúng từng từ nước ngoài và trả `phonology` đúng tiếng |

## Mô tả, credit và tài liệu

CC0 là giấy phép Creative Commons từ bỏ mọi quyền; CC BY là giấy phép Creative Commons bắt buộc ghi tên tác giả.

| Ngày | Lời nguyên văn | Luật | Kiểm tra |
|---|---|---|---|
| 15/12/2026 | "không hiểu sao lại cứ thêm cái cục [khối credit ảnh, nhạc, Wikipedia, giọng AI] trông ... quá??" | Ưu tiên nguồn public domain và CC0 để khỏi phải credit; nguồn CC BY thì 1 dòng credit ngắn nhất hợp lệ | `assets-and-licenses.md` mục 3 |
| 15/12/2026 | "đừng có đăng ... đừng có AI slop nhé, chứ như này [1 đoạn credit dài dính liền, rồi 5 hashtag] là tôi cũng đến chịu" | Không dán khối credit dài; credit gom thành 1 dòng trong `ban-giao.json` | Đếm dòng credit trong bàn giao |
| 15/12/2026 | "nó rất rác, luôn luôn đẻ thêm nhưng không bao giờ thấy chủ động dọn dẹp tinh gọn cô đọng?" | Sửa file có sẵn thay vì thêm file; reference tối đa 150 dòng, dùng bảng và bullet, kèm ảnh khi ảnh rõ hơn chữ | `wc -l references/*.md` |

## Token và cách làm việc

| Ngày | Lời nguyên văn | Luật | Kiểm tra |
|---|---|---|---|
| 10/12/2026 | "trước đay tôi cũng có 1 skill/plugin làm video với claude qua google flow ... nhưng nó tôn token claude quá" | Xem ảnh ghép 1 tấm thay vì đọc từng khung; dùng script cho việc lặp lại; làm demo 10 tới 20 giây trước bản dài | `workflow.md` mục 4 |
| 12/12/2026 | "cả việc tốn token, promtp, review đối chiếu. mọi mặt mọi khía cạnh luôn ấy???" | Ghi lời sửa theo mốc giây cụ thể; mở phiên mới khi xong 1 video | Lời sửa trong bàn giao có mốc giây |
| 15/12/2026 | "việc nghiên cứu (sản xuất video, xây dụng thương hiệu .... là vô cùng vô cùng quan trọng. cần tham khảo, xem thật nhiều các hướng dẫn (ưu tiên mới nhất) trên nhiều các nền tảng treding (youutbe tiktok insta....) . thử nghiệm thoải mái" | Mỗi vòng cập nhật plugin xem tutorial mới nhất trên YouTube, TikTok và Instagram cả khung hình lẫn lời, và thử thật ít nhất 2 tool open source, ghi `[live]` kèm lệnh | `sources.md` có video của 3 nền tảng; tổng hợp của vòng có bảng thử tool |
