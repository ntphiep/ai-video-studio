# Giọng đọc

Script `scripts/make_voice.py` đọc `<project>/script.json`, sinh giọng, cho Whisper nghe lại, rồi ghi `work/voice.wav` và `work/voice.json` có mốc từng dòng và từng từ. Phụ đề và mốc cảnh đều lấy từ `work/voice.json`, nên giọng luôn làm trước hình.

<!-- MUCLUC:BAT-DAU (sinh bang scripts/gen_toc.py, dung sua tay) -->
**Mục lục** (số dòng để đọc thẳng đúng đoạn, không cần nạp cả file)

- 1. Chọn engine, dòng 16
- 2. Các field của `script.json`, dòng 53
- 3. Viết cho máy đọc, dòng 72
- 4. Style cho Gemini, dòng 83
- 5. Cho người xem nghe rõ từ nước ngoài, dòng 123
- 6. Nghe lại để kiểm tra, dòng 137

<!-- MUCLUC:KET-THUC -->
## 1. Chọn engine

| Engine | Khi nào | Điểm mạnh | Điểm yếu | Nguồn |
|---|---|---|---|---|
| `gemini` + `profile`, `per_line` false, giọng Iapetus | Mặc định của kênh từ 15/12/2026 tối: cách làm của video đã đăng `tieng-anh` và `chu-v`, và bắt buộc khi lời Việt có từ nước ngoài | 1 lần gọi `generateContent` cho cả bài: ngữ điệu liền, 1 giọng đọc được cả từ Đức, Anh, Tây Ban Nha theo ghi chú Pronunciation | Cả bài 1 take, sửa 1 câu phải sinh lại cả bài; giọng có thể trôi vùng miền khi lời có địa danh vùng khác | `make_voice.py` hàm `gemini_prompt`, `generate_request` |
| `gemini`, `per_line` true, giọng Iapetus | Lời thuần Việt dài, có địa danh dễ kéo trôi giọng như "Sài Gòn" | Sinh từng câu riêng, chọn take Whisper nghe đúng nhất | Mỗi câu 1 lượt đọc riêng nên ngữ điệu rời, người dùng chê "không tự nhiên" (15/12/2026); mỗi câu `takes` lần gọi; gói Free 10 lần gọi mỗi ngày | `make_voice.py` hàm `gemini_lines` |
| `edge`, `vi-VN-HoaiMyNeural` | Bản nháp, hết hạn mức Gemini | Miễn phí, mỗi dòng 1 lần gọi, sửa 1 dòng chỉ sinh lại dòng đó | Giọng phẳng; dịch vụ hay đóng kết nối, script tự thử lại 4 lần | `make_voice.py` hàm `per_line` |
| `file` | Người dùng tự thu | Giọng người thật | Phải thu sạch, đặt ở `work/voice-raw.wav` | `make_voice.py` docstring |

