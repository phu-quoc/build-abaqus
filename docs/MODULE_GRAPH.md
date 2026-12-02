# Đồ thị phụ thuộc các module trong `abaqus_tool/`

Chỉ tính 13 file `.py` nằm trực tiếp trong `abaqus_tool/` (bỏ qua thư mục con như `postprocess/`). Sơ đồ xếp **từ trên xuống theo tầng import**: file ở tầng trên gọi file ở tầng dưới; tầng đáy không phụ thuộc file nào khác.

```mermaid
flowchart TD
    subgraph L1["Tầng 1 · Điểm vào (Entry)"]
        web_server["web_server.py"]
        init["__init__.py"]
    end

    subgraph L2["Tầng 2 · Điều phối v2"]
        batch_v2["batch_v2.py"]
    end

    subgraph L3["Tầng 3 · Sinh chuỗi .inp"]
        series["series.py"]
    end

    subgraph L4["Tầng 4 · Ghi file & Kiểm định"]
        inp_writer["inp_writer.py"]
        validator["validator.py"]
    end

    subgraph L5["Tầng 5 · Tạo lưới 3D"]
        mesher["mesher.py"]
    end

    subgraph L6["Tầng 6 · Nhóm phần tử & Mặt"]
        footer["footer.py"]
    end

    subgraph L7["Tầng 7 · Lõi (không import module nội bộ)"]
        models["models.py"]
        materials["materials.py"]
        runner["runner.py"]
        vision["vision_extractor.py"]
        preview["preview.py"]
    end

    web_server --> batch_v2
    web_server --> materials
    web_server --> vision
    web_server --> preview

    batch_v2 --> series
    batch_v2 --> runner
    batch_v2 --> materials
    batch_v2 --> models

    series --> inp_writer
    series --> validator
    series --> mesher
    series --> models

    inp_writer --> mesher
    inp_writer --> materials
    inp_writer --> models

    validator --> mesher
    validator --> models

    mesher --> footer
    mesher --> models

    footer --> models
    init --> models
```

## Vai trò ngắn gọn từng file (từ trên xuống)

| Tầng | File | Gọi tới | Vai trò |
|---|---|---|---|
| 1 | `web_server.py` | `batch_v2`, `materials`, `vision_extractor`, `preview` | Web server & API cho giao diện Web |
| 1 | `__init__.py` | `models` | Khai báo package |
| 2 | `batch_v2.py` | `series`, `runner`, `materials`, `models` | Sinh 1 case hoặc lô nhiều case v2 + log + script chạy |
| 3 | `series.py` | `inp_writer`, `validator`, `mesher`, `models` | Sinh chuỗi file `.inp` (`integral` / `incremental`) cho 1 case |
| 4 | `inp_writer.py` | `mesher`, `materials`, `models` | Ghi nội dung file `.inut` và `.inp` |
| 4 | `validator.py` | `mesher`, `models` | Kiểm tra hình học, Jacobian và so sánh file chuẩn |
| 5 | `mesher.py` | `footer`, `models` | Co giãn tọa độ lưới tham chiếu theo `D_in`, `D_out`, `R_max`, `dh` |
| 6 | `footer.py` | `models` | Sinh phần nhóm ô/mặt (`Elset`, `Surface`) cho N lớp và đế |
| 7 | `models.py` | *(không)* | Cấu trúc dữ liệu `RingCoreConfig`, `ValidationReport` |
| 7 | `materials.py` | *(không)* | Thư viện vật liệu (`E`, `ν`), sắp xếp A→Z |
| 7 | `runner.py` | *(không)* | Tạo `run_inp.bat`/`.sh` và gọi lệnh `abaqus` |
| 7 | `vision_extractor.py` | *(không)* | Gọi AI Vision API đọc thông số từ ảnh |
| 7 | `preview.py` | *(không)* | Đọc `.inut` + `.inp` trả dữ liệu vẽ hình xem trước trên Web |
