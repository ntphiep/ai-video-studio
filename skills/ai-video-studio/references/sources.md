# Nguồn đã học

File `references/sources.md` liệt kê nguồn mà các file reference dựa vào, để kiểm tra lại hay học tiếp. Ghi chép thô nằm trong repo `side-income` trên máy của người dùng, folder `nguon/`; repo đó private, không đi kèm plugin.

## 1. Video đã xem cả khung hình và lời

| Video | Học được gì | Dùng ở |
|---|---|---|
| https://youtu.be/fTuxA5dJKXg Charles Liu, 20 Motion Design Effects | 20 hiệu ứng trong 19 giây, mỗi demo có nhãn công dụng | `craft.md` mục 3 |
| https://youtu.be/xbCKxfWlIO0 Brandon Melville, Claude Code + HyperFrames | HyperFrames làm lớp hoàn thiện; chỉ render overlay rồi ghép FFmpeg; đóng quy trình thành skill | `hyperframes.md`, `type-edit.md` |
| https://youtu.be/747ZnEtsRbg Lukas Margerie, Motion Graphics With Opus 5.5 | Harness quyết 90%; học style từ mẫu; âm thanh theo nhịp; critique loop | `craft.md` mục 6, 7 |
| https://youtu.be/Gh1YHwx-wCU JunOps, Claude dựng thẳng vào CapCut | So transcript với kịch bản; quét khung tìm lỗi; ghi vào project CapCut | `type-edit.md` |
| https://youtu.be/V8gQpY-v8uw Non-tech làm AI, 7 mẹo Remotion | Model theo việc, sửa theo mốc giây, phiên mới khi chat dài | `workflow.md` mục 6 |
| https://youtu.be/TW2d7ed7gYA Học AI, đóng gói skill edit | Cắt thô offline; hỏi khi nghi lặp; tua nhanh đoạn im | `type-edit.md` mục 3 |
| https://youtu.be/wLCtK0xmvbE Ăn Ngủ Cùng AI, 3 ngách | Demo 10 tới 20 giây trước; agent phản biện so với mẫu | `workflow.md`, `craft.md` mục 7 |
| https://youtu.be/j3MSmTLrAeU Phan Đông Giang, 12 skill | 3 kiểu đầu vào: chủ đề, đoạn văn, file audio; trang nguồn ảnh | `workflow.md` |
| https://youtu.be/zSDh-CzC5HU Benpiaz, edit bằng Claude | Cắt video dài, làm intro, xuất ra CapCut để duyệt | `type-edit.md` |

- 9 video trên xem ngày 15/12/2026 bằng skill `watch`, ghi chép ở `side-income/nguon/vong-7/tong-hop.md`, ảnh ghép khung ở `side-income/nguon/vong-7/watch/<id>-20-khung.jpg`.
- Video học ở vòng 3 tới 6 gồm Wu9OznwNPfs, zmnjXAlCPEU, hXyhwFDPG5Q, ijTce5OcCEA, qkdd0D-dljc, ezhxedVFbrs, UDE5eIT2CQk, VFn_p_wfuBM, j7ZrXo_bwBA, P7M1ObSV6Xo, bVlT5eLfcRI; ghi chép ở `side-income/nguon/vong-4/tong-hop.md` và `side-income/nguon/gemini-xem-video/`.
- Short nhóm view cao và thấp dùng cho bảng hook ở `craft.md` mục 1 có danh sách ID ở `side-income/07-hook-va-cau-truc.md`.
- Mã `b01` tới `b49` là lô video học Flow của plugin bản 1.x; bảng tra nằm trong file `references/flow-core.md` đã xoá, xem bằng `git show 1145c0e:skills/ai-video-studio/references/flow-core.md`.

## 2. Doc chính thức

