# Giải thích nội dung file `.inp` và `.inut`

Khi chạy mô phỏng Abaqus trong dự án này, mỗi bài toán gồm **2 loại file** nằm cùng một thư mục:

- **`.inut` (file lưới — dùng chung, ~11.8 MB):** chứa toàn bộ hình học 3D (điểm, ô lưới và các nhóm vùng). Chỉ sinh **1 lần** cho mỗi case.
- **`.inp` (file kịch bản — ~2 KB mỗi file):** gọi file `.inut` vào, rồi khai báo vật liệu, điều kiện biên, bước đào rãnh, tải áp suất và dữ liệu cần xuất. Mỗi bước mô phỏng có **1 file `.inp` riêng** (ví dụ `ring03_A02.inp`).

```mermaid
flowchart LR
    INUT["data_‹case›.inut<br/>(Lưới 3D + các nhóm)"] -->|"*include"| INP1["ring01_A01.inp"]
    INUT -->|"*include"| INP2["ring02_A01.inp"]
    INUT -->|"*include"| INP3["ring03_A02.inp<br/>(Kịch bản: vật liệu, đào, tải, xuất .dat)"]
```

---

## 1. Trong file `.inut` có gì?

| Phần | Từ khóa trong file | Số lượng / Nội dung | Dùng để làm gì? |
|---|---|---|---|
| **Đầu file** | `*Preprint`, `*Part, name=PART-1` | 8 dòng | Mở đầu định nghĩa khối hình học `PART-1`. |
| **Danh sách nút** | `*Node` | **96.396 nút** (831 nút/mặt × 116 mức `z`) | Tọa độ `(ID, x, y, z)` của mọi đỉnh ô lưới (đơn vị µm). |
| **Danh sách phần tử** | `*Element, type=C3D8R` | **88.550 ô** (770 ô/tầng × 115 tầng) | Mỗi dòng nối 8 nút tạo thành 1 khối hộp 3D (`C3D8R`). 100 tầng trên là vùng màng, 15 tầng dưới là đế. |
| **Nhóm điểm biên** | `*Nset` (`NSET_BOT`, `NSET_SIDE`, `NSET_SYMX`, `NSET_SYMY`) | Các nút ở đáy, thành ngoài và 2 mặt đối xứng `x=0`, `y=0` | Gắn điều kiện biên cố định / đối xứng trong `.inp`. |
| **Nhóm vùng đo** | `ELSET_GAGE080`, `nset_gage080x`, `nset_gage080y` | Các ô & nút trên mặt lõi dọc trục X và Y | Nơi Abaqus đo biến dạng và ghi chuyển vị `U1`, `U2` ra file `.dat`. |
| **Nhóm rãnh từng lớp** | `ELSET_RING01` … `ELSET_RINGNN` | 160 ô vành rãnh của mỗi lớp `k` | Để `.inp` bóc bỏ (remove) khi mô phỏng đào rãnh tới lớp `NN`. |
| **Bề mặt thành rãnh** | `SURF-IN-01`…`NN`, `SURF-OUT-01`…`NN` | Mặt trong (lõi) và mặt ngoài (vỏ) của thành rãnh lớp `k` | Nơi `.inp` đặt tải áp suất `*Dsload`. |
| **Nhóm từng lớp màng & đế** | `ELSET_LAYER01`…`NN`, `ELSET_SUBSTRATE` | 770 ô cho mỗi lớp màng; phần còn lại là đế | Để `.inp` gán vật liệu riêng cho từng lớp, không trùng, không sót ô nào. |

> Xem chi tiết sâu hơn về cách đánh số nút/ô trong [INUT_STRUCTURE.md](INUT_STRUCTURE.md).

---

## 2. Trong file `.inp` có gì?

Một file `.inp` (ví dụ `ring03_A02.inp`: đào rãnh tới lớp 3, đặt tải ở lớp 2) gồm **7 khối chính** từ trên xuống dưới:

### ① Gọi file lưới `.inut`
```text
*Heading
*include, input=data_chk.inut
```
Chèn toàn bộ nút, ô và nhóm từ `.inut` vào `PART-1`.

