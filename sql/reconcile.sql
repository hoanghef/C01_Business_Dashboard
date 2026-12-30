-- KPI đối soát tính trực tiếp từ bốn bảng sạch.
WITH sales AS (
    SELECT o.date AS event_date, p.category, o.region, o.order_id,
           l.line_id, NULL AS return_id, o.order_id AS completed_order,
           l.qty * l.unit_price - l.discount_vnd AS revenue_vnd,
           l.qty * l.cost AS cost_vnd
    FROM orders AS o
    JOIN lines AS l ON l.order_id = o.order_id
    JOIN products AS p ON p.product_id = l.product_id
    WHERE o.status = 'COMPLETED'
), refunds AS (
    SELECT r.date, p.category, o.region, o.order_id, l.line_id, r.return_id, NULL,
           -r.refund_vnd, -(r.qty * l.cost)
    FROM returns AS r
    JOIN lines AS l ON l.line_id = r.line_id
    JOIN orders AS o ON o.order_id = l.order_id
    JOIN products AS p ON p.product_id = l.product_id
    WHERE o.status = 'COMPLETED'
), contributions AS (
    SELECT * FROM sales
    UNION ALL
    SELECT * FROM refunds
), scoped AS (
    SELECT *, CASE :group_by
           WHEN 'month' THEN substr(event_date, 1, 7)
           WHEN 'category' THEN category
           WHEN 'region' THEN region END AS scope
    FROM contributions
    WHERE (:start_date IS NULL OR event_date >= :start_date)
      AND (:end_date IS NULL OR event_date <= :end_date)
      AND (:categories IS NULL OR category IN (SELECT value FROM json_each(:categories)))
      AND (:regions IS NULL OR region IN (SELECT value FROM json_each(:regions)))
), aggregates AS (
    SELECT scope, SUM(revenue_vnd) AS revenue, SUM(cost_vnd) AS cost,
           COUNT(DISTINCT completed_order) AS orders,
           COUNT(*) AS events, COUNT(*) - COUNT(cost_vnd) AS missing,
           CASE WHEN :include_sources THEN json_group_array(json_object(
               'event_date', event_date, 'order_id', order_id, 'line_id', line_id,
               'return_id', return_id, 'category', category, 'region', region,
               'revenue_vnd', revenue_vnd, 'cost_vnd', cost_vnd
           ) ORDER BY event_date, line_id, return_id) END AS sources_json
    FROM scoped
    GROUP BY scope
), scopes AS (
    SELECT NULL AS scope WHERE :group_by = 'total'
    UNION
    SELECT substr(date, 1, 7) FROM calendar
    WHERE :group_by = 'month'
      AND (:start_date IS NULL OR date >= :start_date)
      AND (:end_date IS NULL OR date <= :end_date)
    UNION
    SELECT scope FROM aggregates
)
SELECT s.scope AS "group", COALESCE(a.revenue, 0) AS net_revenue_vnd,
       CASE WHEN COALESCE(a.missing, 0) = 0 THEN COALESCE(a.cost, 0) END AS net_cost_vnd,
       CASE WHEN COALESCE(a.missing, 0) = 0 THEN COALESCE(a.revenue, 0) - COALESCE(a.cost, 0) END
           AS gross_profit_vnd,
       COALESCE(a.orders, 0) AS completed_orders, COALESCE(a.events, 0) AS event_count,
       COALESCE(a.missing, 0) AS missing_cost_events,
       CASE WHEN a.events IS NULL THEN 'EMPTY' WHEN a.missing > 0 THEN 'MISSING_COST' ELSE 'OK' END AS status,
       a.sources_json
FROM scopes AS s
LEFT JOIN aggregates AS a ON a.scope IS s.scope
ORDER BY s.scope;
