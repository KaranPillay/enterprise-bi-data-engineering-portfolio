-- Weighted component ratios from the synthetic shift-level Production input.
WITH grouped AS (
 SELECT Plant, SUM(PlannedMinutes) AS PlannedMinutes,
 SUM(RunMinutes) AS RunMinutes, SUM(IdealMinutes) AS IdealMinutes,
 SUM(TotalUnits) AS TotalUnits, SUM(GoodUnits) AS GoodUnits, SUM(PlanUnits) AS PlanUnits,
 SUM(Orders) AS Orders, SUM(OnTimeOrders) AS OnTimeOrders,
 SUM(DowntimeMinutes) AS DowntimeMinutes
 FROM Production GROUP BY Plant
)
SELECT Plant,
 CAST(RunMinutes AS REAL)/NULLIF(PlannedMinutes,0) AS Availability,
 IdealMinutes/NULLIF(RunMinutes,0) AS Performance,
 CAST(GoodUnits AS REAL)/NULLIF(TotalUnits,0) AS QualityYield,
 (CAST(RunMinutes AS REAL)/NULLIF(PlannedMinutes,0)) *
 (IdealMinutes/NULLIF(RunMinutes,0)) *
 (CAST(GoodUnits AS REAL)/NULLIF(TotalUnits,0)) AS OEE,
 GoodUnits,
 CAST(GoodUnits AS REAL)/NULLIF(PlanUnits,0) AS PlanAttainment,
 CAST(OnTimeOrders AS REAL)/NULLIF(Orders,0) AS OTD,
 DowntimeMinutes/60.0 AS DowntimeHours
FROM grouped ORDER BY OEE DESC;
