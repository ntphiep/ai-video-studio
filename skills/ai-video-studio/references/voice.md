# Giọng đọc

Script `scripts/make_voice.py` đọc `<project>/script.json`, sinh giọng, cho Whisper nghe lại, rồi ghi `work/voice.wav` và `work/voice.json` có mốc từng dòng và từng từ. Phụ đề và mốc cảnh đều lấy từ `work/voice.json`, nên giọng luôn làm trước hình.

## 1. Chọn engine

| Engine | Khi nào | Điểm mạnh | Điểm yếu | Nguồn |
|---|---|---|---|---|
| `gemini`, giọng Iapetus | Mặc định của kênh, người dùng chốt 15/12/2026 | Giọng tự nhiên, nghe theo chỉ dẫn bằng lời | Cần key; 1 lần gọi cho cả kịch bản nên có thể trôi vùng miền | `make_voice.py` docstring dòng 14 tới 17 |
| `edge`, `vi-VN-HoaiMyNeural` | Bản nháp, máy không có key | Miễn phí, mỗi dòng 1 lần gọi, sửa 1 dòng chỉ sinh lại dòng đó | Giọng phẳng; dịch vụ hay đóng kết nối, script tự thử lại 4 lần | `make_voice.py` hàm `per_line` |
| `file` | Người dùng tự thu | Giọng người thật | Phải thu sạch, đặt ở `work/voice-raw.wav` | `make_voice.py` docstring |

- Engine `gemini` dùng model ở `config.py` (`TTS = "gemini-3.8-flash-tts"`), key lấy từ biến `GEMINI_API_KEY` hoặc file `~/.gemini_key`.
- Không có key thì script ghi prompt ra `work/takes/gemini-<key>.prompt.txt` rồi dừng; sinh take ở nơi khác (ví dụ Composio) và lưu thành `work/takes/gemini-<key>-1.wav`, `-2.wav`, rồi chạy lại.
- Script chọn take mà Whisper nghe giống chữ nhất (`--takes 2` là mặc định).
- ElevenLabs bị loại cho lời Việt: model `eleven_multilingual_v2` đọc mất dấu, Whisper nghe thành tiếng Tây Ban Nha; gói Free không có giấy phép thương mại [win-memory `tts-gemini-elevenlabs-composio`].
- VieNeu-TTS và Zipformer tiếng Việt là ứng viên chạy local, chưa thử trong plugin [chưa xác minh].

## 2. Các field của `script.json`

| Field | Ý nghĩa |
|---|---|
| `engine`, `voice`, `model`, `language` | Engine, tên giọng, model TTS, mã ngôn ngữ |
| `profile` | Đầu prompt cho Gemini: vai, cảnh, chỉ dẫn đạo diễn, xem mục 4 |
| `tempo` | Tăng tốc giữ cao độ, ví dụ `1.12` |
| `gap` | Khoảng nghỉ sau mỗi dòng ở engine `edge`, giây |
| `lines[].say` | Chữ hiện ở phụ đề |
| `lines[].speak` | Chữ đưa cho TTS đọc |
| `lines[].pause`, `lines[].voice` | Nghỉ riêng của dòng; giọng riêng của dòng ở engine `edge` |
| `lines[].lang` | Đánh dấu dòng tiếng nước ngoài: không chấm Whisper, không có phụ đề, cảnh tự hiện từ đó trên thẻ riêng |
| `keep_together` | Cặp từ mà nhóm phụ đề không được tách, `captions_hf.py` đọc |

## 3. Viết cho máy đọc

- Field `speak` viết số thành chữ: "1968" thành "một nghìn chín trăm sáu mươi tám"; field `say` giữ "1968" [`assets/templates/short-9x16/script.json`].
- Thuật ngữ viết theo cách đọc: AWS thành `Ây-Đắp-Bờ-Liu-Ét`, Vercel thành `Vơ xeo`; phụ đề vẫn ghi `AWS`, `Vercel`.
- Tốc độ đọc của TTS không phải hằng số: cùng 1 kịch bản, cảnh nhiều chữ số đo 172,6 từ mỗi phút, cảnh ít chữ số 225,2 [live 08/09/2026, giọng Charon, đo bằng ffprobe].
- Vì vậy không đặt độ dài cảnh theo số từ; sinh giọng trước, rồi đặt `data-start` của cảnh theo `work/voice.json`.
- Người nói thật đạt 250 tới 295 âm tiết mỗi phút; giọng TTS của plugin đo 232 tới 238; muốn nhanh hơn thì ghi nhịp nhanh trong profile hoặc tăng `tempo`.
- Script `measure_video.py` đếm âm tiết sau khi đổi số và viết tắt ra cách đọc, nên con số so được với video người làm.

