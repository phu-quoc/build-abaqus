# Cấu trúc file `.inut` (file lưới) và lý do từng phần

> Số liệu dưới đây lấy từ file thật do tool sinh ra (`data_<case>.inut`, ví dụ 3 lớp, D_in = 2 µm), không phải ước đoán.

## 1. `.inut` là gì, vì sao tách khỏi `.inp`?

`.inut` là **bản vẽ lưới 3D** (điểm, ô, nhóm). `.inp` là **kịch bản mô phỏng** (vật liệu, tải, bước đào). `.inp` gọi `.inut` bằng dòng `*include, input=data_<case>.inut`.

```mermaid
flowchart LR
    M["data_‹case›.inut<br/>~11.8 MB, ~196 000 dòng<br/>sinh 1 lần"] --> A["ring01_A01.inp"]
    M --> B["ring02_A01.inp"]
    M --> C["ring02_A02.inp"]
    M --> D["... ringNN_Ajj.inp<br/>~2 KB mỗi file"]
```

**Lý do:** với N lớp, integral cần `N×(N+1)/2` file `.inp` (N = 5 → 15 file; N = 20 → 210 file). Lưới giống hệt nhau trong mọi job, chỉ khác bước đào và lớp đặt tải. Tách ra thì lưới nặng chỉ lưu **một** lần, mỗi `.inp` chỉ ~2 KB.

## 2. Bố cục tổng thể của file

```mermaid
flowchart TD
    H["① Đầu file (8 dòng)<br/>Job name, *Part, *Node"] --> N["② *Node<br/>96 396 điểm"]
    N --> E["③ *Element, type=C3D8R<br/>88 550 ô"]
    E --> S["④ Nhóm ô cố định<br/>ELSET_025 / 050 / 075 / SUB"]
    S --> B["⑤ Nhóm điểm biên<br/>NSET_BOT / SIDE / SYMX / SYMY"]
    B --> G["⑥ Vùng đo (gage)<br/>ELSET_GAGE080/060/070, nset_gage080x/y"]
    G --> R["⑦ Từng lớp: RING, SURF-IN, SURF-OUT, Surface"]
    R --> L["⑧ Phần của v2<br/>ELSET_LAYERkk, ELSET_SUBSTRATE"]
```

| # | Phần | Số lượng | Dòng (ví dụ) |
|---|---|---|---|
| ① | Header, `*Part, name=PART-1` | 8 dòng | 1–8 |
| ② | `*Node` | 831 điểm × 116 mức z = **96 396** | 9–96 404 |
| ③ | `*Element, type=C3D8R` | 770 ô × 115 tầng = **88 550** | 96 406–184 955 |
| ④–⑧ | Nhóm (Elset / Nset / Surface) | ~11 400 dòng | 184 956–196 406 |

## 3. Hình học: lưới được xếp thế nào

```
 z = 5.00 ┌──────────────────────────┐  ← lớp film 1 (trên cùng)  ô 79083–79852
          │ lớp 2                    │                             ô 78313–79082
          │ ...                      │      100 tầng, mỗi tầng dh = 0.05 µm
 z = 0.00 ├──────────────────────────┤  ← tầng 1 của khối 100 tầng ô 2853–3622
          │ 15 tầng đế (lưới thưa dần)│                            ô 79853–91402
 z = -30  └──────────────────────────┘  ← đáy (NSET_BOT)
```

- Mỗi tầng có **cùng một mặt cắt 2D (770 ô)** → ID ô tầng k = ID tầng 1 − 770·(k−1). Quy luật này cho phép suy ra tập hợp của lớp 16…100 từ 15 lớp mẫu.
- Mô hình là **1/4 đối xứng** (nên có nhóm SYMX, SYMY).
- Ô là **C3D8R** (khối 8 nút, tích phân giảm), giống file tham chiếu của v1.
- Khi đổi `D_in`, `D_out`, `R_max`, `dh`: **chỉ tọa độ nút đổi** (co giãn theo vùng), còn ID điểm/ô và danh sách nhóm giữ nguyên. Vì vậy mọi nhóm bên dưới luôn còn đúng.

## 4. Từng nhóm có gì và để làm gì

### ② `*Node` — các điểm
`ID, x, y, z`. ID **không liên tục** (giữ nguyên từ file tham chiếu để các nhóm bên dưới trỏ đúng).

### ③ `*Element` — các ô
`ID ô, 8 ID điểm`. Là phần chiếm nhiều dòng nhất.

### ④ Nhóm ô nền

| Nhóm | Nội dung | Vì sao có |
|---|---|---|
| `ELSET_025` | 5 lớp trên cùng (ô 76003–79852, 3 850 ô) | khối màng dày 0.25 µm của v1 |
| `ELSET_050` | 5 lớp kế (72153–76002) | khối 0.50 µm của v1 |
| `ELSET_075` | 5 lớp kế (68303–72152) | khối 0.75 µm của v1 |
| `ELSET_SUB` | 77 000 ô: lớp 16→100 + 15 tầng đế | phần luôn là đế trong v1 |

Giữ lại để **v1 vẫn chạy đúng** và làm gốc để v2 tính lại phần đế.

