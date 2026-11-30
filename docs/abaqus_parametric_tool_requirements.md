# PROJECT SPECIFICATION: ABAQUS PARAMETRIC INP GENERATOR TOOL

## 1. Mục tiêu dự án (Project Overview)
Xây dựng một bộ công cụ dòng lệnh (CLI Tool) viết bằng **Python**  giúp tự động hóa hoàn toàn quy trình dựng hình, gán vật liệu, chia lưới (meshing), đặt điều kiện biên/tải trọng và xuất ra file đầu vào của Abaqus (`.inp`) từ các thông số đầu vào (Input Parameters), loại bỏ hoàn toàn thao tác thủ công trên giao diện Abaqus/CAE.

---

## 3. Lộ trình triển khai & Yêu cầu chức năng (Phased Implementation)

### Giai đoạn 1: Mở rộng cho mô hình chính (Ring-Core / CS8 Parametric Model)
Mục tiêu: Chuyển đổi logic dựng mô hình phức tạp (từ file `.rpy`/`.jnl` mẫu hoặc dữ liệu CS8) thành tool tự động hóa hoàn toàn theo tham số kích thước (ví dụ: $D_{\text{in}}$, $D_{\text{out}}$, chiều sâu rãnh $h$, kích thước phôi...).

- **Yêu cầu chức năng:**
  1. Tạo script `generate_ringcore.py` và file cấu hình hàng loạt `cs8_batch_inputs.csv`.
  2. **Tham số hóa động (Dynamic Parameterization):**
     - Tự động tính toán lại tọa độ các mặt cắt, đường phân vùng (Datum Planes / Partitions) dựa trên biến đầu vào (ví dụ: $D_{\text{in}} = 1.0, 2.5, \dots$).
     - Tự động điều chỉnh mật độ lưới cục bộ (Local Seeds) tại vùng rãnh (groove) và vùng lõi (core) theo tỷ lệ kích thước mới để đảm bảo chất lượng phần tử (không bị méo lưới khi $D_{\text{in}}$ thay đổi lớn).
  3. **Chế độ chạy hàng loạt (Batch Mode):**
     - Đọc từng dòng trong `cs8_batch_inputs.csv` (mỗi dòng là 1 bộ cấu hình kích thước/vật liệu).
     - Với mỗi dòng, sinh ra 1 file `.inp` đặt tên theo quy tắc: `RingCore_Din_<value>_<case_id>.inp`.
     - Xuất file log (`generation_log.txt`) ghi nhận trạng thái thành công/thất bại và tổng số Node/Element của từng file `.inp` được tạo.
  4. **Tiêu chí nghiệm thu (Acceptance Criteria):**
     - Sinh tự động chính xác các file `.inp` cho toàn bộ 4 bộ dữ liệu mẫu CS8 và các kích thước ngoại suy ($D_{\text{in}} = 1.0$, $D_{\text{in}} = 2.5$).
     - Sai số về số lượng phần tử vùng lõi và kết quả ứng suất/biến dạng khi chạy solver phải khớp với mô hình dựng tay chuẩn trên Abaqus.

---

## 4. Ràng buộc kỹ thuật bắt buộc cho Agent (Coding Constraints)
1. **Không dùng Mask/Index tĩnh:** Khi chọn Face, Edge, Cell trong Abaqus Python API, **BẮT BUỘC** sử dụng `findAt(((x, y, z),))` với tọa độ được tính toán theo công thức tham số, hoặc `getByBoundingBox(...)`. Nghiêm cấm dùng `faces[0]`, `edges[3]` hoặc chuỗi mã hóa `getSequenceFromMask(...)` vì sẽ gây sai lệch vị trí đặt lực/ngàm khi thay đổi $D_{\text{in}}$.
2. **Độc lập thư viện ngoài:** Script chạy trong môi trường Abaqus Python chỉ được sử dụng thư viện chuẩn của Python (`json`, `csv`, `os`, `sys`, `math`) và các module nội bộ của Abaqus (`abaqus`, `abaqusConstants`, `caeModules`). Không import `numpy` hay `pandas` nếu không chắc chắn môi trường Abaqus đã cài đặt.
3. **Xử lý lỗi (Error Handling):** Bọc quá trình sinh từng model trong khối `try...except` để nếu 1 bộ thông số bị lỗi hình học, tool vẫn ghi log lỗi và tiếp tục chạy các bộ thông số tiếp theo trong danh sách.


---

## 6. Hướng dẫn thực thi cho Agent (Agent Execution Instructions)
1. **Bước 1:** Khởi tạo cấu trúc thư mục như Mục 5. Viết hoàn chỉnh code cho **Giai đoạn 1** (`beam_config.json`, `generate_cantilever.py`, và `run_tool.bat`) để người dùng chạy kiểm thử ngay trên máy có cài Abaqus.
2. **Bước 2:** Tạo sẵn khung code (boilerplate) cho **Giai đoạn 2** (`cs8_batch_inputs.csv` mẫu và `generate_ringcore.py` với đầy đủ logic đọc CSV, vòng lặp batch, chọn vùng bằng tọa độ tham số và xuất `.inp`).
3. **Bước 3:** Tạm dừng và yêu cầu người dùng cung cấp file `abaqus.rpy` (hoặc thông số hình học chi tiết của mô hình Ring-core CS8) để điền chính xác các bước dựng hình và phân vùng lưới vào `generate_ringcore.py`.