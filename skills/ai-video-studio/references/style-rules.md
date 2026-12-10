# Luật style của người dùng, tự học qua mỗi lần bị chê

File `references/style-rules.md` giữ những luật về hình thức video mà người dùng đã chốt.
Đọc nó trước khi viết kịch bản JSON hay sửa template `assets/hyperframes/short-9x16.html`.
Cách giữ file luật tự lớn lên sau mỗi lần bị chê lấy từ video https://youtu.be/HzXD4GVqXwM.

## Luật hiện hành

| Số | Luật | Áp vào | Nguồn |
|---|---|---|---|
| 1 | Không "AI slop": không hình minh hoạ chung chung, không câu sáo rỗng | kịch bản, template | người dùng, trước 11/12/2026 |
| 2 | Dùng ảnh thật hoặc logo chính thức thay icon chung, ví dụ screenshot website, repo, logo của hãng | trường `image` trong JSON | người dùng, trước 11/12/2026 |
| 3 | Không dịch thuật ngữ IT sang tiếng Việt: viết `service`, `database`, `deploy` | `title`, `say` | người dùng, trước 11/12/2026 |
| 4 | Ít emoji, mặc định không dùng | `title`, `say` | người dùng, trước 11/12/2026 |
| 5 | Không nền trắng chữ đen nhạt nhẽo; nền tối có màu nhấn như template hiện tại | template | người dùng, trước 11/12/2026 |
| 6 | Chữ tiếng Việt dùng font Be Vietnam Pro; không dùng Caveat cho chữ Việt vì lệch dấu | template | người dùng, trước 11/12/2026 |

## Thêm luật khi người dùng chê

1. Chép nguyên văn lời chê vào cột Nguồn, kèm ngày.
2. Viết luật thành một câu kiểm tra được trên khung hình hoặc trên JSON.
3. Thêm một dòng vào bảng trên, số tiếp theo. Luật mới mâu thuẫn luật cũ thì sửa dòng cũ,
   không để 2 dòng nói ngược nhau.
4. Luật áp vào template thì sửa template ngay trong cùng lượt, rồi render lại và mở khung
   ra xem.
