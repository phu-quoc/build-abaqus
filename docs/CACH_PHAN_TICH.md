# Mình đã dựa vào những gì để viết ra code v2?

Tài liệu này giải thích **từng chi tiết kỹ thuật** (cách tạo lưới, đánh số ô, gán vật liệu, sinh file hàng loạt...) được rút ra từ đâu, bằng ngôn ngữ đơn giản nhất có thể.

---

## Tổng quan: Thông tin bạn đưa → Code mình viết

| Bạn đưa gì | Mình phát hiện / rút ra được gì | Code tương ứng |
|---|---|---|
| Lưới mẫu có sẵn từ v1 (`ref_topology.json.gz`) | Lưới 3D là 1 mặt cắt 2D (770 ô) kéo thẳng lên 100 tầng → chỉ cần **co giãn tọa độ**, không cần vẽ lại lưới | `abaqus_tool/mesher.py` |
| File mẫu 15 lớp của v1 | Mỗi tầng có đúng **770 ô**; đi xuống 1 lớp thì mã số ô **giảm 770** → suy ra được lớp 16, 17, ..., 100 | `abaqus_tool/footer.py` |
| Các script Python cũ (thư mục OneDrive) | Cách đặt tên file (`ring01.inp`, `ring02_A01.inp`), cách đào rãnh từng bước và đặt tải Mode A | `abaqus_tool/series.py`, `abaqus_tool/inp_writer.py` |
| Câu trả lời của bạn về vật liệu | Cần bảng vật liệu tham khảo (E, ν), xếp A→Z, cho tự nhập và sửa được | `abaqus_tool/materials.py` |
| Câu trả lời: *"Tập trung CoeA, bỏ CoeB"* | Chỉ tạo các file mô phỏng Mode A, giữ code gọn | `abaqus_tool/series.py` |
| Thực tế: Mac không có Abaqus | Thêm chế độ chạy thử `--dry-run` để sinh file & kiểm tra lệnh trước khi mang sang Windows | `abaqus_tool/runner.py` |
| Code đọc kết quả `.dat` cũ + xác nhận của bạn | Giữ cách cắt theo số dòng cứng trước, ghi chú lại để cải thiện sau | `abaqus_tool/postprocess/`, `docs/IMPROVEMENTS.md` |
| Yêu cầu xem trước hình mô phỏng sau khi Generate | Đọc ngược trực tiếp tọa độ trong `.inut` + vật liệu/rãnh/tải trong `.inp` → vẽ 2 hình SVG (mặt cắt R–Z & mặt bằng 1/4 X–Y) | `abaqus_tool/preview.py`, `abaqus_tool/static/index.html` |

---

## 1. Cách tạo Mesh (lưới 3D) — `mesher.py`

### Mình nhìn thấy gì trong dữ liệu v1?
File lưới gốc thực chất giống một **tòa nhà 100 tầng có mặt bằng giống hệt nhau**:
- **Mặt bằng (2D):** gồm **770 ô lưới**.
- **Chiều cao (trục Z):** kéo mặt bằng đó lên thành **100 tầng** (phần trên `z ≥ 0` cao `5.0`, phần đế `z < 0` sâu `-30.0`).

### Từ đó suy ra cách tạo lưới mới:
Thay vì viết một bộ vẽ lưới 3D mới từ đầu (rất phức tạp và dễ lỗi), mình dùng kỹ thuật **co giãn theo vùng (morphing)**:

```
Tâm (r = 0) ──[Vùng 1: Lõi]──► r_in ──[Vùng 2: Rãnh]──► r_out ──[Vùng 3: Vỏ ngoài]──► r_max
```

- **Theo mặt ngang (X, Y):** chia thành 3 vòng đồng tâm (lõi trong, rãnh tròn, phần ngoài). Khi bạn đổi `d_in`, `d_out`, `r_max`, các điểm trong từng vòng chỉ việc co giãn tỉ lệ theo bán kính mới.
- **Theo chiều cao (Z):**
  - Phần màng phía trên (`z ≥ 0`): co giãn theo `100 × dh` (độ dày mỗi lớp).
  - Phần đế phía dưới (`z < 0`): co giãn theo chiều sâu đế `z_bot`.

→ **Kết quả:** Hình dạng và số lượng ô luôn chuẩn xác như file gốc, không bao giờ bị méo hay rách lưới.

---

## 2. Cách mở rộng từ 15 lớp lên N lớp (tối đa 100) — `footer.py`

### Câu hỏi đặt ra:
File mẫu cũ chỉ định nghĩa sẵn rãnh và bề mặt cho **15 lớp**. Nếu muốn mô phỏng **20 lớp** hay **50 lớp** thì lấy đâu ra?

### Quy luật mình tìm ra từ file mẫu:
Khi soi mã số các ô (element ID) trong file mẫu, mình thấy:
- Ô bắt đầu của khối 100 tầng là **`2853`**.
- Mỗi tầng có đúng **`770`** ô.
- Ô cuối cùng (tầng trên cùng, lớp 1) là **`79852`**.
- Các lớp màng được đếm **từ trên xuống dưới** (Lớp 1 ở đỉnh).

```
Lớp 1 (trên cùng) : ô 79083 .. 79852
Lớp 2             : ô 78313 .. 79082   (giảm đúng 770)
Lớp 3             : ô 77543 .. 78312   (giảm thêm 770)
...
Lớp k             : dịch chuyển = -(k - 1) × 770
```

