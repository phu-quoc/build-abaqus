# Hướng dẫn sử dụng Web

Web gồm **3 tab** dùng để tạo bộ file đầu vào Abaqus (`.inut`, `.inp`) cho mô hình ring-core đa lớp (Mode A).

```mermaid
flowchart LR
    T1["1. Generate<br/>Tạo 1 mô hình"] --> ZIP["Download .ZIP"]
    T2["2. Read from Image<br/>Đọc từ ảnh (AI)"] --> T1
    T2 --> T3["3. Batch<br/>Tạo nhiều mô hình"]
    T1 --> T3 --> ZIP
```

---

## 1. Tab `Generate` — Tạo 1 mô hình & quản lý vật liệu

1. Nhập **Case ID**, **D_in** (2–5 µm), **D_out** (mặc định tự = `D_in + 2`), **R_max**.
2. Nhập **dh** (độ dày mỗi lớp) và **N** (1–100 lớp) → **t_film** tự tính.
3. Chọn **Substrate material** (đế) và vật liệu từng lớp (`Layer 01` = trên cùng). Muốn gán nhanh cho mọi lớp, dùng **Set all layers**.
4. Chọn **Series scheme**:
   - **Integral** (`ringNN_Ajj.inp`): đủ mọi tổ hợp đào & đặt tải (`N(N+1)/2` file).
   - **Incremental** (`ringNN.inp`): tải luôn ở lớp 1 (`N` file).
5. Bấm **Generate files** → xem trước bên phải → bấm **Download .ZIP** (hoặc bấm **+ Add to Batch** để chạy chung ở Tab 3).

**Thêm / sửa vật liệu (khung Material library bên phải):**
Nhập `Name`, `E (GPa)`, `ν` (0 → <0.5) → bấm **Save material**. Danh sách tự xếp A→Z và cập nhật ngay vào các ô chọn.

---

## 2. Tab `Read from Image (AI)` — Đọc thông số từ ảnh

1. Chọn **AI provider** (Gemini / OpenAI) và nhập **API key**.
2. Chọn ảnh hoặc dán (`Ctrl+V` / `Cmd+V`), có thể thêm ghi chú ở ô **Extra hint**.
3. Bấm **Extract cases from image** → kiểm tra lại số liệu AI đọc được.
4. Bấm **Load first case into form** (sang Tab 1) hoặc **+ Add all to Batch** (sang Tab 3).

---

## 3. Tab `Batch` — Tạo nhiều mô hình cùng lúc

1. Thêm mô hình từ Tab 1 (**+ Add to Batch**) hoặc Tab 2 (**+ Add all to Batch**).
2. Bấm **Edit** để đưa về Tab 1 sửa, **Delete** để xóa, **Reset to examples** để lấy lại 3 mẫu mặc định.
3. Bấm **Generate all cases** → xem log (`SUCCESS` / `FAILED`) → bấm **Download .ZIP**.

---

## Lưu ý nhanh

- **Gói `.ZIP` gồm:** file lưới `.inut`, các file `.inp`, script chạy `run_inp.bat`/`.sh`, và `generation_log.txt`.
- **Không có file `.dat`:** Web chỉ tạo file đầu vào; file `.dat` do Abaqus sinh ra khi bạn chạy trên máy có cài Abaqus.
- **Ghi đè kết quả cũ:** Mỗi lần bấm Generate mới sẽ xóa kết quả cũ trên server — hãy tải `.ZIP` trước khi chạy lần tiếp theo.
- **Báo lỗi `Unknown material`:** Thêm vật liệu đó ở khung **Material library** (Tab 1) rồi chạy lại.
