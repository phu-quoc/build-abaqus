# build-abaqus

Tool Python thuần sinh file `.inp` / `.inut` Abaqus cho mô hình Ring-Core (FIB-DIC) theo tham số.

## Cấu trúc
```
abaqus_tool/        # package chính (mesher, inp_writer, validator, batch, web_server)
  data/             # topology tham chiếu (ref_topology.json.gz)
  static/           # giao diện web
scripts/            # CLI: generate_ringcore.py, strip_inp.py
configs/            # cs8_batch_inputs.csv
docs/               # spec & cấu hình FEA
tests/              # unittest
data/samples/       # file mẫu nặng (git ignore)
output/             # file sinh ra (git ignore)
```

## Dùng
```bash
python scripts/generate_ringcore.py --batch configs/cs8_batch_inputs.csv --out-dir output
python scripts/generate_ringcore.py --verify-test
python -m unittest discover tests
```

## v2: đa lớp, Mode A, chạy batch, hậu xử lý
```bash
# 1) sinh 210 file ring{NN}_A{jj}.inp cho 20 lớp (1000 nm), vật liệu từng lớp (trên->dưới)
python scripts/ringcore_v2.py generate --din 2 --t-film 1.0 --layers "TiN;Cu;TiN;Cu;..." --out-dir output
# 2) chạy Abaqus (Windows) hoặc kiểm tra bằng --dry-run
python scripts/ringcore_v2.py run --dir output --dry-run
# 3) cắt .dat (dòng 132-152) + trích dữ liệu
python scripts/ringcore_v2.py post --dir output --strain --profile
# thư viện vật liệu (A->Z), sửa được
python scripts/ringcore_v2.py materials --add Cu 120 0.34
```
- Số lớp N = `t_film / dh` (≤ 100). Quy tắc tải: `ringNN_Ajj` bóc rãnh tới lớp NN, tải trên lớp jj ≤ NN.
- `--scheme incremental` sinh `ringNN.inp` (tải lớp 1) như `Maincode_CreateFile` cũ.
- Giá trị vật liệu là tham khảo; sửa `configs/materials.json` hoặc `--override NAME:E_MPa:nu`.
- Điểm cần cải thiện: [docs/IMPROVEMENTS.md](docs/IMPROVEMENTS.md).
