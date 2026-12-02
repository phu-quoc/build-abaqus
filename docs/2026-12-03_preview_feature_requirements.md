# Yêu cầu tính năng: Xem trước hình mô phỏng từ file `.inut` và `.inp`

**Nhánh phát triển:** `feat/model-preview`  
**Mục tiêu:** Sau khi bấm **Generate** trên Web UI, người dùng có thể xem ngay hình mô phỏng trực quan của mô hình được dựng trực tiếp từ file `.inut` và `.inp` vừa sinh ra (không cần mở Abaqus/CAE).

---

## 1. Dữ liệu đầu vào (đọc trực tiếp từ file đã sinh)

- **Từ file `.inut`:**
  - Tổng số nút (`*Node`) và tổng số phần tử (`*Element`).
  - Kích thước hình học thực tế: bán kính trong `r_in`, bán kính ngoài rãnh `r_out`, bán kính miền ngoài `r_max`, cao độ `z_top`, `z_zero`, `z_bot`, độ dày lớp `dh`.
- **Từ file `.inp`:**
  - Danh sách lớp màng và vật liệu từng lớp (`*Solid Section`, `*Material` → `E`, `ν`).
  - Các lớp rãnh đã bị đào bỏ (`*Model Change, remove` → `elset_ring01`, `elset_ring02`, ...).
  - Lớp đang chịu tải áp suất (`*Dsload` → `Surf-in-jj`, `Surf-out-jj`, giá trị `P`).

## 2. Yêu cầu hiển thị trên Web UI

Sau khi bấm **Generate files** ở Tab 1:
1. **Bộ chọn file `.inp`:** Dropdown cho phép chuyển qua lại giữa các file `.inp` vừa sinh (ví dụ `ring01_A01.inp`, `ring02_A01.inp`, `ring03_A02.inp`, ...) để quan sát rãnh đào sâu dần và tải di chuyển theo từng lớp.
2. **Hình mặt cắt đứng (Cross-section R–Z):**
   - Hiển thị phần đế (Substrate) và từng lớp màng (Layer 01 → Layer N) tô màu theo vật liệu.
   - Hiển thị vùng rãnh đã bóc bỏ (`*Model Change, remove`) bằng ô rỗng/nét đứt.
   - Hiển thị mũi tên áp suất (`*Dsload`) tác dụng lên thành rãnh trong & ngoài tại đúng lớp đặt tải `jj`.
3. **Hình mặt bằng 1/4 đối xứng (Top-down X–Y):**
   - Hiển thị 3 vùng đồng tâm: Lõi (`0 → r_in`), Rãnh (`r_in → r_out`), Vỏ ngoài (`r_out → r_max`) kèm trục đối xứng `XSYMM`, `YSYMM`.
4. **Chú giải (Legend) & Thông số:**
   - Bảng màu theo vật liệu kèm giá trị `E (GPa)`, `ν`.
   - Tóm tắt: số nút, số phần tử, số lớp bị đào, lớp đang đặt tải.

## 3. Ràng buộc kỹ thuật

- Thuần Python (không cài thêm thư viện ngoài) ở backend; vẽ trực tiếp bằng SVG trên trình duyệt.
- Không làm thay đổi định dạng file `.inut` / `.inp` đã kiểm định.
- Có unit test kiểm tra bộ đọc `.inut`/`.inp` và API `/api/v2/preview`.
