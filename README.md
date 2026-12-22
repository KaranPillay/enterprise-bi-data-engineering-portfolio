# Manufacturing Performance Command Center

A portfolio demonstration by Karan Pillay, based on simulated 2026 manufacturing operations.

![Manufacturing performance dashboard](Manufacturing_Performance_Dashboard.png)

## Business problem
Manufacturing leaders need one view of throughput, equipment effectiveness, service and loss causes across four plants and three shifts. The report highlights which plants are below target and factors contributing to lost output.

## Executive findings (simulated case)
- YTD OEE is 81.7%, 3.3 percentage points below the 85% example target.
- Detroit has 76.8% OEE and 89.3% plan attainment; prioritize a plant-specific loss investigation.
- Equipment failure accounts for approximately 880 of 2,384 lost hours.
- Quality yield and on-time delivery meet their example targets overall, while Detroit trails other plants.

These are demonstration insights, not claims about any former employer. The aggregation identifies where to investigate rather than proving causation.


## Contents
- Manufacturing.pbip plus .Report and .SemanticModel folders: source-authored editable Power BI project with native visuals, Power Query M data loading, star schema and DAX.
- Manufacturing_Performance_Dashboard.png: independently rendered portfolio design preview; not a screenshot captured in Power BI Desktop.
- Manufacturing_Dashboard.html: standalone interactive design preview, without external dependencies. Open in a modern browser.
- Manufacturing_Data.csv: 3,432 synthetic shift-level records.
- Manufacturing_Theme.json: optionally import through View > Themes.
- DAX_Measures.txt: DAX reference.

## Open the Power BI project
1. Extract the complete ZIP, keeping folders together. Use a recent Power BI Desktop for Windows with Power BI project format and enhanced report format support.
2. Open Manufacturing.pbip (or Manufacturing.Report/definition.pbir).
3. Select Refresh / Apply Changes if prompted. All data is embedded in Power Query M; no credentials or external file paths are needed.
4. Verify that the default overview shows 81.7% OEE, 2,039,871 good units, 95.2% plan attainment, 98.2% quality yield and 95.5% OTD.
5. Inspect visuals, filters and formatting. Native visuals are intended to approximate the independently rendered PNG; Power BI Desktop may render type sizes, colors, and cards differently. Save as PBIX or publish from Desktop if desired.

**Validation limitation:** The report and model were authored offline as PBIP/PBIR and TMDL, using documented formats. Power BI Desktop was not available in the environment, so opening, DAX execution, refresh and actual visual rendering have not been tested in Desktop. The PNG metrics were independently calculated against the CSV.

## Model
Fact: Production (grain: work date × plant × shift; 3,432 rows).
Dimensions: Calendar, Plant, Shift; one-to-many, single-direction relationships from each dimension to Production. Data is fictional, with primary downtime cause per shift for demonstration only. Dates Jan 1 to Nov 30, 2026; Sundays have no planned production; periods filter the calendar.

## Business definitions
- Availability = run minutes / planned production minutes.
- Performance = standard cycle-time-equivalent minutes / run minutes.
- Quality yield = accepted units / total units. Rework is not separately modeled.
- OEE = availability × performance × quality yield (weighted component ratios, rather than average of shift-level OEE).
- Plan attainment = good units / planned good units.
- On-time delivery = on-time orders / total orders.
- Downtime hours = (planned production minutes - run minutes) / 60; assigned to one simulated primary cause per shift.
- OEE status = On target at >=85%, Watch at 80% to <85%, At risk below 80%. Targets are demonstration assumptions, not regulatory or company standards.
- No actual employer or customer data is included.

## Reproduce the synthetic source
From the project root: `python scripts/generate_data.py` (requires pandas and numpy). This recreates the CSV and a compact preview dataset.

## Interview talking points
- Why ratio-of-sums is preferable to averaging individual shift OEE percentages.
- How dimension filtering propagates to the fact table and why the fact grain matters.
- How component drivers, plan attainment and operational exceptions support prioritization.
- How a productionized model would incorporate downtime events, work orders, product-specific cycle standards, and incremental refresh.

## Independent SQL validation

The SQL reference query in sql/manufacturing_kpis.sql derives plant KPIs using the same weighted business definitions as the DAX model. To execute four automated data/SQL tests:

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
~~~

Tests verify shift grain, quantity and minute constraints, total reconciliation and the plant-level SQL measures. Power BI runtime verification still requires Desktop.
