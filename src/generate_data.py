"""Sinh dữ liệu bán lẻ giả lập C01 và manifest có thể tái lập."""

import argparse
import csv
import hashlib
import io
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from random import Random


DATASET_VERSION = "c01-synthetic-v1"
START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 3, 31)
REGIONS = ("Miền Bắc", "Miền Trung", "Miền Nam")
CATEGORIES = ("Điện gia dụng", "Đồ bếp", "Đồ gia dụng", "Văn phòng phẩm")
CSV_COLUMNS = {
    "orders": ("order_id", "date", "region", "status", "customer_id"),
    "lines": ("line_id", "order_id", "product_id", "qty", "unit_price", "cost", "discount_vnd"),
    "products": ("product_id", "category"),
    "returns": ("return_id", "line_id", "date", "qty", "refund_vnd"),
    "calendar": ("date",),
}


def build_dataset(seed):
    rng = Random(seed)
    products = [(f"P{i + 1:02}", CATEGORIES[i % len(CATEGORIES)]) for i in range(10)]
    calendar = [
        (START_DATE + timedelta(days=offset),)
        for offset in range((END_DATE - START_DATE).days + 1)
    ]
    orders, lines = [], []
    return_candidates = []

    for offset in range(100):
        order_id = f"O{offset + 1:03}"
        month = 1 + offset % 3
        sale_day = date(2026, month, rng.randint(1, 28)) if offset else date(2026, 1, 10)
        region = REGIONS[(offset // 3) % len(REGIONS)]
        status = "CANCELLED" if (offset + 1) % 10 == 0 else "COMPLETED"
        orders.append((order_id, sale_day, region, status, f"C{rng.randint(1, 60):03}"))

        for _ in range(3):
            line_index = len(lines)
            line_id = f"L{line_index + 1:03}"
            product = products[line_index] if line_index < len(products) else rng.choice(products)
            product_id = product[0]
            qty = rng.randint(1, 5) if line_index else 3
            unit_price = rng.randint(10, 240) * 5_000
            cost = unit_price * rng.randint(50, 80) // 100
            discount = qty * unit_price * rng.choice((0, 5, 10, 15)) // 100
            lines.append((line_id, order_id, product_id, qty, unit_price, cost, discount))
            if status == "COMPLETED" and line_index:
                return_candidates.append((line_id, sale_day, qty, unit_price, discount))

    # L001 có hai lượt trả một phần. Lượt thứ hai sang tháng sau.
    _, _, _, first_qty, first_price, _, first_discount = lines[0]
    first_refund = (first_qty * first_price - first_discount) // first_qty
    returns = [
        ("R001", "L001", date(2026, 1, 20), 1, first_refund),
        ("R002", "L001", date(2026, 2, 5), 1, first_refund),
    ]
    for line_id, sale_day, qty, price, discount in rng.sample(return_candidates, 20):
        return_day = sale_day + timedelta(days=rng.randint(1, min(20, (END_DATE - sale_day).days)))
        return_qty = rng.randint(1, qty)
        refund = (qty * price - discount) * return_qty // qty
        returns.append((f"R{len(returns) + 1:03}", line_id, return_day, return_qty, refund))

    tables = {
        "orders": orders, "lines": lines, "products": products,
        "returns": returns, "calendar": calendar,
    }
    base_counts = {name: len(rows) for name, rows in tables.items()}
    error_rows = (
        ("lines", ("L_ERR_PRODUCT", "O001", "P99", 1, 50_000, 30_000, 0),
         "UNKNOWN_PRODUCT", "P99 không tồn tại trong products.csv."),
        ("lines", ("L_ERR_QTY", "O001", "P01", -1, 50_000, 30_000, 0),
         "NEGATIVE_QTY", "Số lượng bán là -1."),
        ("returns", ("R_ERR_QTY", "L001", date(2026, 2, 6), 2, first_refund),
         "RETURN_QTY_EXCEEDS_SALE", "L001 đã trả 2 trong 3 đơn vị. Lượt này làm tổng trả thành 4."),
    )
    errors = []
    for table, row, code, description in error_rows:
        tables[table].append(row)
        errors.append({
            "file": f"{table}.csv",
            "csv_line": len(tables[table]) + 1,
            "record_id": row[0],
            "code": code,
            "description": description,
        })
    return tables, base_counts, errors


def render_csv(columns, rows):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def write_dataset(output_dir, files):
    output_dir.mkdir(parents=True, exist_ok=True)
    occupied = [
        name for name in files
        if (output_dir / name).exists() or (output_dir / name).is_symlink()
    ]
    if occupied:
        raise FileExistsError(", ".join(occupied))

    # Mở ở chế độ độc quyền để giữ an toàn cả khi hai lần sinh chạy đồng thời.
    created = []
    try:
        for name, content in files.items():
            path = output_dir / name
            with path.open("xb") as output:
                created.append(path)
                output.write(content)
    except OSError:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise


def generate(seed, output_dir):
    tables, base_counts, errors = build_dataset(seed)
    files = {}
    table_info = {}
    for table, columns in CSV_COLUMNS.items():
        filename = f"{table}.csv"
        rows = tables[table]
        content = render_csv(columns, rows)
        files[filename] = content
        table_info[filename] = {
            "base_rows": base_counts[table],
            "injected_error_rows": len(rows) - base_counts[table],
            "csv_rows": len(rows),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    manifest = {
        "dataset_version": DATASET_VERSION,
        "synthetic": True,
        "seed": seed,
        "date_range": {"start": START_DATE.isoformat(), "end": END_DATE.isoformat()},
        "tables": table_info,
        "injected_errors": errors,
        "validation_status": "NOT_RUN",
    }
    files["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_dataset(output_dir, files)
    return manifest


def main():
    # PowerShell có thể chuyển hướng đầu ra sang pipe dùng bảng mã Windows cũ.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42, help="Seed tái lập dữ liệu. Mặc định là 42.")
    parser.add_argument(
        "--output-dir", type=Path, default=Path("data/raw"),
        help="Thư mục đầu ra. Mặc định là data/raw.",
    )
    args = parser.parse_args()

    try:
        manifest = generate(args.seed, args.output_dir)
    except FileExistsError as error:
        parser.exit(1, f"Không ghi đè dữ liệu trong {args.output_dir}: {error}. "
                       "Hãy dùng --output-dir để chọn thư mục khác.\n")
    except OSError as error:
        parser.exit(1, f"Không thể ghi dữ liệu vào {args.output_dir}: {error}\n")

    print(f"Đã sinh {manifest['dataset_version']} với seed {args.seed} vào {args.output_dir}.")
    for filename, counts in manifest["tables"].items():
        print(f"{filename}: {counts['csv_rows']} dòng CSV "
              f"({counts['base_rows']} cơ sở, {counts['injected_error_rows']} lỗi được chèn).")


if __name__ == "__main__":
    main()