## 4. Profile cho Gemini

Gemini TTS không nhận SSML (ngôn ngữ đánh dấu giọng đọc); nó nhận chỉ dẫn bằng lời đặt trước văn bản. Prompt dạng "Say in ...:" làm model đọc luôn câu chỉ dẫn; bố cục 4 phần dưới thì không [`make_voice.py` hàm `gemini_prompt`, thử 13/12/2026].

```text
# AUDIO PROFILE: Minh
A young male narrator from Hanoi who hosts a language-history channel.
## THE SCENE
Recording a vertical video voice-over in a quiet studio. He tells the story to a friend.
### DIRECTOR'S NOTES
Style: curious, playful, confident; brisk pace, short natural pauses. Northern Vietnamese accent from the first line to the last.
Pronunciation: "Vater" in native German as /ˈfaːtɐ/; "very" in native British English.
#### TRANSCRIPT
```

- Profile trên rút từ video `chu-v` ngày 13/12/2026; câu "from the first line to the last" thêm sau lỗi trôi vùng miền, hiệu quả [chưa xác minh].
- Chỉ dẫn nhịp nhanh đẩy tốc độ từ 194,1 lên 231,6 từ mỗi phút, lời ngắn đi 24,6 giây mà không cắt chữ [live, ghi ở plugin bản 1.8.0].
- Chỉ dẫn phát âm tiếng Anh sửa được `archify`, `ponytail`; tên người như `Matt Pocock` vẫn bị Việt hoá.
- Video `chu-v` có profile ghi "Northern Vietnamese accent" mà giọng vẫn chuyển sang giọng Nam từ câu nhắc "Sài Gòn" [`lessons.md` 14/12/2026].
- Người dùng chốt cách làm "Gemini Iapetus, lọc từng câu" ngày 15/12/2026: nghe từng câu, câu lệch vùng miền thì sinh lại câu đó.
- Engine `gemini` của `make_voice.py` hiện gọi 1 lần cho cả kịch bản; sinh riêng từng câu bằng Gemini chưa có trong script.

## 5. Cho người xem nghe rõ từ nước ngoài

Người dùng chê video chữ V vì không nghe ra khác biệt phát âm giữa các nước [`lessons.md` 14/12/2026]. Mỗi ví dụ phát âm làm theo 4 bước dưới.

1. Tìm bản ghi người bản xứ trên Lingua Libre hoặc trang từ ở Wiktionary; đọc giấy phép ở trang file Wikimedia Commons, vì mỗi file một giấy phép.
2. Forvo có nhiều bản ghi nhưng giấy phép cho dùng trong video [chưa xác minh]; dùng khi đã đọc điều khoản.
3. Phát bản ghi gốc 1 lần, rồi phát lại chậm 0,75 lần giữ cao độ: `ffmpeg -i clip.wav -filter:a atempo=0.75 clip-cham.wav`.
4. Trên hình hiện chữ gốc to, kèm phiên âm và nhãn người đọc, ví dụ "người Đức đọc"; giọng Việt dừng khi clip chạy.

- Bản ghi "vua" của người TP.HCM trên Lingua Libre là CC0, tức giấy phép Creative Commons từ bỏ mọi quyền, dài 1,05 giây; Whisper nghe thành "Rùa", nên clip ngắn phải nghe bằng tai [video `chu-v`, 13/12/2026].
- Clip chèn giữa 2 đoạn giọng làm lệch phụ đề phía sau; `captions_hf.py --gap 56.75:1.3` dời mọi phụ đề từ giây 56,75 thêm 1,3 giây.
- Không có bản ghi thật thì dùng giọng TTS bản xứ cho dòng đó (field `voice` riêng ở engine `edge`) và ghi rõ là giọng máy.

## 6. Nghe lại để kiểm tra

- `make_voice.py` in "listen to these lines" cho dòng Whisper nghe dưới 80%; nghe đúng các dòng đó trước.
- Whisper không chứng minh được giọng đúng: nó nghe "code" thành "cốt" cả ở video người thật.
- Gemini được hỏi 4 lần trên cùng một bản thu và chấm từ `archify` lúc đúng lúc sai, 2 trên 4; chỉ tin kết quả lặp lại nhất quán, ca ranh giới để người nghe quyết.
- Audio mono 48 kb/s làm sai số đo peak; đo trên file gốc của bản render [win-memory].
- Người dùng nghe giọng mẫu trước khi dựng cả video.
