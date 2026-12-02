# Yêu cầu tính năng: Mô phỏng 3D tương tác bằng Three.js (Mức 1)

**Nhánh phát triển:** `feat/threejs-3d-preview`  
**Mục tiêu:** Nâng cấp khung xem trước trên Web UI sang hiển thị **3D tương tác bằng Three.js** (giống góc nhìn Abaqus/CAE) dựa trên dữ liệu đã phân tích từ `.inut` và `.inp` (`/api/v2/preview`).

---

## 1. Phạm vi (Mức 1 — Khối hình học 3D đa lớp)

- Dựng mô hình **1/4 đối xứng 3D** gồm:
  1. **Phần đế (Substrate)** bên dưới các lớp màng.
  2. **Từng lớp màng (`Layer 01 → Layer N`)** chia thành 3 vùng đồng tâm: Lõi (`0 → r_in`), Rãnh (`r_in → r_out`), Vỏ ngoài (`r_out → r_max`), tô màu theo vật liệu.
  3. **Khoét rãnh 3D thực tế:** Ẩn khối rãnh của các lớp nằm trong `*Model Change, remove` để quan sát độ sâu rãnh theo từng file `.inp`.
  4. **Mũi tên áp suất 3D (`*Dsload`):** Vẽ các mũi tên lực dọc theo cung 1/4 trên thành rãnh trong (`Surf-in-jj`) và ngoài (`Surf-out-jj`) tại đúng lớp đặt tải `jj`.

## 2. Tương tác người dùng trên Web UI

- **Xoay 360°, phóng to/thu nhỏ, kéo (Pan)** bằng chuột (`OrbitControls`).
- **Chọn bước (`.inp`):** đổi file `.inp` ngay trên khung xem trước để thấy rãnh đào sâu dần và tải di chuyển theo từng lớp.
- **Thanh trượt phóng đại trục Z (`Z-scale`):** phóng đại chiều dày lớp màng để dễ quan sát các lớp mỏng.
- **Bật/tắt Wireframe:** xem khung cạnh 3D tương tự chế độ Mesh.
- **Nút Reset Camera** và chuyển đổi qua lại giữa chế độ **3D (Three.js)** và **2D (SVG)**.

## 3. Ràng buộc kỹ thuật

- Tải Three.js qua CDN (ES Module), không cần bước build Node.js.
- Không thay đổi API `/api/v2/preview` và không ảnh hưởng tới các file `.inut`/`.inp` sinh ra.
- Toàn bộ unit test hiện có vẫn phải đạt 100%.
