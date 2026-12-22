-- SQLite reference query, one row per SKU for the 12 months ended November 2026.
-- Staging tables imported from data/*.csv, no previous-employer information.
WITH current_sales AS (
 SELECT Item, SUM(GrossUnits) AS GrossUnits, SUM(ReturnedUnits) AS ReturnedUnits,
        SUM(NetUnits) AS NetUnits, SUM(NetRevenue) AS NetRevenue, SUM(NetCOGS) AS NetCOGS
 FROM SalesMonthly WHERE MonthStart BETWEEN '2025-12-01' AND '2026-11-01' GROUP BY Item
), prior_sales AS (
 SELECT Item, SUM(NetRevenue) AS PriorRevenue
 FROM SalesMonthly WHERE MonthStart BETWEEN '2024-12-01' AND '2025-11-01' GROUP BY Item
), average_inventory AS (
 SELECT Item, SUM(InventoryValue)/12.0 AS AvgInventoryValue
 FROM InventoryMonthly WHERE MonthStart BETWEEN '2025-12-01' AND '2026-11-01' GROUP BY Item
), current_inventory AS (
 SELECT Item, QOH, InventoryValue FROM InventoryMonthly WHERE MonthStart='2026-11-01'
), metrics AS (
 SELECT p.Item, p.Description, p.Category, p.Brand,
        cs.NetRevenue, ps.PriorRevenue, cs.NetUnits, cs.GrossUnits, cs.ReturnedUnits,
        cs.NetCOGS, cs.NetRevenue-cs.NetCOGS AS GrossProfit,
        (cs.NetRevenue-cs.NetCOGS)/NULLIF(cs.NetRevenue,0) AS RealizedGM,
        (p.CurrentRetail-p.CurrentCost)/NULLIF(p.CurrentRetail,0) AS TheoreticalGM,
        cs.NetRevenue/NULLIF(ps.PriorRevenue,0)-1 AS Growth,
        ci.QOH, ci.InventoryValue, ai.AvgInventoryValue,
        (cs.NetRevenue-cs.NetCOGS)/NULLIF(ai.AvgInventoryValue,0) AS GMROI,
        ci.QOH/NULLIF(cs.NetUnits/52.0,0) AS WeeksSupply,
        CAST(cs.ReturnedUnits AS REAL)/NULLIF(cs.GrossUnits,0) AS ReturnRate,
        cs.NetRevenue/NULLIF(cs.NetUnits,0) AS ASP
 FROM Product p
 LEFT JOIN current_sales cs USING (Item) LEFT JOIN prior_sales ps USING (Item)
 LEFT JOIN average_inventory ai USING (Item) LEFT JOIN current_inventory ci USING (Item)
)
SELECT *,
       10000*(RealizedGM-TheoreticalGM) AS MarginGap,
       CASE
           WHEN RealizedGM IS NULL THEN 'Insufficient data'
           WHEN RealizedGM<0.20 AND WeeksSupply>16 THEN 'Margin + stock risk'
           WHEN RealizedGM<0.20 THEN 'Margin review'
           WHEN WeeksSupply>16 THEN 'Inventory review'
           WHEN GMROI>=3 AND Growth>0.10 THEN 'Growth opportunity'
           ELSE 'Monitor'
       END AS Signal
FROM metrics ORDER BY Item;
