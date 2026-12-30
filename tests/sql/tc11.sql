-- Đối chiếu riêng TC11. Dữ liệu của ca này có đủ giá vốn.
WITH sales AS (
    SELECT SUM(l.qty * l.unit_price - l.discount_vnd) AS revenue,
           SUM(l.qty * l.cost) AS cost,
           COUNT(DISTINCT o.order_id) AS order_count
    FROM orders AS o
    JOIN lines AS l ON l.order_id = o.order_id
    JOIN products AS p ON p.product_id = l.product_id
    WHERE o.status = 'COMPLETED'
      AND o.date BETWEEN :start_date AND :end_date
      AND p.category = :category AND o.region = :region
), refunds AS (
    SELECT SUM(r.refund_vnd) AS amount,
           SUM(r.qty * l.cost) AS cost
    FROM returns AS r
    JOIN lines AS l ON l.line_id = r.line_id
    JOIN orders AS o ON o.order_id = l.order_id
    JOIN products AS p ON p.product_id = l.product_id
    WHERE o.status = 'COMPLETED'
      AND r.date BETWEEN :start_date AND :end_date
      AND p.category = :category AND o.region = :region
), net AS (
    SELECT COALESCE(sales.revenue, 0) - COALESCE(refunds.amount, 0) AS net_revenue_vnd,
           COALESCE(sales.cost, 0) - COALESCE(refunds.cost, 0) AS net_cost_vnd,
           sales.order_count AS completed_orders
    FROM sales CROSS JOIN refunds
)
SELECT net_revenue_vnd, net_cost_vnd, net_revenue_vnd - net_cost_vnd AS gross_profit_vnd, completed_orders
FROM net;
