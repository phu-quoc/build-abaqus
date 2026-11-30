import os
import sys

def skeletonize_abaqus_inp(input_path, output_path=None, sample_lines=5):
    """
    Rút gọn một file .inp / .inut của Abaqus thành bộ khung cấu trúc để AI Agent đọc hiểu.
    Xuất ra file có cùng tên với file gốc nhưng thêm tiền tố 'new_'.
    """
    if not os.path.exists(input_path):
        print(f"Lỗi: Không tìm thấy file tại {input_path}")
        return

    if output_path is None:
        dir_name = os.path.dirname(input_path)
        base_name = os.path.basename(input_path)
        output_path = os.path.join(dir_name, f"new_{base_name}")

    heavy_keywords = (
        "*node",
        "*element",
        "*nset",
        "*elset",
        "*surface",
    )

    kept_lines = []
    in_heavy_block = False
    current_keyword = ""
    data_line_count = 0
    omitted_count = 0

    with open(input_path, "r", encoding="utf-8", errors="ignore") as f:
        total_lines = 0
        for line in f:
            total_lines += 1
            stripped = line.strip()

            if not stripped:
                continue

            if stripped.startswith("**"):
                if stripped != "**":
                    kept_lines.append(line)
                continue

            if stripped.startswith("*") and not stripped.startswith("**"):
                if in_heavy_block and omitted_count > 0:
                    kept_lines.append(f"** ... [DA RUT GON {omitted_count} DONG DU LIEU CUA {current_keyword}] ...\n")

                keyword_lower = stripped.split(",")[0].strip().lower()
                current_keyword = stripped.split(",")[0].strip()
                kept_lines.append(line)

                if keyword_lower in heavy_keywords and "generate" not in stripped.lower():
                    in_heavy_block = True
                    data_line_count = 0
                    omitted_count = 0
                else:
                    in_heavy_block = False
                continue

            if in_heavy_block:
                if data_line_count < sample_lines:
                    kept_lines.append(line)
                    data_line_count += 1
                else:
                    omitted_count += 1
            else:
                kept_lines.append(line)

    if in_heavy_block and omitted_count > 0:
        kept_lines.append(f"** ... [DA RUT GON {omitted_count} DONG DU LIEU CUA {current_keyword}] ...\n")

    with open(output_path, "w", encoding="utf-8") as out:
        out.writelines(kept_lines)

    print(f"[OK] {os.path.basename(input_path)} -> {os.path.basename(output_path)} "
          f"({total_lines:,} -> {len(kept_lines):,} dòng, giảm {100 * (1 - len(kept_lines) / max(1, total_lines)):.1f}%)")


def batch_process_current_folder(sample_lines=5):
    """
    Tự động quét toàn bộ thư mục chứa script này (và các thư mục con nếu có)
    để rút gọn tất cả các file .inut và .inp gốc.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Đang quét thư mục: {script_dir}\n")

    count = 0
    for root, dirs, files in os.walk(script_dir):
        for file in files:
            lower_name = file.lower()
            # Chỉ xử lý file .inut hoặc .inp gốc, bỏ qua các file đã có tiền tố new_
            if (lower_name.endswith(".inut") or lower_name.endswith(".inp")) and not lower_name.startswith("new_"):
                full_path = os.path.join(root, file)
                skeletonize_abaqus_inp(full_path, sample_lines=sample_lines)
                count += 1

    if count == 0:
        print("Không tìm thấy file .inut hoặc .inp nào trong thư mục này!")
    else:
        print(f"\nHoàn tất xử lý tổng cộng {count} file!")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = sys.argv[1]
        if os.path.isdir(target):
            for root, _, files in os.walk(target):
                for file in files:
                    lower_name = file.lower()
                    if (lower_name.endswith(".inut") or lower_name.endswith(".inp")) and not lower_name.startswith("new_"):
                        skeletonize_abaqus_inp(os.path.join(root, file))
        else:
            skeletonize_abaqus_inp(target)
    else:
        batch_process_current_folder()