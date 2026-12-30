"""Tạo cùng một phân tích nghiệp vụ cho dashboard và báo cáo Markdown."""

import argparse
import sqlite3
import sys
from collections import Counter
from datetime import date
from itertools import combinations
from pathlib import Path

from .database import OutputUnavailable, default_output_dir, open_readonly, published_output
from .metrics import calculate_kpis, list_events
from .reconcile import MISMATCH, reconcile_kpis


def number(value):
    return "—" if value is None else f"{value:,}".replace(",", ".")


def table(columns, rows):
    lines = [" | ".join(columns), " | ".join("---" for _ in columns)]
    lines.extend(" | ".join(str(cell).replace("|", r"\|") for cell in row) for row in rows)
    return "\n".join(f"| {line} |" for line in lines)


def question(title, method, columns, records, conclusion, limit):
    return "\n\n".join((f"## {title}", method, table(columns, records), conclusion, f"**Giới hạn.** {limit}"))


def leading(rows, metric):
    high = max(row[metric] for row in rows)
    return ", ".join(row["group"] for row in rows if row[metric] == high), high


def monthly_revenue(months):
    name, revenue = leading([row for row in months if row["event_count"]], "net_revenue_vnd")
    records = []
    for index, row in enumerate(months):
        value = row["net_revenue_vnd"]
        change = value - months[index - 1]["net_revenue_vnd"] if index else None
        label = "+" + number(change) if change is not None and change > 0 else number(change)
        records.append((row["group"], number(value), label))
    changes = ", ".join(f"{month} {change} đồng" for month, _, change in records[1:])
    answer = f"Tháng dẫn đầu là {name}, đạt **{number(revenue)} đồng**."
    if changes:
        answer += f" So với tháng liền trước trong bộ lọc, mức thay đổi lần lượt là {changes}."
    return question("1. Doanh thu thuần cao nhất ở tháng nào và biến động ra sao?",
                    "Cộng tiền bán sau chiết khấu và tiền hoàn có dấu theo tháng của ngày sự kiện. Mức thay đổi là doanh thu tháng đang xem trừ tháng liền trước.",
                    ("Tháng", "Doanh thu thuần (VND)", "Thay đổi (VND)"), records, answer,
                    "Tháng có dữ liệu được xét dẫn đầu. Tháng trống có giá trị 0 trong bảng. Khi lọc lẻ ngày, tháng đầu hoặc cuối có thể chỉ gồm một phần tháng.")


def category_results(categories, incomplete_cost):
    name, revenue = leading(categories, "net_revenue_vnd")
    answer = f"{name} dẫn đầu doanh thu thuần với **{number(revenue)} đồng**."
    if incomplete_cost:
        answer += " **Thiếu dữ liệu giá vốn**. Chưa đủ dữ liệu để kết luận danh mục dẫn đầu về lợi nhuận."
    else:
        name, profit = leading(categories, "gross_profit_vnd")
        answer += f" {name} dẫn đầu lợi nhuận gộp với **{number(profit)} đồng**."
    ordered = sorted(categories, key=lambda row: (-row["net_revenue_vnd"], row["group"]))
    return question("2. Danh mục nào dẫn đầu doanh thu và lợi nhuận gộp?",
                    "Tổng hợp theo danh mục của dòng bán gốc. Lợi nhuận gộp bằng doanh thu thuần trừ giá vốn ròng trong cùng danh mục.",
                    ("Danh mục", "Doanh thu thuần (VND)", "Giá vốn ròng (VND)", "Lợi nhuận gộp (VND)"),
                    [(r["group"], number(r["net_revenue_vnd"]), number(r["net_cost_vnd"]), number(r["gross_profit_vnd"]))
                     for r in ordered], answer, "Đây là số tuyệt đối của bộ giả lập. Một nhóm có thể giữ lợi nhuận đã biết dù phạm vi rộng hơn thiếu giá vốn.")