- Engine `gemini` gọi Gemini 3.8 TTS qua Interactions API, `POST /v1beta/interactions`, model ở `config.py` (`TTS = "gemini-3.8-flash-tts"`) [https://ai.google.dev/gemini-api/docs/speech-generation, đọc 15/12/2026].
- Chữ gửi đi đúng bằng `speak` của dòng (thiếu `speak` thì lấy `say`); chỉ dẫn giọng nằm ở `speech_metadata.style`, không nằm trong chữ, xem mục 4.
- Engine `gemini` không ghi `per_line` thì sinh từng câu; kênh dùng `"per_line": false` kèm `profile`, xem mục 4. Có `profile` mà không đặt `per_line` false thì script in cảnh báo và không gửi `profile`.
- Mỗi câu sinh `takes` take (mặc định 2), Whisper nghe từng take, take khớp `speak` hoặc `say` cao nhất thắng; trước khi so, số và viết tắt ở cả 2 phía đổi ra cách đọc (`spoken_vi.py`), nên Whisper chép "384.400 km" vẫn khớp `speak` "ba trăm tám mươi tư nghìn bốn trăm ki lô mét".
- Mọi take dưới `min_heard` (mặc định 0,8) thì script sinh thêm, tổng tối đa `takes` + `retakes` (mặc định 2 + 2) take mỗi câu.
- Take lưu ở `work/takes/gline-<key>-<n>.wav`, key băm từ model, giọng, style và chữ; sửa 1 câu chỉ sinh lại câu đó, chạy lại không tốn lần gọi nào.
- Kết quả Whisper của từng take lưu ở `work/takes/gline-<key>.heard.json` (engine `edge`: `work/takes/edge-<key>.heard.json`), nên chạy lại không nghe lại take cũ.
- Mọi engine chia câu đều chỉnh mỗi câu về cùng độ to (RMS -20 dB, peak -3 dB) rồi nối bằng `gap`.
- ElevenLabs bị loại cho lời Việt: model `eleven_multilingual_v2` đọc mất dấu, Whisper nghe thành tiếng Tây Ban Nha; gói Free không có giấy phép thương mại [live, ghi chép thử ElevenLabs của người giữ plugin, không kèm repo].
- VieNeu-TTS và Zipformer tiếng Việt là ứng viên chạy local, chưa thử trong plugin [chưa xác minh].

### Đường gọi API

`make_voice.py` và `list_voices.py` chọn đường gọi đầu tiên dùng được, rồi in dòng `gemini transport: ...`.

| Thứ tự | Đường gọi | Điều kiện | Nguồn |
|---|---|---|---|
| 1 | urllib với header `x-goog-api-key` | Có biến `GEMINI_API_KEY` hoặc file `~/.gemini_key` | `make_voice.py` hàm `gemini_transport` |
| 2 | `composio proxy --toolkit gemini`, tức Composio CLI gọi API bằng tài khoản đã nối | Lệnh `composio` có trong PATH và `composio connections list --toolkit gemini` có kết nối `ACTIVE` | cùng hàm, live 15/12/2026 |
| 3 | Không gọi | Không có cả 2 | hàm `gemini_line_takes` |

- Đường 3 ghi mỗi câu thiếu take 1 file `work/takes/gline-<key>.request.json` (đúng body gửi Interactions API) và danh sách `work/takes/gemini-lines.todo.json` (model, giọng, style, chữ, tên file cần lưu) rồi dừng; gửi các body đó ở nơi khác, lưu audio đúng tên trong `save_as`, rồi chạy lại.
- Composio trả lỗi API trong body với exit code 0, ví dụ `{"error": {"code": "too_many_requests", ...}}`; script đọc body và coi đó là lỗi [live 15/12/2026].
- Gói Free của `gemini-3.8-flash-tts` cho 10 lần gọi mỗi ngày; hết hạn mức thì API bảo chờ "13h54m27s" [live 15/12/2026, qua Composio].
- Lỗi 429 bảo chờ quá 120 giây là hạn mức ngày: script dừng ngay, không ngủ, và chuyển sang đường 3 cho câu còn thiếu; lỗi 429 và 5xx ngắn thì thử lại tối đa 3 lần.
- `gemini-3.8-flash-lite-tts` vẫn trả audio khi `gemini-3.8-flash-tts` đã hết hạn mức ngày [live 15/12/2026]; hạn mức của nó là bao nhiêu thì chưa xác minh.
- Báo người dùng số lần gọi trước khi chạy: số câu nhân `takes`, cộng tối đa `retakes` mỗi câu.

## 2. Các field của `script.json`

| Field | Ý nghĩa |
|---|---|
| `engine`, `model`, `language` | Engine, model TTS, mã ngôn ngữ |
| `voice` | Giọng: 1 trong 30 giọng dựng sẵn như `Iapetus`, hoặc id của Extended Voice Library như `vi-vn-tutor-6`, xem mục 4b |
| `profile` | Khối `# AUDIO PROFILE` tới `#### TRANSCRIPT` đặt trước lời, gửi qua `generateContent`; chỉ dùng khi `per_line` false, xem mục 4 |
| `style` | `speech_metadata.style` của mọi câu `gemini` khi không có `profile`; thiếu thì `language` `vi` dùng "calm documentary narrator, standard northern Vietnamese accent of Hanoi" |
| `per_line`, `takes`, `retakes`, `min_heard` | Engine `gemini`: sinh từng câu, số take mỗi câu, số take thêm khi lệch, ngưỡng điểm Whisper |
| `tempo` | Tăng tốc giữ cao độ, ví dụ `1.12`; dòng có `lang` giữ tốc độ gốc |
| `gap` | Khoảng nghỉ sau mỗi dòng, giây |
| `lines[].say` | Chữ hiện ở phụ đề |
| `lines[].speak` | Chữ đưa cho TTS đọc nguyên văn; thiếu thì lấy `say` |
| `lines[].pause`, `lines[].voice` | Nghỉ riêng của dòng; giọng riêng của dòng ở cả `edge` và `gemini` |
| `lines[].lang` | Dòng tiếng nước ngoài: không có phụ đề; Whisper nghe bằng ngôn ngữ đó, không sinh thêm take; ở `gemini` dòng này nhận style người bản xứ thay cho style chung |
| `lines[].style` | Style riêng của 1 dòng `gemini`, thay style chung |
| `lines[].slow_repeat` | Ví dụ `0.75`: sau 0,35 giây nghỉ, phát lại dòng chậm 0,75 lần bằng ffmpeg `atempo`, giữ cao độ |
| `keep_together` | Cặp từ mà nhóm phụ đề không được tách, `captions_hf.py` đọc |

## 3. Viết cho máy đọc

- Field `speak` viết số thành chữ: "1968" thành "một nghìn chín trăm sáu mươi tám"; field `say` giữ "1968" [`assets/templates/short-9x16/script.json`].
- Với `gemini` + `profile`, từ nước ngoài giữ đúng chính tả gốc trong `speak` ("Volkswagen", "wolves") và ghi cách đọc bản xứ ở dòng Pronunciation của `profile`. Không phiên âm ra âm tiết Việt: bản `chu-v-2` ngày 15/12/2026 viết "Phôn cờ", "uôn vờ", "nai vờ" và bị chê "phát âm tệ lắm".
- Chỉ engine `edge` hay giọng không đọc được tiếng nước ngoài mới viết thuật ngữ theo cách đọc, như AWS thành `Ây-Đắp-Bờ-Liu-Ét`; phụ đề vẫn ghi `AWS`.
- Tên chữ cái và âm của tiếng Việt viết bằng chữ Việt: "chữ vê", "vê kép", "ép", "âm phờ".
- Tốc độ đọc của TTS không phải hằng số: cùng 1 kịch bản, cảnh nhiều chữ số đo 172,6 từ mỗi phút, cảnh ít chữ số 225,2 [live 08/09/2026, giọng Charon, đo bằng ffprobe].
- Vì vậy không đặt độ dài cảnh theo số từ; sinh giọng trước, rồi đặt `data-start` của cảnh theo `work/voice.json`.
- Người nói thật đạt 250 tới 295 âm tiết mỗi phút; giọng TTS của plugin đo 232 tới 238; muốn nhanh hơn thì ghi nhịp nhanh trong `style` hoặc tăng `tempo`.
- Script `measure_video.py` đếm âm tiết sau khi đổi số và viết tắt ra cách đọc, nên con số so được với video người làm.

## 4. Style cho Gemini

Kênh dùng `profile` với 1 lần gọi `generateContent` cho cả bài, như video đã đăng `tieng-anh` và `chu-v` ngày 13/12/2026. Ngày 15/12/2026 người dùng so bản `chu-v-2` sinh từng câu qua Interactions API với 4 video trước và chê: "lỗi giọng đọc nhiều đấy, đặc biệt là khi để giọng Việt đọc các từ tiếng nước ngoài", "không giống như 4 video trước đó, không tự nhiên".

```json
{"engine": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Iapetus", "per_line": false, "takes": 1, "tempo": 1.12,
 "profile": "# AUDIO PROFILE: Minh\nA young male narrator from Hanoi ...\n## THE SCENE\n...\n### DIRECTOR'S NOTES\nStyle: ... Northern Vietnamese accent.\nPronunciation: German words in native German: Volkswagen /ˈfɔlksˌvaːɡn̩/ ...; English words in native British English: wolf, wolves ...\n#### TRANSCRIPT\n",
 "lines": [{"say": "...", "speak": "Nhà máy Volkswagen nằm ở Wolfsburg, ..."}]}
```

- Request: `POST /v1beta/models/<model>:generateContent`, `contents[0].parts[0].text` = `profile` + các `speak` nối bằng xuống dòng, `generationConfig.responseModalities` `["AUDIO"]`, `speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName` [`make_voice.py` hàm `generate_request`; cách gọi của phiên Windows ngày 13/12/2026, `side-income/nguon/win-memory/tts-gemini-elevenlabs-composio.md`].
- Audio nằm ở `candidates[0].content.parts[].inlineData`, PCM 16 bit 24 kHz [live 15/12/2026, project `chu-v-2`].
- Bố cục 4 phần không bị đọc thành tiếng [`side-income/script/lam_giong.py` hàm `gemini_prompt`, thử 13/12/2026; Gemini nghe lại bản `chu-v-2` ngày 15/12/2026 trả `instruction_read_aloud` false].
- Dòng Pronunciation kê từng từ nước ngoài kèm IPA, và cặp từ Việt dễ đọc lệch thanh, ví dụ "Vôn" và "Phôn" giữ thanh ngang: take đầu của `chu-v-2` đọc thành "Vốn", "Phốn" và "Volk" giọng Anh; take 2 sau khi ghi rõ thì đúng [Gemini nghe mù, 15/12/2026].
- Kiểm từ nước ngoài bằng cách cho Gemini nghe mù: gửi audio, không gửi kịch bản, bảo chép đúng âm và cho IPA từng từ lạ. Khi gửi kèm kịch bản, Gemini chấm đúng cả những từ sai.

Không có `profile` thì Gemini 3.8 TTS đọc nguyên văn mọi chữ trong `text` và chỉ dẫn đặt ở `speech_metadata.style` [https://ai.google.dev/gemini-api/docs/speech-generation, đọc 15/12/2026].

```json
{"model": "gemini-3.8-flash-tts",
 "input": [{"type": "user_input", "content": [{"type": "text", "text": "Hôm nay ta đi từ Hà Nội vào Sài Gòn.",
   "annotations": [{"type": "speech_metadata", "style": "calm documentary narrator, standard northern Vietnamese accent of Hanoi"}]}]}],
 "response_format": {"type": "audio"},
 "generation_config": {"speech_config": [{"voice": "Iapetus"}]}}
```

- Audio nằm ở `steps[]` có `type` là `model_output`, phần `content[]` có `type` là `audio`, field `data` base64, `mime_type` `audio/wav` (PCM 16 bit, mono, 24 kHz) [live 15/12/2026].
- Style viết ngắn, 1 câu: vai, giọng vùng miền, nhịp; dòng có `lang` tự nhận style "native <tiếng> speaker ... native <tiếng> pronunciation".
- Người dùng chốt cách làm "Gemini Iapetus, lọc từng câu" sáng 15/12/2026; tối cùng ngày người dùng chê bản sinh từng câu là không tự nhiên, nên kênh quay về `profile` 1 lần gọi, và chỉ dùng từng câu khi bài có địa danh dễ kéo trôi giọng.
- Chạy thử 15/12/2026 qua Composio, `gemini-3.8-flash-lite-tts`, 3 câu Việt giọng Iapetus và 1 câu `"Buenos días"` giọng `es-es-podcaster-7` có `slow_repeat` 0,75: Whisper chép đúng từng chữ cả 4 câu, kể cả câu "Hôm nay ta đi từ Hà Nội vào Sài Gòn." [live 15/12/2026, project thử của người giữ plugin].

### 4b. Chọn giọng trong thư viện

- Ngoài 30 giọng dựng sẵn, Extended Voice Library có giọng bản xứ theo ngôn ngữ, lọc bằng `GET /v1beta/voices` với `language_code`, `gender`, `pitch`, `search`, `type`, `page_size` tối đa 1000, `page_token` [doc speech-generation, đọc 15/12/2026].
- `language_code=vi-VN` trả 40 giọng: 16 nam trầm, 13 nữ trung, 5 nữ trầm, 5 nữ cao, 1 trung tính trầm [live 15/12/2026].
- Doc khuyên chọn giọng vùng miền trong thư viện hoặc tạo bằng Voice design, thay vì đổi vùng miền bằng chỉ dẫn.
- `scripts/list_voices.py --lang vi-VN --gender male --pitch low` in bảng id, giới tính, cao độ, ngôn ngữ, persona, mô tả; `--json` in nguyên object.
- `list_voices.py ... --sample "<câu thử>" --limit 3 --out <folder>` sinh mỗi giọng 1 file `<id>.wav`; file đã có thì giữ, không gọi lại; lỗi hạn mức thì dừng.
- Mẫu giọng thư viện sinh 15/12/2026 bằng `list_voices.py --sample` không kèm repo; Gemini chấm qua `agy` là Iapetus giữ giọng Bắc, người dùng chưa nghe [chưa xác minh].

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
- Whisper chỉ chép chữ, không nhận ra giọng Bắc hay Nam, nên sau mỗi lần sinh giọng `make_voice.py` tự chạy `scripts/check_accent.py <dir>`: chấm từng câu Bắc, Trung, Nam; 2 câu lệch liền nhau hoặc 1 câu dài lệch rõ thì thoát mã 1, không dựng hình khi chưa hết lỗi.
- Giọng `gemini-3.8-flash-tts` trôi từ Bắc sang Nam giữa 1 lần gọi, có lần ngay từ giây 24 tới 35, rồi giữ giọng Nam tới hết; 2 lần gọi dài 80 và 100 giây lại không trôi [đo bằng `check_accent.py`, 17/12/2026]. Câu ghi "Hanoi from the first word to the last" trong `profile` không chặn được.
- Cách sửa: gom các câu lệch vào 1 lần gọi ngắn, khoảng 25 giây, cùng `profile`, chấm lại, rồi ghép đè đúng giờ bắt đầu cũ để hình đã dựng không lệch. Mẫu: `sinh_va.py` và hàm `patch` trong `ghep_loi.py` ở project `top-su-that`.
- Gemini nghe mù mà báo "Southern" thì coi là thật và đo lại bằng `check_accent.py`, không hỏi lại tới khi nó đổi ý.
- `make_voice.py <dir> --check-accent` xuất `work/listen/01.wav`, `02.wav` (mỗi câu 1 file, kèm bản chậm) và bảng `work/listen/sheet.md` gồm câu, take, độ dài, giọng, điểm Whisper, cột Accent để trống.
- Người nghe, hoặc `agy` (Antigravity CLI), nghe từng file và ghi ok hay drift; câu drift thì xoá mọi take của câu đó, `work/takes/gline-<key>-*.wav` với key lấy từ cột Take, rồi chạy lại; script sinh take mới cho đúng câu đó, câu khác lấy từ cache.
- Whisper không chứng minh được giọng đúng: nó nghe "code" thành "cốt" cả ở video người thật.
- Gemini được hỏi 4 lần trên cùng một bản thu và chấm từ `archify` lúc đúng lúc sai, 2 trên 4; chỉ tin kết quả lặp lại nhất quán, ca ranh giới để người nghe quyết.
- Audio mono 48 kb/s làm sai số đo peak; đo trên file gốc của bản render [live, ghi chép của người giữ plugin, không kèm repo].
- Người dùng nghe giọng mẫu trước khi dựng cả video.
