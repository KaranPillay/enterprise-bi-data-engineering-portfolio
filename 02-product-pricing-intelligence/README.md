# Product & Pricing Intelligence | Executive Overview

**Senior-level BI case study — Karan Pillay.** Simulated commercial portfolio: 360 SKUs, six categories, five brands, 24 months of sales and inventory history (December 2024–November 2026).

![Product and Pricing Intelligence](Product_Pricing_Intelligence.png)

## Business problem and design decisions

Executives and category managers need more than top-line revenue: pricing realization, cost pressure, stock exposure and product productivity should be assessed together. This solution separates transaction-period measures from current master-data measures, prevents double-counting inventory snapshots and surfaces SKU-level actions.

The reporting date is fixed to November 30, 2026. The L12M comparison is December 2025–November 2026 versus December 2024–November 2025. Category and brand filters slice the same semantic model. Dollar values are synthetic USD.

## Executive findings (simulation)

- L12M net revenue is **$13.37M**, up **7.0%** from the prior L12M; gross profit is **$4.25M** and realized gross margin is **31.8%**.
- Closing inventory is **$1.70M**. Annual GP divided by average monthly inventory at cost produces **2.45× GMROI**.
- **61 SKUs** deliver realized margins below 20%; **8** also hold more than 16 weeks of supply (about **$96K** in closing inventory).
- SKU-0089 has 15.7% realized GM and 26.9 weeks of supply, making it a repricing/replenishment investigation candidate.
- SKU-0186 has negative realized margin (−2.0%) and 16.9 weeks of supply; examine discount, vendor cost, planned demand and return patterns before action.

The output is a decision-support signal, not a causal diagnosis. Thresholds and interventions should be reviewed with business owners; no real-company figures or proprietary reports are included.

## Solution architecture

```
Product master (one row / SKU) ──┐
Calendar (one row / month) ──────┼── SalesMonthly (SKU × month)
                                └── InventoryMonthly (SKU × month)
                                      ↓
                 Power Query → semantic model → DAX → native Power BI visuals
                                      ↓
                       Portfolio signal + executive exceptions
```

Both dimensions filter both facts with one-to-many, single-direction relationships. Monthly inventories are semi-additive over time: closing value is the November snapshot; average inventory is the average of 12 monthly values. Sales measures are calculated from sums, not averages of SKU ratios.

## Data dictionary and KPI logic

| Source | Grain | Main fields |
|---|---|---|
| Product.csv | SKU | description, brand, category, prior/current retail and unit cost |
| SalesMonthly.csv | SKU × month | gross units, returned units, net units, net revenue, net COGS |
| InventoryMonthly.csv | SKU × month | QOH and inventory value at cost |
| Calendar.csv | month | month label, sortable month, year |
| Product_Intelligence_Current.csv | SKU at reporting date | derived current/prior metrics, GMROI, risk signal (Python / SQL comparable output) |

| Metric | Calculation |
|---|---|
| Revenue growth | current L12M revenue / prior L12M revenue − 1 |
| Realized ASP | net revenue / net units |
| Realized GM % | (net revenue − net COGS) / net revenue |
| Theoretical GM % | (current retail − current unit cost) / current retail (SKU only) |
| Margin gap (bps) | 10,000 × (realized GM − theoretical GM) |
| Return rate | returned units / gross units |
| GMROI | L12M gross profit / average monthly inventory at cost |
| Inventory turns | L12M COGS / average monthly inventory at cost |
| Weeks supply | November QOH / (L12M net units / 52) |

Risk signals, in priority order: margin <20% plus WOS >16; margin <20%; WOS >16; GMROI ≥3 and revenue growth >10%; otherwise monitor.

## Reproduce and verify

- Install Python dependencies: `python -m pip install -r requirements.txt`.
- Regenerate data: `python scripts/generate_product_data.py`.
- Test: `python -m unittest discover -s tests -v`. Six tests compare SQL results with independent pandas calculations and verify grain, referential integrity, unit reconciliation, executive totals, and inventory snapshot semantics.
- Rebuild preview: `python scripts/render_product_dashboard.py`.
- The SQL source is in `sql/product_intelligence.sql`. It can be executed after importing the four CSV tables; the test suite loads them into an in-memory SQLite database automatically.

## Power BI project

Open `ProductIntelligence.pbip` with a recent Power BI Desktop version supporting PBIP/PBIR. Select Refresh / Apply if needed; the model imports embedded synthetic data via Power Query M. No external credentials or paths are necessary. The `.Report` and `.SemanticModel` directories must remain beside the project file. The DAX definitions are available in `DAX_Measures.txt`.

The PNG/JPEG is an independently rendered design preview, not an actual Power BI screenshot. The native report is source-authored with editable visuals and may render differently. Power BI Desktop execution, refresh and native visual rendering have not been tested here; verify before presenting the report as live. The dataset and calculations were tested locally using SQL and Python. Conditional formatting, quadrant reference lines and presentation detail in the preview may need refinement in Desktop.

## Production considerations and interview talking points

- Realized ASP vs. current retail is not equivalent to a historical discount rate without historical list-price data by transaction.
- In production, use transaction-line and price/cost-effective-date histories, returns/credits, refresh-date logic, supplier lead time, service level, demand variability and currency normalization.
- Replace the static L12M date with a governed as-of parameter and measures with explicit date-filter semantics.
- Snapshot inventory is not additive over time; avoid multiplying QOH or values by month count.
- Evaluate pricing elasticity, minimum order quantities and stock obsolescence; avoid automatically repricing or discontinuing a product solely because a threshold fires.
