-- Row accountability. Every source record must have an explicit disposition.
SELECT batch_id, source_rows, accepted_rows, quarantined_rows, superseded_rows,
 source_rows - accepted_rows - quarantined_rows - superseded_rows AS unexplained_rows
FROM etl_run_audit;
-- Entity revenue and gross margin in common reporting currency.
SELECT entity,month,revenue_usd,gross_profit_usd,ROUND(100*gross_margin,2) AS gross_margin_pct
FROM gold_sales_by_entity ORDER BY revenue_usd DESC;
-- Category contribution to revenue.
SELECT category,revenue_usd,gross_profit_usd,
 ROUND(100*revenue_usd/(SELECT SUM(revenue_usd) FROM gold_sales_by_category),2) AS revenue_share_pct
FROM gold_sales_by_category ORDER BY revenue_usd DESC;
-- Quarantine reasons for remediation.
SELECT failure_reason,COUNT(*) AS rejected_rows FROM quality_quarantine GROUP BY 1 ORDER BY rejected_rows DESC;
-- Source row lineage for fact records.
SELECT f.entity,f.order_id,f.line_no,b.source_file,b.source_row,s.updated_at,f.revenue_usd_cents/100.0 AS revenue_usd
FROM fact_sales f JOIN silver_orders s USING(entity,order_id,line_no)
JOIN bronze_orders b ON s.record_id=b.record_id
ORDER BY f.entity,f.order_id LIMIT 25;