def regional_results(regions):
    name, revenue = leading(regions, "net_revenue_vnd")
    leader_count = sum(row["net_revenue_vnd"] == revenue for row in regions)
    position = "đồng hạng cao nhất" if leader_count > 1 else "dẫn đầu"
    answer = f"{name} {position} với **{number(revenue)} đồng**"
    others = [row for row in regions if row["net_revenue_vnd"] < revenue]
    if others:
        other, next_value = leading(others, "net_revenue_vnd")
        answer += f", cao hơn {other} ({number(next_value)} đồng)"
    ordered = sorted(regions, key=lambda row: (-row["net_revenue_vnd"], row["group"]))
    return question("3. Khu vực nào có doanh thu thuần cao nhất?",
                    "Doanh thu thuần = tổng tiền bán sau chiết khấu − tổng tiền hoàn, nhóm theo khu vực của đơn gốc và lọc theo ngày sự kiện.",
                    ("Khu vực", "Doanh thu thuần (VND)"),
                    [(r["group"], number(r["net_revenue_vnd"])) for r in ordered], answer + ".",
                    "Thứ hạng phản ánh dữ liệu giả lập trong phạm vi lọc, chưa tính quy mô thị trường hoặc dân số từng khu vực.")


def monthly_returns(months, events):
    sales, refunds = Counter(), Counter()
    for row in events:
        month = row["event_date"][:7]
        if row["event_type"] == "RETURN":
            refunds[month] -= row["revenue_vnd"]
        else:
            sales[month] += row["revenue_vnd"]
    keys = [row["group"] for row in months]
    changes = ", ".join(f"tháng {month} giảm {number(refunds[month])} đồng" for month in keys)
    return question("4. Hoàn trả làm giảm doanh thu từng tháng bao nhiêu?",
                    "Cộng SALE sau chiết khấu và lấy độ lớn của tổng RETURN trong từng tháng. Doanh thu thuần bằng tiền bán trừ khoản hoàn.",
                    ("Tháng", "Tiền bán (VND)", "Khoản hoàn (VND)", "Doanh thu thuần (VND)"),
                    [(m, number(sales[m]), number(refunds[m]), number(sales[m] - refunds[m])) for m in keys],
                    f"Do hoàn trả, doanh thu {changes}.",
                    "Hoàn trả được ghi vào ngày trả. Tháng bán của đơn gốc có thể nằm ngoài kỳ lọc hiện tại.")


def ranks(rows, field):
    positions = {value: index for index, value in enumerate(sorted({r[field] for r in rows}, reverse=True), 1)}
    return {r["group"]: positions[r[field]] for r in rows}


