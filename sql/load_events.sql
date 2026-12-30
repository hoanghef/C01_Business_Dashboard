INSERT INTO fact_events (
    event_id, event_type, event_date, order_id, line_id, return_id,
    category, region, revenue_vnd
)
SELECT 'SALE:' || l.line_id, 'SALE', o.date, o.order_id, l.line_id, NULL,
       p.category, o.region, l.qty * l.unit_price - l.discount_vnd
FROM lines AS l
JOIN orders AS o ON o.order_id = l.order_id
JOIN products AS p ON p.product_id = l.product_id
WHERE o.status = 'COMPLETED'
UNION ALL
SELECT 'RETURN:' || r.return_id, 'RETURN', r.date, o.order_id, l.line_id, r.return_id,
       p.category, o.region, -r.refund_vnd
FROM returns AS r
JOIN lines AS l ON l.line_id = r.line_id
JOIN orders AS o ON o.order_id = l.order_id
JOIN products AS p ON p.product_id = l.product_id
WHERE o.status = 'COMPLETED';
