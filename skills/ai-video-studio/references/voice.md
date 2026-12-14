# Giọng đọc

Script `scripts/make_voice.py` đọc `<project>/script.json`, sinh giọng, cho Whisper nghe lại, rồi ghi `work/voice.wav` và `work/voice.json` có mốc từng dòng và từng từ. Phụ đề và mốc cảnh đều lấy từ `work/voice.json`, nên giọng luôn làm trước hình.

## 1. Chọn engine

| Engine | Khi nào | Điểm mạnh | Điểm yếu | Nguồn |
|---|---|---|---|---|
| `gemini`, giọng Iapetus | Mặc định của kênh, người dùng chốt 15/12/2026 | Giọng tự nhiên; mỗi câu 1 lần gọi, chọn take Whisper nghe đúng nhất | Cần key; mỗi câu tốn 2 tới 4 lần gọi | `make_voice.py` hàm `gemini_lines` |
| `edge`, `vi-VN-HoaiMyNeural` | Bản nháp, máy không có key | Miễn phí, mỗi dòng 1 lần gọi, sửa 1 dòng chỉ sinh lại dòng đó | Giọng phẳng; dịch vụ hay đóng kết nối, script tự thử lại 4 lần | `make_voice.py` hàm `per_line` |
| `file` | Người dùng tự thu | Giọng người thật | Phải thu sạch, đặt ở `work/voice-raw.wav` | `make_voice.py` docstring |

- Engine `gemini` dùng model ở `config.py` (`TTS = "gemini-3.8-flash-tts"`), key lấy từ biến `GEMINI_API_KEY` hoặc file `~/.gemini_key`.
- Engine `gemini` mặc định sinh từng câu (`"per_line": true`); đặt `"per_line": false` thì quay về 1 lần gọi cho cả kịch bản, giọng dễ trôi vùng miền.
- Mỗi câu sinh `takes` take (mặc định 2), Whisper nghe từng take, take có điểm khớp `speak` cao nhất thắng.
- Mọi take dưới `min_heard` (mặc định 0,8) thì script sinh thêm, tổng tối đa `takes` + `retakes` (mặc định 2 + 2) take mỗi câu.
- Take lưu ở `work/takes/gline-<key>-<n>.wav`, key băm từ model, giọng và prompt; sửa 1 câu chỉ sinh lại câu đó, chạy lại không tốn lần gọi nào.
- Kết quả Whisper của từng take lưu ở `work/takes/gline-<key>.heard.json`, nên chạy lại không nghe lại take cũ.
- Không có key, hoặc API lỗi, thì script ghi mỗi câu thiếu 1 file `work/takes/gline-<key>.prompt.txt` và danh sách `work/takes/gemini-lines.todo.json` (model, giọng, tên file cần lưu) rồi dừng; sinh take ở nơi khác (ví dụ Composio), lưu đúng tên trong `save_as`, rồi chạy lại.
- Mọi engine chia câu đều chỉnh mỗi câu về cùng độ to (RMS -20 dB, peak -3 dB) rồi nối bằng `gap`.
- ElevenLabs bị loại cho lời Việt: model `eleven_multilingual_v2` đọc mất dấu, Whisper nghe thành tiếng Tây Ban Nha; gói Free không có giấy phép thương mại [win-memory `tts-gemini-elevenlabs-composio`].
- VieNeu-TTS và Zipformer tiếng Việt là ứng viên chạy local, chưa thử trong plugin [chưa xác minh].

## 2. Các field của `script.json`