def monthly_rankings(months, events, incomplete_cost):
    active = [r for r in months if r["event_count"]]
    revenue_rank = ranks(active, "net_revenue_vnd")
    profit_rank = {} if incomplete_cost else ranks(active, "gross_profit_vnd")
    composition = Counter()
    for row in events:
        composition[row["event_date"][:7], row["category"]] += row["revenue_vnd"]
    categories = sorted({row["category"] for row in events})
    if incomplete_cost:
        answer = "**Thiếu dữ liệu giá vốn**. Chưa đủ dữ liệu để so sánh thứ hạng lợi nhuận của các tháng trong phạm vi này."
    elif revenue_rank == profit_rank:
        answer = "Thứ hạng doanh thu thuần và lợi nhuận gộp theo tháng giống nhau trong phạm vi lọc."
    else:
        answer = "Thứ hạng doanh thu thuần và lợi nhuận gộp theo tháng khác nhau."
        for first, second in combinations(active, 2):
            lower, higher = sorted((first, second), key=lambda row: row["net_revenue_vnd"])
            revenue_gap = higher["net_revenue_vnd"] - lower["net_revenue_vnd"]
            profit_gap = lower["gross_profit_vnd"] - higher["gross_profit_vnd"]
            if revenue_gap > 0 and profit_gap > 0:
                cost_gap = higher["net_cost_vnd"] - lower["net_cost_vnd"]
                answer += (f" So với {higher['group']}, tháng {lower['group']} có doanh thu thấp hơn {number(revenue_gap)} đồng, "
                           f"giá vốn ròng thấp hơn {number(cost_gap)} đồng và lợi nhuận cao hơn {number(profit_gap)} đồng.")
                break
    if not incomplete_cost and active:
        leaders = []
        for row in active:
            month = row["group"]
            parts = [{"group": category, "revenue": composition[month, category]} for category in categories
                     if (month, category) in composition]
            name, value = leading(parts, "revenue")
            leaders.append(f"tháng {month} là {name} ({number(value)} đồng)")
        answer += " Danh mục dẫn đầu doanh thu ở " + ", ".join(leaders) + "."
    result = question("5. Thứ hạng doanh thu và lợi nhuận theo tháng có giống nhau?",
                      "Xếp riêng theo doanh thu thuần và lợi nhuận gộp giảm dần. Giá trị bằng nhau cùng hạng. Chỉ xếp các tháng có sự kiện và chỉ xếp lợi nhuận khi đủ giá vốn cho phạm vi lọc.",
                      ("Tháng", "Hạng doanh thu", "Doanh thu thuần (VND)", "Giá vốn ròng (VND)", "Lợi nhuận gộp (VND)", "Hạng lợi nhuận"),
                      [(r["group"], number(revenue_rank.get(r["group"])), number(r["net_revenue_vnd"]),
                        number(r["net_cost_vnd"]), number(r["gross_profit_vnd"]), number(profit_rank.get(r["group"])))
                       for r in months], answer,
                      "Bảng cơ cấu bên dưới chỉ mô tả đóng góp doanh thu của từng danh mục. Số liệu không đủ để quy sự chênh lệch lợi nhuận cho riêng một danh mục hoặc suy ra xu hướng thực tế.")
    mix = table(("Tháng", *categories),
                [(r["group"], *(number(composition[r["group"], c]) for c in categories)) for r in months])
    return result + "\n\n**Doanh thu thuần theo danh mục và tháng (VND)**\n\n" + mix


def scope_text(filters):
    start, end = (filters.get(key) for key in ("start_date", "end_date"))
    dates = f"Từ {start or 'đầu dữ liệu'} đến {end or 'cuối dữ liệu'}, tính cả hai đầu ngày."
    categories, regions = (filters.get(key) for key in ("categories", "regions"))
    category_text = "tất cả" if categories is None else ", ".join(categories) or "rỗng"
    region_text = "tất cả" if regions is None else ", ".join(regions) or "rỗng"
    return f"{dates} Danh mục {category_text}. Khu vực {region_text}."


def render_analysis(total, groups, events, filters, dataset="Dữ liệu bán lẻ giả lập"):
    """Dùng cùng số liệu, bảng và câu kết luận trên UI và tệp Markdown."""
    overview = table(("Doanh thu thuần (VND)", "Giá vốn ròng (VND)", "Lợi nhuận gộp (VND)", "Số đơn hoàn thành"),
                     [tuple(number(total[key]) for key in ("net_revenue_vnd", "net_cost_vnd",
                                                          "gross_profit_vnd", "completed_orders"))])
    output = [f"**Bộ dữ liệu.** {dataset}.", f"**Phạm vi áp dụng cho các câu hỏi.** {scope_text(filters)}", overview]
    if not total["event_count"]:
        return "\n\n".join([*output, "Không có sự kiện bán hoặc trả trong phạm vi lọc."])
    incomplete_cost = total["status"] == "MISSING_COST"
    if incomplete_cost:
        output.append("**Thiếu dữ liệu giá vốn**. Chưa đủ dữ liệu để công bố giá vốn ròng và lợi nhuận gộp của phạm vi lọc.")
    months = groups["month"]
    output.extend((monthly_revenue(months), category_results(groups["category"], incomplete_cost),
                   regional_results(groups["region"]), monthly_returns(months, events),
                   monthly_rankings(months, events, incomplete_cost)))
    return "\n\n".join(output)


