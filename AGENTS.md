# Vivuzo Stamp · Phối hợp Claude Desktop và Codex

Đọc [CLAUDE.md](CLAUDE.md) trước khi nhận việc. Tệp đó quy định kiến trúc, quyền hạn, kiểm thử và cách xử lý lỗi của dự án. Giữ các giới hạn đó khi áp dụng quy trình dưới đây.

## Nhận việc
- Giữ BangViec làm bảng theo dõi theo hướng dẫn dự án. Issue GitHub là tùy chọn. Dùng cùng mã việc trong bảng, Issue và PR, tránh tạo việc trùng.
- Kiểm tra PR đang mở và phạm vi đang sửa. Mỗi việc có một bên thực hiện và một bên soát độc lập. Nếu cùng sửa một tệp, thống nhất thứ tự trước khi tiếp tục.
- Tạo nhánh `agent/<mã-việc>` từ main mới nhất. Khi tiếp quản, đọc bàn giao và kiểm tra commit mới nhất trên nhánh hiện có. Giữ nguyên thay đổi của người khác.

## Bàn giao
Cập nhật khi đổi trạng thái hoặc kết thúc phiên. Ghi trong PR phần có thể công khai. Giữ thông tin cá nhân, nhật ký gốc, liên kết nội bộ và bí mật ngoài GitHub.

> Mã việc · trạng thái · bên thực hiện → bên soát  
> Nhánh và commit · phần đã làm · phần còn lại  
> Lệnh đã chạy và kết quả · điều chưa kiểm chứng · bước tiếp theo

Nếu không truy cập được bảng hoặc hồ sơ Project, gửi phần bàn giao trong chat và nêu rõ mục chưa đồng bộ. Việc ghi tên AI trong PR không tự khởi chạy phiên soát.

## Soát chéo
1. Claude thực hiện thì Codex soát và ngược lại. Đọc diff so với main, đối chiếu tiêu chí nghiệm thu và kiểm tra nguy cơ mất dữ liệu.
2. Chạy lại `bash tools/kiem-thu.sh`. Ghi riêng kết quả đạt, lỗi và phần bị chặn. Kiểm tra cả hai lượt thu trên Android trước khi gộp.
3. Nêu commit đã soát, vị trí, tác động và cách kiểm chứng từng lỗi. Khi có commit mới, soát lại phần thay đổi và cập nhật kết luận.
4. Chỉ gộp khi đủ quyền và đáp ứng điều kiện của dự án. Việc soát không cấp quyền phát hành.