### Từ quy luật đó, code làm 2 việc:
1. **Tự động sinh lớp 16 → N:** Lấy danh sách ô của lớp 1 (`ELSET_RING01`, `SURF-IN-01`, `SURF-OUT-01`), trừ đi `(k - 1) × 770` là ra chính xác ô của lớp `k`.
2. **Chia lại phần Màng và phần Đế (`ELSET_SUBSTRATE`):**
   - Mỗi lớp màng `k` có 1 nhóm riêng (`ELSET_LAYER01`, `ELSET_LAYER02`, ...).
   - Nếu `N < 15`: trả các lớp dư về lại phần Đế.
   - Nếu `N > 15`: cắt các lớp từ `16` đến `N` ra khỏi phần Đế để chuyển thành Màng.

→ **Kết quả:** Mọi ô lưới đều thuộc **đúng 1 vùng** (hoặc 1 lớp màng nào đó, hoặc phần đế), không trùng lặp, không bỏ sót ô nào.

---

## 3. Quy tắc sinh hàng loạt file `.inp` — `series.py`

### Dựa vào đâu?
Từ các script Python cũ trong thư mục OneDrive bạn gửi và yêu cầu tập trung vào **Mode A (CoeA)**.

### Hai chế độ sinh file:
1. **Incremental (`ring01.inp`, `ring02.inp`, ...):**
   - Rãnh đào lần lượt xuống lớp `1, 2, ..., N`.
   - Tải luôn đặt ở **lớp 1**.
   - Tổng số file = `N`.
2. **Integral (`ring01_A01.inp`, `ring02_A01.inp`, `ring02_A02.inp`, ...):**
   - Khi rãnh đào tới lớp `NN`, lần lượt đặt tải ở từng lớp `jj` từ `1` đến `NN`.
   - Tổng số file = `N × (N + 1) / 2`.

Mỗi file `.inp` chỉ dùng chung **1 file lưới `.inut`** duy nhất, chỉ thay đổi bước đào rãnh và lớp đặt tải.

---

## 4. Vật liệu (E, ν) — `materials.py`

### Dựa vào đâu?
- Yêu cầu của bạn: có danh sách vật liệu tham khảo, **sắp xếp theo alphabet**, cho phép **tự nhập mới** và **chỉnh sửa giá trị**.
- Yêu cầu của Abaqus: mỗi vật liệu đàn hồi cần 2 thông số:
  - **E (Young's modulus):** độ cứng của vật liệu.
  - **ν (Poisson's ratio):** mức độ phình ngang khi bị ép.

### Cách code tổ chức:
- Lưu một thư viện vật liệu mặc định (xếp A→Z).
- Khi chạy v2, bạn có thể gán **từng vật liệu khác nhau cho từng lớp** (ví dụ lớp 1 là TiN, lớp 2 là Cu, đế là Si) hoặc ghi đè giá trị `E, ν` ngay qua tham số dòng lệnh.

---

## 5. Chạy Abaqus & Đọc kết quả — `runner.py` và `postprocess/`

- **Chạy Abaqus:** Vì máy Mac không cài được Abaqus, mình tách riêng phần chạy lệnh `abaqus job=<tên> int` và thêm cờ `--dry-run`. Bạn có thể tạo toàn bộ file trên Mac, kiểm tra lệnh trước, rồi copy sang máy Windows có Abaqus để chạy.
- **Đọc file `.dat`:** Dựa theo cách cắt theo số dòng cố định trong code cũ (đúng như bạn đồng ý dùng chung ở phiên bản này), và đã ghi rõ vào `docs/IMPROVEMENTS.md` để sau này đổi sang đọc theo từ khóa cho bền hơn.

---

## 6. Xem trước hình mô phỏng từ `.inut` và `.inp` — `preview.py`

### Dựa vào đâu?
File `.inut` và `.inp` vừa sinh đã chứa đầy đủ thông tin hình học và kịch bản tải — không cần chạy Abaqus vẫn dựng lại được hình mô phỏng:
- **Từ `.inut`:** đếm số nút/phần tử, lấy cao độ `z` và tính bán kính `r_in`, `r_out`, `r_max` trực tiếp từ tọa độ các nút thuộc `ELSET_RING01`.
- **Từ `.inp`:** đọc `*Solid Section` & `*Material` (vật liệu từng lớp), `*Model Change, remove` (các lớp rãnh bị đào), và `*Dsload` (lớp đang đặt tải áp suất).

### Cách hiển thị trên Web:
Trình duyệt gọi `GET /api/v2/preview` và hỗ trợ 2 chế độ xem ngay trong Tab 1:
- **3D (Three.js — mặc định):** dựng khối 1/4 hình trụ 3D cho phần đế và từng lớp màng theo vật liệu, khoét rỗng đúng các lớp rãnh đã bóc, vẽ mũi tên áp suất 3D dọc cung rãnh, hỗ trợ xoay/zoom (`OrbitControls`), thanh trượt phóng đại trục `Z-Scale` và bật/tắt `Wireframe`.
- **2D (SVG):** mặt cắt đứng (R–Z) và mặt bằng 1/4 đối xứng (X–Y).
- Có ô chọn từng file `.inp` trong series để xem rãnh đào sâu dần và tải di chuyển giữa các lớp.