def return_example(output_dir):
    db, version = published_output(output_dir)
    with open_readonly(db) as connection:
        rows = [row for row in list_events(connection) if row["order_id"] == "O01"]
    if version != published_output(output_dir)[1]:
        raise OutputUnavailable("Đầu ra mẫu O01 vừa thay đổi. Hãy tạo lại báo cáo.")
    if {row["event_type"] for row in rows} != {"SALE", "RETURN"} or len({r["event_date"][:7] for r in rows}) < 2:
        raise ValueError("Thư mục mẫu phải có O01 với khoản bán và hoàn ở hai tháng khác nhau.")
    detail = table(("Ngày sự kiện", "Mã sự kiện", "Doanh thu (VND)"),
                   [(r["event_date"], r["event_id"], number(r["revenue_vnd"])) for r in rows])
    return ("## Minh họa cho câu 4 — O01 trả khác tháng\n\n"
            "Bộ mẫu `o01_tra_khac_thang` được nạp riêng. Phạm vi chỉ gồm đơn O01, cả tháng bán và tháng trả.\n\n"
            + detail + "\n\nTháng bán ghi tiền bán sau chiết khấu. Tháng trả ghi khoản hoàn có dấu âm vào ngày trả. "
            "Bảng này minh họa cách ghi nhận và nằm ngoài số liệu tổng hợp của bộ chính.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=default_output_dir())
    parser.add_argument("--report", type=Path, help="Ghi Markdown UTF-8 vào tệp này. Bỏ qua để in ra màn hình.")
    parser.add_argument("--dataset", default="Dữ liệu bán lẻ giả lập", help="Tên và phiên bản bộ dữ liệu ghi trong báo cáo.")
    parser.add_argument("--start-date", type=date.fromisoformat)
    parser.add_argument("--end-date", type=date.fromisoformat)
    parser.add_argument("--category", dest="categories", action="append")
    parser.add_argument("--region", dest="regions", action="append")
    parser.add_argument("--o01-output-dir", type=Path, help="Đầu ra của bộ mẫu O01 trả khác tháng để thêm minh họa.")
    args = parser.parse_args()
    try:
        db, version = published_output(args.output_dir)
        with open_readonly(db) as connection:
            connection.execute("BEGIN")
            filters = dict(start_date=args.start_date, end_date=args.end_date,
                           categories=args.categories, regions=args.regions)
            total, = calculate_kpis(connection, **filters)
            groups = {group: calculate_kpis(connection, group_by=group, **filters)
                      for group in ("month", "category", "region")}
            comparison = reconcile_kpis(connection, application={None: [total], **groups}, **filters)
            if any(row["status"] == MISMATCH for row in comparison):
                raise ValueError("Có sai lệch đối soát trong phạm vi chọn. Xem chi tiết bằng python -m src.reconcile.")
            events = list_events(connection, **filters)
        if version != published_output(args.output_dir)[1]:
            raise OutputUnavailable("Đầu ra vừa thay đổi. Hãy tạo lại báo cáo.")
        report = "# Phân tích hoạt động kinh doanh C01\n\n" + render_analysis(total, groups, events, filters, args.dataset)
        if args.o01_output_dir is not None:
            report += "\n\n" + return_example(args.o01_output_dir)
        if args.report is None:
            print(report)
        else:
            args.report.write_text(report + "\n", encoding="utf-8", newline="\n")
    except (OutputUnavailable, OSError, sqlite3.Error, ValueError) as error:
        parser.exit(2, f"Không thể tạo báo cáo: {error}\n")


if __name__ == "__main__":
    main()