### ⑤ Nhóm điểm biên (điều kiện biên)

| Nhóm | Số điểm | Dùng cho (thấy trong `.inp`) |
|---|---|---|
| `NSET_BOT` | 831 (z = −30) | `ZSYMM` (đáy) |
| `NSET_SIDE` | 1 972 (mặt ngoài R_max) | `PINNED` (ghim) |
| `NSET_SYMX` | 6 148 | `XSYMM` (mặt đối xứng x = 0) |
| `NSET_SYMY` | 6 148 | `YSYMM` (mặt đối xứng y = 0) |

### ⑥ Vùng đo (gage)

| Nhóm | Nội dung | Dùng cho |
|---|---|---|
| `ELSET_GAGE080` | ô 79627–79852 (lớp trên cùng) | trích biến dạng tổng (`post --strain`) |
| `ELSET_GAGE060`, `ELSET_GAGE070` | vùng đo con | giữ từ tham chiếu |
| `nset_gage080x`, `nset_gage080y` | 234 điểm mặt lõi dọc trục x và y | `*NODE PRINT` ghi chuyển vị `U1`, `U2` + tọa độ vào file `.dat` |

`nset_gage080x/y` chính là nguồn của dữ liệu `.dat` mà bước hậu xử lý cần (mục 4.2 của yêu cầu: điểm mặt lõi dọc x = 0 và y = 0).

> Ghi chú: ý nghĩa chính xác của các số 080/060/070 là tên kế thừa từ file tham chiếu. Mình dùng đúng theo công dụng đã kiểm chứng trong code (GAGE080 để lấy biến dạng, gage080x/y để in chuyển vị), không suy diễn thêm.

### ⑦ Nhóm theo từng lớp rãnh (có 15 bộ mẫu, v2 tự thêm tới lớp N)

| Nhóm | Ví dụ lớp 1 | Vai trò |
|---|---|---|
| `ELSET_RINGkk` | 160 ô vành rãnh của lớp k | `*Model Change, remove`: bóc đúng các ô này = "đào" rãnh. Ví dụ `ring03_A02.inp` bóc `ring01, ring02, ring03` |
| `_SURF-IN-kk_S4` → `SURF-IN-kk` | 16 ô, mặt S4 (thành rãnh phía trong) | nơi đặt áp suất `P` |
| `_SURF-OUT-kk_S6` → `SURF-OUT-kk` | 16 ô, mặt S6 (thành rãnh phía ngoài) | nơi đặt áp suất `P` |

`*Surface` chỉ là tên chính thức để `*Dsload` gọi: `Surf-in-jj` / `Surf-out-jj` với `jj` = **lớp đặt tải**.

Với N > 15, v2 sinh thêm RING/SURF cho lớp 16…N bằng cách trừ `770·(k−1)` vào ID của lớp 1.

### ⑧ Phần riêng của v2 (đa lớp)

| Nhóm | Nội dung | Vì sao có |
|---|---|---|
| `ELSET_LAYER01 … ELSET_LAYERNN` | toàn bộ 770 ô của từng lớp màng | để `.inp` gán **vật liệu riêng cho từng lớp** bằng `*Solid Section` |
| `ELSET_SUBSTRATE` | `ELSET_SUB` + các lớp ≤ 15 không thuộc màng (hoặc trừ các lớp 16…N thuộc màng) | để đế luôn phủ **đúng phần còn lại**, không trùng, không sót |

Ví dụ N = 3: `ELSET_SUBSTRATE` = 77 000 + 12×770 = **86 240** ô; mỗi ô thuộc đúng một nhóm (đã có test `partition_elements_exactly_once`).

## 5. Một ô đi qua `.inp` như thế nào

```mermaid
flowchart LR
    L["ELSET_LAYER02<br/>(.inut)"] --> S["*Solid Section<br/>elset_layer02, material=mtl_TiN<br/>(.inp)"]
    S --> MT["*Material mtl_TiN: E, ν<br/>(thư viện vật liệu)"]
    R["ELSET_RING01..03"] --> MC["*Model Change, remove<br/>(bước đào)"]
    SI["Surf-in-jj / Surf-out-jj"] --> DS["*Dsload ... P<br/>(lớp đặt tải)"]
    G["nset_gage080x/y"] --> NP["*NODE PRINT U1,U2,COORD"]
    NP --> DAT[("file .dat do Abaqus ghi")]
```

## 6. Vì sao file trông "cứng" như vậy?

- **Định dạng y hệt file tham chiếu** (xuống dòng CRLF, dạng số, cách ngắt dòng 16 ID): có test so sánh khớp 100% với `data_test.inut` ở hình học chuẩn, nên dễ chứng minh tool không làm hỏng lưới gốc.
- **Không tự vẽ lưới mới**: mô hình đang dùng topology tham chiếu rồi co giãn, nên chất lượng ô khi D_in lệch xa chuẩn (ví dụ ngoại suy) **chưa được solver kiểm chứng** (đã ghi trong `docs/IMPROVEMENTS.md`).
- **Giới hạn 100 lớp**: khối màng có sẵn 100 tầng ở trên z = 0; vượt quá thì cần lưới khác.
