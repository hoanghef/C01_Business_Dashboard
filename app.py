"""Bảng điều khiển Streamlit cho dữ liệu bán lẻ giả lập C01."""

import sqlite3
from collections import Counter
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analysis import number, render_analysis
from src.database import OutputUnavailable, default_output_dir, open_readonly, published_output
from src.metrics import calculate_kpis, list_events
from src.reconcile import MATCH, MISMATCH, MISSING_COST, reconcile_kpis, report_row, scope_label, sql_kpis


PROJECT_TITLE = "C01 — Bảng điều khiển phân tích hoạt động kinh doanh"
EVENT_COLUMNS = {
    "event_date": "Ngày sự kiện", "event_type": "Loại", "event_id": "Mã sự kiện",
    "order_id": "Mã đơn", "line_id": "Mã dòng", "return_id": "Mã lượt trả",
    "category": "Danh mục", "region": "Khu vực", "revenue_vnd": "Doanh thu (VND)",
}
KPI_COLUMNS = {
    "net_revenue_vnd": "Doanh thu thuần (VND)", "gross_profit_vnd": "Lợi nhuận gộp (VND)",
    "completed_orders": "Số đơn hoàn thành", "net_cost_vnd": "Giá vốn ròng (VND)",
}
REVENUE_COLOR = "#1b68a0"
PROFIT_COLOR = "#087e72"
NEGATIVE_COLOR = "#bd492d"


def reset_filters(first, last, categories, regions):
    st.session_state.update(start_date=first, end_date=last, categories=list(categories), regions=list(regions))


def render_filters(connection, output_dir):
    first, last = connection.execute("SELECT MIN(date), MAX(date) FROM calendar").fetchone()
    first, last = (date.fromisoformat(day) if day is not None else None for day in (first, last))
    categories = tuple(value for (value,) in connection.execute("SELECT DISTINCT category FROM products ORDER BY category"))
    regions = tuple(value for (value,) in connection.execute("SELECT DISTINCT region FROM orders ORDER BY region"))
    domain = str(output_dir), first, last, categories, regions
    if st.session_state.get("filter_domain") != domain or any(
        key not in st.session_state for key in ("start_date", "end_date", "categories", "regions")
    ):
        reset_filters(first, last, categories, regions)
        st.session_state.filter_domain = domain

    with st.sidebar:
        st.header("Bộ lọc")
        st.button("Đặt lại bộ lọc", key="reset_filters", on_click=reset_filters,
                  args=(first, last, categories, regions), width="stretch")
        start = st.date_input("Ngày bắt đầu", min_value=first, max_value=last, key="start_date", format="DD/MM/YYYY")
        end = st.date_input("Ngày kết thúc", min_value=first, max_value=last, key="end_date", format="DD/MM/YYYY")
        selected_categories = st.multiselect("Danh mục", categories, key="categories")
        selected_regions = st.multiselect("Khu vực", regions, key="regions")
        st.caption("Tính cả hai đầu ngày. Danh mục hoặc khu vực để trống sẽ không chọn sự kiện nào.")
    return dict(start_date=start, end_date=end, categories=selected_categories, regions=selected_regions)


def show_cards(total):
    for column, (key, label) in zip(st.columns(4), KPI_COLUMNS.items()):
        column.metric(label, number(total[key]), border=True)
    if total["status"] == "MISSING_COST":
        st.warning(f"Thiếu dữ liệu giá vốn: {total['missing_cost_events']} sự kiện trong phạm vi lọc.")
    if total["event_count"] == 0:
        st.info("Không có sự kiện bán hoặc trả trong phạm vi lọc. Các chỉ số tổng đều bằng 0.")


def monthly_chart(rows):
    chart = go.Figure()
    for field, name, color in (
        ("net_revenue_vnd", "Doanh thu thuần", REVENUE_COLOR),
        ("gross_profit_vnd", "Lợi nhuận gộp", PROFIT_COLOR),
    ):
        chart.add_scatter(x=[row["group"] for row in rows], y=[row[field] for row in rows],
                          name=name, mode="lines+markers", connectgaps=False,
                          line=dict(color=color, width=3), hovertemplate="%{x}<br>%{y:,d} VND")
    chart.update_xaxes(title_text="Tháng", type="category")
    chart.update_yaxes(title_text="VND", zeroline=True, tickformat=",d")
    chart.update_layout(height=310, margin=dict(l=12, r=12, t=12, b=12), legend=dict(orientation="h"))
    return chart