| Field | Ý nghĩa |
|---|---|
| `engine`, `voice`, `model`, `language` | Engine, tên giọng, model TTS, mã ngôn ngữ |
| `profile` | Đầu prompt cho Gemini, đặt trước mọi câu: vai, giọng vùng miền, chỉ dẫn đạo diễn, xem mục 4 |
| `per_line`, `takes`, `retakes`, `min_heard` | Engine `gemini`: sinh từng câu, số take mỗi câu, số take thêm khi lệch, ngưỡng điểm Whisper |
| `tempo` | Tăng tốc giữ cao độ, ví dụ `1.12`; dòng có `lang` giữ tốc độ gốc |
| `gap` | Khoảng nghỉ sau mỗi dòng, giây |
| `lines[].say` | Chữ hiện ở phụ đề |
| `lines[].speak` | Chữ đưa cho TTS đọc |
| `lines[].pause`, `lines[].voice` | Nghỉ riêng của dòng; giọng riêng của dòng ở cả `edge` và `gemini` |
| `lines[].lang` | Dòng tiếng nước ngoài: không có phụ đề; Whisper nghe bằng ngôn ngữ đó, không sinh thêm take; ở `gemini` dòng này nhận profile người bản xứ thay cho profile chung |
| `lines[].profile` | Đầu prompt riêng của 1 dòng `gemini`, thay profile chung |
| `lines[].slow_repeat` | Ví dụ `0.75`: sau 0,35 giây nghỉ, phát lại dòng chậm 0,75 lần bằng ffmpeg `atempo`, giữ cao độ |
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
- Từ 15/12/2026 engine `gemini` sinh từng câu, cùng giọng và cùng profile trước mỗi câu; câu ngắn ít chỗ để trôi hơn 1 lần gọi dài [suy luận, chưa đo trên Gemini thật].
- Doc Gemini 3.8 TTS ghi model đọc nguyên văn mọi chữ trong text, chỉ dẫn áp cho cả lượt đọc nên để ở `speech_metadata.style` của Interactions API, và khối "Audio Profile", "Director's Notes" dài là nguyên nhân trôi giọng hay gặp nhất [https://ai.google.dev/gemini-api/docs/speech-generation, đọc 15/12/2026].
- Cùng doc khuyên không đổi giọng vùng miền bằng chỉ dẫn, mà chọn giọng vùng miền trong Extended Voice Library (`GET /v1beta/voices`) hoặc tạo giọng bằng Voice design.
- `make_voice.py` vẫn gọi `generateContent` với profile đặt trước chữ; Interactions API và `speech_metadata.style` chưa có trong script, chưa thử live.
- Vì vậy rút profile mẫu trên còn vài dòng (vai, giọng Hà Nội, nhịp) và nghe vài câu đầu trước khi sinh cả bài [suy luận từ doc, chưa đo].

## 5. Cho người xem nghe rõ từ nước ngoài

Người dùng chê video chữ V vì không nghe ra khác biệt phát âm giữa các nước [`lessons.md` 14/12/2026]. Mỗi ví dụ phát âm làm theo 4 bước dưới.

1. Tìm bản ghi người bản xứ trên Lingua Libre hoặc trang từ ở Wiktionary; đọc giấy phép ở trang file Wikimedia Commons, vì mỗi file một giấy phép.
2. Forvo có nhiều bản ghi nhưng giấy phép cho dùng trong video [chưa xác minh]; dùng khi đã đọc điều khoản.
3. Phát bản ghi gốc 1 lần, rồi phát lại chậm 0,75 lần giữ cao độ: `ffmpeg -i clip.wav -filter:a atempo=0.75 clip-cham.wav`; dòng TTS thì ghi `"slow_repeat": 0.75`, script tự nối bản chậm.
4. Trên hình hiện chữ gốc to, kèm phiên âm và nhãn người đọc, ví dụ "người Đức đọc"; giọng Việt dừng khi clip chạy.

- Bản ghi "vua" của người TP.HCM trên Lingua Libre là CC0, tức giấy phép Creative Commons từ bỏ mọi quyền, dài 1,05 giây; Whisper nghe thành "Rùa", nên clip ngắn phải nghe bằng tai [video `chu-v`, 13/12/2026].
- Clip chèn giữa 2 đoạn giọng làm lệch phụ đề phía sau; `captions_hf.py --gap 56.75:1.3` dời mọi phụ đề từ giây 56,75 thêm 1,3 giây.
- Không có bản ghi thật thì dùng giọng TTS bản xứ cho dòng đó: field `lang` và `voice` riêng, ví dụ `{"say": "Vater", "speak": "Vater", "lang": "de", "voice": "Kore", "slow_repeat": 0.75}`; ghi rõ là giọng máy.
- Ở `work/voice.json`, dòng có `slow_repeat` có thêm `slow` với `start`, `end` của bản chậm; `start`, `end` của dòng chỉ phủ bản thường.

## 6. Nghe lại để kiểm tra

- `make_voice.py` in "listen to these lines" cho dòng Whisper nghe dưới 80%; nghe đúng các dòng đó trước.
- Whisper chỉ chép chữ, không nhận ra giọng Bắc hay Nam: giọng Bắc và giọng Nam đọc cùng 1 câu cho ra cùng 1 dòng chữ, nên script không tự phát hiện được trôi vùng miền.
- `make_voice.py <dir> --check-accent` xuất `work/listen/01.wav`, `02.wav` (mỗi câu 1 file, kèm bản chậm) và bảng `work/listen/sheet.md` gồm câu, take, độ dài, giọng, điểm Whisper, cột Accent để trống.
- Người nghe, hoặc `agy` (Antigravity CLI), nghe từng file và ghi ok hay drift; câu drift thì xoá mọi take của câu đó, `work/takes/gline-<key>-*.wav` với key lấy từ cột Take, rồi chạy lại; script sinh take mới cho đúng câu đó, câu khác lấy từ cache.
- Whisper không chứng minh được giọng đúng: nó nghe "code" thành "cốt" cả ở video người thật.
- Gemini được hỏi 4 lần trên cùng một bản thu và chấm từ `archify` lúc đúng lúc sai, 2 trên 4; chỉ tin kết quả lặp lại nhất quán, ca ranh giới để người nghe quyết.
- Audio mono 48 kb/s làm sai số đo peak; đo trên file gốc của bản render [win-memory].
- Người dùng nghe giọng mẫu trước khi dựng cả video.
