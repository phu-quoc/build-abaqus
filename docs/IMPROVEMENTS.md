# Điểm cần cải thiện (backlog)

1. **Cắt `.dat` theo số dòng cứng** (`abaqus_tool/postprocess/dat_trim.py`, mặc định dòng 132–152, dùng chung cho mọi case).
   Sẽ sai khi đổi số node trong `*NODE PRINT`, số step hay header Abaqus. Cải thiện: cắt theo từ khóa
   (`THE FOLLOWING TABLE IS PRINTED FOR NODES BELONGING TO NODE SET ...`) đến dòng trống.
2. **Layout cột `.dat` giả định** (`node U x y z`) trong `extract.py` chưa kiểm chứng với file `.dat` thật — cần 1 file mẫu.
3. **Chưa chạy Abaqus thật trên Mac** (không cài Abaqus): `run` chỉ có `--dry-run`; chạy thật trên Windows.
4. **Mode B / hệ số B** (tải cos2φ, shear): chưa làm (hoãn). Uniform/Non-uniform, Aniso/Plastic: chỉ có chỗ dự phòng (`Material.model`).
5. **Giá trị vật liệu là giá trị tham khảo (bulk)**: `configs/materials.json`; E của màng mỏng thường khác, cần thay bằng số đo.
6. Mesh dùng topology tham chiếu (morph theo Din): chất lượng phần tử với Din ngoại suy chưa được kiểm chứng bằng solver.
7. Web UI (`web_server.py`) chưa hỗ trợ đa lớp / series — chỉ CLI `scripts/ringcore_v2.py`.