### ② Gán vật liệu cho từng lớp & phần đế (`*Solid Section`)
```text
*Solid Section, elset=elset_substrate, material=mtl_Si
*Solid Section, elset=elset_layer01, material=mtl_TiN
*Solid Section, elset=elset_layer02, material=mtl_TiN
*Solid Section, elset=elset_layer03, material=mtl_Cu
*End Part
```
Chỉ định mỗi lớp màng (`elset_layer01..NN`) và phần đế (`elset_substrate`) dùng vật liệu nào, rồi đóng phần `PART-1`.

### ③ Lắp ráp (`*Assembly`)
```text
*Assembly, name=Assembly
*Instance, name=PART-1-1, part=PART-1
*End Instance
*End Assembly
```
Đưa `PART-1` vào không gian mô phỏng dưới tên thực thể `PART-1-1` (mọi lệnh bên dưới đều gọi qua `PART-1-1.<tên_nhóm>`).

### ④ Khai báo tính chất vật liệu (`*Material`)
```text
*Material, name=mtl_Cu
*Elastic
120000., 0.34
*Material, name=mtl_Si
*Elastic
165000., 0.22
*Material, name=mtl_TiN
*Elastic
550000., 0.2
```
Khai báo mô-đun đàn hồi `E` (đơn vị **MPa**, tức `E_GPa × 1000`) và hệ số Poisson `ν` cho từng vật liệu được dùng (xếp theo alphabet).

### ⑤ Bước tính toán & Điều kiện biên (`*Step`, `*Boundary`)
```text
*Step, name=Step-1, nlgeom=YES
*Static
1., 1., 1e-05, 1.
*Boundary
PART-1-1.nset_side, PINNED
PART-1-1.nset_bot, ZSYMM
PART-1-1.nset_SymX, XSYMM
PART-1-1.nset_SymY, YSYMM
```
- `*Static`, `nlgeom=YES`: bài toán tĩnh, có xét phi tuyến hình học.
- `PINNED`: ghim cố định thành ngoài (`R_max`).
- `ZSYMM`, `XSYMM`, `YSYMM`: điều kiện đối xứng ở đáy và 2 mặt cắt đối xứng 1/4 mô hình.

### ⑥ Đặt tải áp suất & Đào rãnh (`*Dsload`, `*Model Change`)
```text
*Dsload
PART-1-1.Surf-in-02, P, 1.
*Dsload
PART-1-1.Surf-out-02, P, 1.
*Model Change, remove
PART-1-1.elset_ring01, PART-1-1.elset_ring02, PART-1-1.elset_ring03,
```
- **`*Dsload`**: đặt áp suất đều `P = 1 MPa` lên thành rãnh trong và ngoài của **lớp 02** (`A02`).
- **`*Model Change, remove`**: bóc bỏ các ô vành rãnh từ **lớp 01 đến lớp 03** (`ring03`) để mô phỏng rãnh đã được đào sâu tới lớp 3.

### ⑦ Yêu cầu xuất kết quả (`*NODE PRINT`, `*Output`)
```text
*NODE PRINT,NSET=PART-1-1.nset_gage080x,summary=no,FREQUENCY=1,totals=no
U1,COORD,
*NODE PRINT,NSET=PART-1-1.nset_gage080y,summary=no,FREQUENCY=1,totals=no
U2,COORD,
*Output, field
*Node Output
U,
*Element Output, directions=YES
E,S,
*End Step
```
- **`*NODE PRINT`**: bảo Abaqus ghi bảng chuyển vị `U1`, `U2` và tọa độ `COORD` của các nút mặt lõi dọc trục X, Y vào file **`.dat`** (nguồn dữ liệu cho bước hậu xử lý).
- **`*Output, field`**: ghi chuyển vị (`U`), biến dạng (`E`) và ứng suất (`S`) vào file `.odb` để xem trong Abaqus/CAE.

---

## Tóm tắt 1 câu

> **`.inut`** = *hình dạng 3D và tên các vùng* (nặng, dùng chung) · **`.inp`** = *vật liệu + đào tới đâu + đặt tải ở đâu + xuất kết quả gì* (nhẹ, mỗi bước 1 file).
