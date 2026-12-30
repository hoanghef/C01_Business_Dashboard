"""Tính KPI trên các sự kiện đã được pipeline C01 ghi vào SQLite."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


GROUP_EXPRESSIONS = {
    None: "NULL",
    "month": "substr(e.event_date, 1, 7)",
    "category": "e.category",
    "region": "e.region",
}


@dataclass
class _Totals:
    revenue: int = 0
    cost: int = 0
    event_count: int = 0
    missing_cost_events: int = 0
    sale_orders: set[str] = field(default_factory=set)

    def add(self, revenue, sale_order, unit_cost, signed_qty):
        self.revenue += revenue
        self.event_count += 1
        if sale_order is not None:
            self.sale_orders.add(sale_order)
        if unit_cost is None:
            self.missing_cost_events += 1
        else:
            self.cost += signed_qty * unit_cost

    def result(self, group):
        if self.missing_cost_events:
            status, label = "MISSING_COST", "Thiếu dữ liệu giá vốn"
            net_cost = profit = None
        else:
            status, label = ("OK", "Đủ dữ liệu giá vốn") if self.event_count else ("EMPTY", "Kỳ trống")
            net_cost, profit = self.cost, self.revenue - self.cost
        return {
            "group": group,
            "net_revenue_vnd": self.revenue,
            "net_cost_vnd": net_cost,
            "gross_profit_vnd": profit,
            "completed_orders": len(self.sale_orders),
            "event_count": self.event_count,
            "missing_cost_events": self.missing_cost_events,
            "status": status,
            "status_label": label,
        }


def _iso_day(value, name):
    if value is None:
        return None
    raw = value.isoformat() if isinstance(value, date) else value
    try:
        canonical = date.fromisoformat(raw).isoformat()
    except (ValueError, TypeError) as error:
        raise ValueError(f"{name} phải là ngày dạng YYYY-MM-DD.") from error
    if canonical != raw:
        raise ValueError(f"{name} phải là ngày dạng YYYY-MM-DD.")
    return canonical


def calculate_kpis(db_path, *, start_date=None, end_date=None, categories=None, regions=None, group_by=None):
    """Trả danh sách KPI theo nhóm, hoặc một bản ghi tổng nếu group_by=None.

    Hai đầu ngày đều được tính. None bỏ qua bộ lọc tương ứng. Một danh sách
    danh mục hoặc khu vực rỗng không khớp sự kiện nào. Nhóm tháng lấy từ
    calendar để hiện cả các tháng trống trong khoảng ngày. Nhóm danh mục và
    khu vực chỉ gồm các giá trị có sự kiện khớp.
    """
    if group_by not in GROUP_EXPRESSIONS:
        raise ValueError("group_by phải là None, 'month', 'category' hoặc 'region'.")
    start_date = _iso_day(start_date, "start_date")
    end_date = _iso_day(end_date, "end_date")
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValueError("start_date phải nhỏ hơn hoặc bằng end_date.")

    clauses, params = [], []
    if start_date is not None:
        clauses.append("e.event_date >= ?")
        params.append(start_date)
    if end_date is not None:
        clauses.append("e.event_date <= ?")
        params.append(end_date)
    for column, values in (("e.category", categories), ("e.region", regions)):
        if values is None:
            continue
        if isinstance(values, (str, bytes)):
            raise TypeError("categories và regions nhận danh sách chuỗi hoặc None.")
        values = tuple(values)
        if not all(isinstance(value, str) for value in values):
            raise TypeError("Mỗi giá trị lọc danh mục hoặc khu vực phải là chuỗi.")
        if values:
            placeholders = ", ".join("?" for _ in values)
            clauses.append(f"{column} IN ({placeholders})")
            params.extend(values)
        else:
            clauses.append("0")

    # Ghép theo khóa chính để giữ đúng một bản ghi cho mỗi sự kiện.
    # Tổng bằng int của Python để phép nhân và phép cộng VND luôn là số nguyên.
    query = f"""
        SELECT {GROUP_EXPRESSIONS[group_by]}, e.revenue_vnd,
               CASE WHEN e.event_type = 'SALE' THEN e.order_id END,
               l.cost, CASE WHEN e.event_type = 'SALE' THEN l.qty ELSE -r.qty END
        FROM fact_events AS e
        JOIN lines AS l ON l.line_id = e.line_id
        LEFT JOIN returns AS r ON r.return_id = e.return_id
        WHERE {' AND '.join(clauses) or '1'}
    """
    totals = {None: _Totals()} if group_by is None else {}
    uri = Path(db_path).resolve().as_uri()
    with closing(sqlite3.connect(f"{uri}?mode=ro", uri=True)) as connection:
        if group_by == "month":
            months = connection.execute("""
                SELECT DISTINCT substr(date, 1, 7)
                FROM calendar
                WHERE (? IS NULL OR date >= ?) AND (? IS NULL OR date <= ?)
            """, (start_date, start_date, end_date, end_date))
            totals = {month: _Totals() for (month,) in months}
        for group, revenue, sale_order, unit_cost, signed_qty in connection.execute(query, params):
            if group not in totals:
                totals[group] = _Totals()
            totals[group].add(revenue, sale_order, unit_cost, signed_qty)
    return [totals[group].result(group) for group in sorted(totals)]