| Doc | Đọc ngày | Dùng ở |
|---|---|---|
| https://github.com/heygen-com/hyperframes, release v0.10.43 và v0.10.44 | 15/12/2026 | `hyperframes.md` |
| Skill `hyperframes` bản 0.10.41: `SKILL.md`, `references/motion.md`, `references/sound.md`, `references/types/vertical.md`, `references/types/explainer.md` | 15/12/2026 | `craft.md`, `hyperframes.md`, `type-explainer-16x9.md` |
| https://support.google.com/flow/answer/16526234, 16352836, 16935718, 16353333 | 08/09/2026 | `type-ai-footage.md` |
| https://ai.google.dev/gemini-api/docs/veo, https://ai.google.dev/gemini-api/docs/omni | 08/09/2026 | `type-ai-footage.md` mục 6 |
| https://support.google.com/youtube/answer/14328491, https://support.google.com/youtube/answer/1311392 | 15/12/2026 | `type-ai-footage.md`, `type-explainer-16x9.md` |
| TikTok Community Guidelines, hiệu lực 24/09/2026; about.fb.com bài 02/12/2026 về nhãn AI | 15/12/2026 | `type-ai-footage.md` mục 1 |
| https://creativecommons.org/licenses/by/4.0/legalcode.en, by-sa 4.0 | 15/12/2026 | `assets-and-licenses.md` mục 3 |
| https://freesound.org/help/faq/ | 15/12/2026 | `assets-and-licenses.md` mục 1 |

## 3. Repo đã kiểm tra

| Repo | Trạng thái 15/12/2026 | Dùng ở |
|---|---|---|
| https://github.com/WyattBlue/auto-editor | 6.432 sao, Unlicense, 31.12.0 ngày 07/12/2026 | `type-edit.md` |
| https://github.com/remotion-dev/skills | 9.370 sao, chưa có file license; cài bằng `npx skills add remotion-dev/skills` | đường Remotion, chưa đưa vào plugin |
| https://github.com/samuelgursky/davinci-resolve-mcp | 4.772 sao, MIT, v7.1.2 ngày 14/12/2026; cài bằng `npx davinci-resolve-mcp setup` | `type-edit.md` mục 5 |

## 4. Số đo và ghi chép thô trong repo `side-income`

| File | Nội dung |
|---|---|
| `04-nghien-cuu-video.md` | 7 lỗi của 3 video kênh Cedric8, tiêu chí trước khi đăng |
| `05-so-sanh-ai-va-nguoi-lam.md` | Bảng số đo video AI so với video người làm; 9 việc cần đổi |
| `06-nghien-cuu-thiet-ke.md` | Quy tắc thiết kế của Kurzgesagt, Vox, Phil Edwards, TED-Ed |
| `07-hook-va-cau-truc.md` | 8 kiểu hook, nhóm view cao và thấp, khung 6 nhịp |
| `08-thiet-ke-video-ss-va-ene.md` | Hệ hình risograph, 7 kỹ thuật chuyển động, thiết kế âm thanh |
| `video/<slug>/ghi-chep.md` | Số đo và lỗi của từng video đã làm: `chu-v`, `ene`, `ss`, `tieng-anh`, `thu-c` |
| `nguon/vong-6/nguon-da-gui.md` | Kiểm kê 19 nguồn người dùng gửi, mục nào đã học |

## 5. Chưa học

| Nguồn | Vì sao đáng xem |
|---|---|
| https://youtu.be/bElNhWuXrvY Skadi, Claude edit trong DaVinci Resolve qua MCP | Cách dùng `davinci-resolve-mcp` thật |
| https://youtu.be/5N1moUCsVhI Matt Loui, Claude sửa project CapCut | Cấu trúc file project CapCut, hiện [chưa xác minh] |
| https://youtu.be/IWqJhESAbKU kênh HyperFrames, Recreate Any Video With Claude | Cách chính chủ dựng lại video mẫu |
| https://youtu.be/y4YupFxhAog Science Based AI, reel hoạt hình bằng HyperFrames | Short hoạt hình |
| 14 Shorts "làm video với Claude" trong ảnh người dùng gửi 12/12/2026 | Chưa tìm ra ID |
| Video motion design 1:54 trong ảnh #15, #17, #18 ngày 12/12/2026 | Chưa rõ nguồn |
