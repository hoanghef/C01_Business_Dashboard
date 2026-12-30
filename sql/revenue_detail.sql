SELECT event_id, event_type, event_date, order_id, line_id, return_id,
       category, region, revenue_vnd
FROM fact_events
WHERE (:start_date IS NULL OR event_date >= :start_date)
  AND (:end_date IS NULL OR event_date <= :end_date)
  AND (:category IS NULL OR category = :category)
  AND (:region IS NULL OR region = :region)
  AND (:order_id IS NULL OR order_id = :order_id)
ORDER BY event_date, event_type DESC, event_id;
