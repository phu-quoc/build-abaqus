# Đặc Tả Yêu Cầu Cập Nhật & Nâng Cấp Phần Mềm Tự Động Hóa Mô Phỏng

**Phiên bản:** v2.0 (Nâng cấp đa lớp & Đa chế độ bài toán)  
**Đối tượng áp dụng:** Công cụ sinh file đầu vào (`.inp`), điều khiển chạy Abaqus hàng loạt và hậu xử lý dữ liệu (`.dat`) cho bài toán đo ứng suất dư (Ring-core / Hole-drilling).

---

## 1. Nâng Cấp Mô Hình Hình Học & Cấu Trúc Đa Lớp (Multi-layer)

### 1.1. Tùy biến số lượng lớp và chiều dày màng
* **Chuyển đổi từ đơn lớp sang đa lớp:** Cho phép người dùng khai báo và kiểm soát linh hoạt tổng số lớp vật liệu ($N$) thay vì cố định 1 lớp như phiên bản hiện tại (ví dụ: chia mô hình thành $20$ lớp).
* **Biến thiên chiều dày màng ($t_{\text{film}}$):** Bỏ giá trị cố định $0.25\text{ }\mu\text{m}$; hỗ trợ dải chiều dày tổng cộng từ $100\text{ nm}$ đến $1000\text{ nm}$ ($1\text{ }\mu\text{m}$), với chiều dày mỗi lớp con mặc định khoảng $50\text{ nm}$ (hoặc tùy chỉnh theo bước cắt).

### 1.2. Quản lý vật liệu đa dạng theo từng lớp
* **Thư viện vật liệu mở rộng:** Bổ sung khả năng khai báo nhiều loại vật liệu khác nhau trong cùng một mô hình (không giới hạn ở Titanium).
* **Gán vật liệu độc lập cho từng lớp:** Cho phép cấu hình xen kẽ hoặc tùy chọn vật liệu riêng biệt cho từng lớp theo thứ tự chiều sâu (ví dụ: lớp cứng $T_H$ và lớp mềm $T_{\text{soft}}$).

### 1.3. Tham số hình học vùng lõi và rãnh cắt
* **Đường kính trong ($D_{\text{in}}$):** Hỗ trợ biến thiên linh hoạt trong dải từ $2\text{ }\mu\text{m}$ đến $5\text{ }\mu\text{m}$ (chưa yêu cầu mở rộng xuống kích thước $1\text{ }\mu\text{m}$ ở giai đoạn này).
* **Đường kính ngoài ($D_{\text{out}}$):** Thiết lập tính toán tự động theo công thức $D_{\text{out}} = D_{\text{in}} + 2\text{ }\mu\text{m}$ (có thể mở rộng cấu hình $+4\text{ }\mu\text{m}$ ở các phiên bản sau).

---

## 2. Chuyển Đổi & Cấu Hình Chế Độ Bài Toán (Problem Modes)

Phần mềm cần bổ sung bộ chọn chế độ bài toán để tự động thiết lập điều kiện tải trọng, điều kiện biên và quy tắc đặt tên file đầu ra:

### 2.1. Chế độ A (`Mode A` — Tính hệ số $A$)
* **Đặc điểm tải trọng:** Áp dụng phân bố ứng suất/tải trọng **đều hướng tâm** quanh chu vi lõi, phương tác dụng vuông góc và đồng nhất trên bề mặt chịu tải.
* **Mục tiêu:** Trích xuất dữ liệu biến dạng để tính toán hệ số hiệu chỉnh $A$.

### 2.2. Chế độ B (`Mode B` — Tính hệ số $B$)
* **Đặc điểm tải trọng:** Áp dụng phân bố lực/ứng suất biến thiên theo góc phương vị (theo quy luật hàm $\cos(2\phi)$), có thành phần lực trượt tiếp tuyến trên mặt phẳng và đảo dấu/chiều tác dụng theo từng cung phần tư.
* **Mục tiêu:** Trích xuất dữ liệu biến dạng để tính toán hệ số hiệu chỉnh $B$.

