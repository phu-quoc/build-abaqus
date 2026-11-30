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