def revenue_bars(rows):
    ordered = sorted(rows, key=lambda row: row["net_revenue_vnd"])
    amounts = [row["net_revenue_vnd"] for row in ordered]
    chart = go.Figure(go.Bar(
        x=amounts, y=[row["group"] for row in ordered], orientation="h",
        marker_color=[NEGATIVE_COLOR if amount < 0 else REVENUE_COLOR for amount in amounts],
        hovertemplate="%{y}<br>%{x:,d} VND<extra></extra>",
    ))
    if not rows:
        chart.add_annotation(text="Không có sự kiện", x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
    chart.update_xaxes(title_text="VND", zeroline=True, tickformat=",d")
    chart.update_yaxes(automargin=True, showticklabels=bool(rows))
    chart.update_layout(height=255, margin=dict(l=12, r=12, t=12, b=12))
    return chart


def trace_rows(events, sources, group_by, group, key):
    rows = []
    for side, records in (("Ứng dụng", events), ("SQL", sources)):
        for row in records:
            if group_by == "month" and row["event_date"][:7] != group:
                continue
            if group_by in ("category", "region") and row[group_by] != group:
                continue
            values = [row[field] for field in ("order_id", "line_id", "return_id")]
            if key and key not in values:
                continue
            rows.append({"Nguồn": side, "Ngày sự kiện": row["event_date"],
                         "Mã đơn": row["order_id"], "Mã dòng": row["line_id"],
                         "Mã lượt trả": row["return_id"], "Danh mục": row["category"],
                         "Khu vực": row["region"], "Doanh thu (VND)": row["revenue_vnd"]})
    return rows


def show_reconciliation(rows, events, sql_sources):
    totals = {}
    for row in rows:
        label = scope_label(row["group_by"], row["group"])
        totals.setdefault(label, Counter())[row["status"]] += 1
    with st.expander("Đối soát"):
        st.dataframe(pd.DataFrame([
            {"Phạm vi": scope, MATCH: count[MATCH], MISMATCH: count[MISMATCH], MISSING_COST: count[MISSING_COST]}
            for scope, count in totals.items()
        ]), hide_index=True, width="stretch")
        only_mismatches = st.checkbox("Chỉ xem dòng không khớp", key="reconcile_only_mismatches")
        visible = []
        for row in rows:
            if only_mismatches and row["status"] != MISMATCH:
                continue
            displayed = report_row(row)
            for label in ("Ứng dụng", "SQL", "Sai lệch (Ứng dụng − SQL)"):
                value = displayed[label]
                displayed[label] = "" if value is None else number(value) if isinstance(value, int) else value
            if row["difference"] is not None and row["difference"] > 0:
                displayed["Sai lệch (Ứng dụng − SQL)"] = "+" + displayed["Sai lệch (Ứng dụng − SQL)"]
            visible.append(displayed)
        if visible:
            st.dataframe(pd.DataFrame(visible), hide_index=True, width="stretch")
        else:
            st.info("Không có dòng đối soát không khớp.")
        if sql_sources:
            st.error("Có sai lệch giữa ứng dụng và SQL độc lập.")
            scope = st.selectbox("Phạm vi truy vết", list(sql_sources), format_func=lambda pair: scope_label(*pair))
            key = st.text_input("Mã đơn, mã dòng hoặc mã lượt trả", key="reconcile_trace_key").strip()
            trace = trace_rows(events, sql_sources[scope], *scope, key)
            if trace:
                st.dataframe(pd.DataFrame(trace), hide_index=True, width="stretch")
            else:
                st.info("Không có dòng nguồn phù hợp trong phạm vi truy vết.")


def show_dashboard(total, groups, events, reconciliation, sql_sources, filters):
    show_cards(total)
    st.subheader("Xu hướng theo tháng")
    st.plotly_chart(monthly_chart(groups["month"]), key="monthly_chart", width="stretch")
    by_category, by_region = st.columns(2)
    with by_category:
        st.subheader("Doanh thu theo danh mục")
        st.plotly_chart(revenue_bars(groups["category"]), key="category_chart", width="stretch")
    with by_region:
        st.subheader("Doanh thu theo khu vực")
        st.plotly_chart(revenue_bars(groups["region"]), key="region_chart", width="stretch")

    with st.expander("Xem chỉ số theo nhóm"):
        for label, group, tab in zip(("Tháng", "Danh mục", "Khu vực"), ("month", "category", "region"),
                                     st.tabs(["Tháng", "Danh mục", "Khu vực"])):
            records = [{label: row["group"], **{title: number(row[key]) for key, title in KPI_COLUMNS.items()},
                        "Trạng thái": row["status_label"]} for row in groups[group]]
            tab.dataframe(pd.DataFrame(records, columns=[label, *KPI_COLUMNS.values(), "Trạng thái"]),
                          hide_index=True, width="stretch")

    show_reconciliation(reconciliation, events, sql_sources)

    with st.expander("Phân tích"):
        if sql_sources:
            st.info("Có sai lệch trong phạm vi lọc. Kiểm tra phần Đối soát trước khi dùng kết luận nghiệp vụ.")
        else:
            st.markdown(render_analysis(total, groups, events, filters))

    st.subheader("Chi tiết bán và trả hàng")
    frame = pd.DataFrame(events, columns=list(EVENT_COLUMNS)).rename(columns=EVENT_COLUMNS)
    frame["Loại"] = frame["Loại"].map({"SALE": "Bán", "RETURN": "Trả"})
    st.dataframe(frame, hide_index=True, width="stretch",
                 column_config={"Doanh thu (VND)": st.column_config.NumberColumn(format="%d")})


def main():
    st.set_page_config(page_title=PROJECT_TITLE, layout="wide")
    st.title(PROJECT_TITLE)
    st.caption("Dữ liệu bán lẻ giả lập. Các chỉ số tiền tệ tính bằng VND.")
    st.sidebar.button("Làm mới dữ liệu", width="stretch")
    output_dir = default_output_dir()
    try:
        db_path, version = published_output(output_dir)
        with open_readonly(db_path) as connection:
            connection.execute("BEGIN")
            filters = render_filters(connection, output_dir)
            start, end = filters["start_date"], filters["end_date"]
            if start is not None and end is not None and start > end:
                st.warning("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
                return
            total, = calculate_kpis(connection, **filters)
            groups = {group: calculate_kpis(connection, group_by=group, **filters)
                      for group in ("month", "category", "region")}
            events = list_events(connection, **filters)
            reconciliation = reconcile_kpis(connection, application={None: [total], **groups}, **filters)
            mismatches = {(row["group_by"], row["group"]) for row in reconciliation if row["status"] == MISMATCH}
            sql_sources = dict.fromkeys(sorted(mismatches, key=lambda pair: (pair[0] or "", pair[1] or "")), ())
            for group_by in dict.fromkeys(group_by for group_by, _ in sql_sources):
                for row in sql_kpis(connection, group_by=group_by, include_sources=True, **filters):
                    scope = group_by, row["group"]
                    if scope in sql_sources:
                        sql_sources[scope] = row["sources"]
        if version != published_output(output_dir)[1]:
            raise OutputUnavailable("Kết quả pipeline vừa thay đổi. Bấm Làm mới để đọc lần chạy mới nhất.")
    except OutputUnavailable as error:
        st.warning(str(error))
        st.code(r".\.venv\Scripts\python.exe -m src.pipeline", language="powershell")
        return
    except (OSError, sqlite3.Error):
        st.warning("Không đọc được SQLite. Hãy kiểm tra đầu ra pipeline rồi bấm Làm mới dữ liệu.")
        return
    show_dashboard(total, groups, events, reconciliation, sql_sources, filters)


if __name__ == "__main__":
    main()