### 2.3. Tùy chọn trạng thái ứng suất & đặc tính vật liệu
* **Phân bố ứng suất:** Hỗ trợ chuyển đổi giữa bài toán ứng suất đồng đều (**Uniform**) và ứng suất biến thiên theo chiều sâu (**Non-uniform**).
* **Mô hình vật liệu:** Cho phép cấu hình giữa vật liệu đẳng hướng (**Isotropic**) và dị hướng (**Anisotropic**), đồng thời dự phòng mở rộng cho trường hợp có xét hiệu ứng chảy dẻo (**Plasticity**).

---

## 3. Tự Động Hóa Sinh File & Chạy Mô Phỏng Hàng Loạt

### 3.1. Tự động chia bước bóc tách vật liệu (Step Removal)
* Dựa trên tổng chiều dày màng và chiều dày mỗi lớp cắt, hệ thống tự động tính tổng số bước mô phỏng (ví dụ: màng dày $250\text{ nm}$, bước cắt $50\text{ nm}$ $\rightarrow$ tự động sinh $5$ file tương ứng hậu tố `_01` đến `_05`).
* Trong mỗi file `.inp`, tự động cập nhật từ khóa `*Model Change, type=element, remove` để loại bỏ đúng số lớp phần tử tương ứng với độ sâu rãnh cắt của bước đó (ví dụ: file `02` loại bỏ $2$ lớp trên cùng, file `05` loại bỏ $5$ lớp).

### 3.2. Tự động kích hoạt chạy Abaqus (Batch Execution)
* Tích hợp script điều khiển tự động quét thư mục làm việc theo mẫu tên file (ví dụ: nhóm file thuộc `Mode A` như `..._05_A.inp`) và tuần tự gửi lệnh chạy Abaqus mà không cần thao tác thủ công từng file.

---

## 4. Hậu Xử Lý & Trích Xuất Dữ Liệu Đầu Ra (Post-Processing)

### 4.1. Làm sạch file kết quả `.dat`
* Tự động đọc các file `.dat` dung lượng lớn sau khi mô phỏng hoàn tất, cắt bỏ toàn bộ phần thông tin tiêu đề/nhật ký thừa từ đầu file đến mốc từ khóa dữ liệu mục tiêu, giữ lại duy nhất bảng giá trị nút.

### 4.2. Lọc và sắp xếp tọa độ bề mặt lõi
* Trích xuất tọa độ mặt phẳng $(x, y)$ (loại bỏ thành phần trục $z$) của các nút nằm trên bề mặt vùng lõi dọc theo hai trục đối xứng ($x = 0$ và $y = 0$).
* Tự động sắp xếp lại thứ tự các nút theo tọa độ tăng dần để đồng bộ định dạng đầu vào cho bước tính toán hệ số hoặc huấn luyện mô hình AI / Neural Network phía sau.

---

## 5. Lộ Trình Triển Khai

| Giai đoạn | Hạng mục công việc | Mức độ ưu tiên |
| :--- | :--- | :---: |
| **Giai đoạn 1** | Hoàn thiện sinh mô hình đa lớp, tự động remove từng bước, chạy batch Abaqus và lọc dữ liệu `.dat` cho **Chế độ A (`Mode A`)**. | **Cao (Làm trước)** |
| **Giai đoạn 2** | Bổ sung thiết lập tải trọng phức tạp, hàm phân bố góc và luồng xuất dữ liệu cho **Chế độ B (`Mode B`)**. | Trung bình |
| **Giai đoạn 3** | Chuẩn hóa định dạng dữ liệu đầu ra để kết nối trực tiếp với mô hình học máy / Neural Network dự đoán hệ số và ứng suất dư. | Mở rộng |