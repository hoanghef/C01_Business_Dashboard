SELECT CASE :grain WHEN 'month' THEN substr(event_date, 1, 7) ELSE event_date END AS period,
       SUM(revenue_vnd) AS net_revenue_vnd
FROM fact_events
WHERE :grain IN ('day', 'month')
  AND (:start_date IS NULL OR event_date >= :start_date)
  AND (:end_date IS NULL OR event_date <= :end_date)
  AND (:category IS NULL OR category = :category)
  AND (:region IS NULL OR region = :region)
  AND (:order_id IS NULL OR order_id = :order_id)
GROUP BY period
ORDER BY period;
