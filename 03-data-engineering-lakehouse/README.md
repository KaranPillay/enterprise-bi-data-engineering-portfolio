# Multi-Entity Sales Data Platform | Medallion Architecture

**Data engineering case study — Karan Pillay.** An executable local reference implementation that converts three fictional ERP sales exports with different schemas and currencies into a governed, reconciled reporting model.

![Data engineering architecture](Data_Engineering_Architecture.png)

## Business problem

A multi-entity business needs consolidated sales, cost, gross profit and volume reporting. Regional exports use different column names, local currencies and record update patterns. Duplicates and invalid records must not silently alter group-level metrics. Finance needs a clear audit trail from aggregated sales back to source order lines.

## Implemented architecture

~~~
Raw CSVs (three source-specific schemas) + product master + FX references
        ↓
Bronze: source filename + row number + raw JSON payload + canonical fields
        ↓
Silver: parse, validate, quarantine, latest-update deduplication,
        customer/product/entity/date dimensions, currency validation
        ↓
Gold: fact_sales + entity/month and category/month SQL marts
        ↓
BI-ready CSVs, run audit, quality exceptions, reproducible tests
~~~

The executable implementation uses Python's standard library and SQLite. This is a local medallion-pattern reference, not a deployed Microsoft Fabric workspace or Azure Data Factory solution.

## Results from executed sample batch

| Control | Value |
|---|---:|
| Incoming records from 3 fictional entities | 3,078 |
| Accepted unique order lines | 3,000 |
| Exact repeats | 30 |
| Superseded revisions | 30 |
| Quarantined invalid records | 18 |
| Unexplained records | 0 |
| Accepted units | 16,682 |
| USD revenue | $2,076,117.93 |
| USD gross profit | $900,620.78 |
| Automated tests | 7 passed |

The quarantine is intentionally populated with six simulated error types: invalid quantity, price and date; unknown product; unsupported currency; missing customer. Each has three rows. All are excluded from the gold facts while preserving source lineage.

## Run locally

Requires Python 3.10+ (standard library only for core pipeline). From this folder:

~~~bash
python generate_feeds.py
python pipeline.py
python -m unittest discover -s tests -v
~~~

The first command deterministically generates synthetic files. The second writes output/analytics.sqlite, gold CSVs, quality and dedup audit extracts, and a JSON summary. The third verifies seven controls. The same batch hash can be rerun without duplicating facts or audit rows. Use python pipeline.py --help for configurable output paths.

The optional architecture image renderer requires Pillow and suitable system fonts.

## Technical decisions and tradeoffs

1. **Canonical grain:** (entity, order_id, line_no) prevents duplicate order IDs across regions and makes line-level reconciliation possible.
2. **Raw lineage:** keep each original payload with source file, source row and record ID. The silver row retains its winning bronze record; duplicates have a kept-record reference.
3. **Deduplication:** newest valid source updated_at wins. If equal, deterministic record ID breaks ties. Repeat versus superseded rows are audited separately. Invalid updates are quarantined rather than replacing the last valid version.
4. **Money:** integer cents and Decimal conversion for deterministic arithmetic. A synthetic fixed FX rate converts local unit price × quantity to USD, rounded at the line level. Cost is a simulated USD standard cost.
5. **Quality gates:** normalize variants, parse types, validate reference data, reject missing customers and invalid currency/quantity/price/date, check key uniqueness and foreign keys.
6. **Atomic refresh:** controlled full-snapshot rebuild inside a single transaction. A SHA-256 content-derived batch identifier supports rerun reconciliation. The design is idempotent for the identical source snapshot; it does not implement incremental CDC.
7. **Gold marts:** SQL views aggregate from the same canonical fact, reducing inconsistent business definitions.

## Data model

| Table | Grain / key |
|---|---|
| bronze_orders | source file + row / record_id |
| quality_quarantine | rejected source record_id, failure reason |
| dedup_audit | duplicate or superseded record_id, winning record_id and disposition |
| silver_orders | one valid canonical entity/order/line; bronze lineage |
| dim_product | product_id, category, description, standard cost in cents |
| dim_entity | entity, base currency |
| dim_customer | entity + fictional customer ID (no PII) |
| dim_date | order date |
| dim_fx | reporting currency conversion reference |
| fact_sales | accepted entity/order/line; quantity, revenue, COGS, gross profit |
| gold_sales_by_entity | entity × month |
| gold_sales_by_category | category × month |
| etl_run_audit | unique batch hash, input/accepted/excluded counts, revenue, reconciliation |

The fact references the curated Silver key, whose product/customer/date/entity/FX relationships enforce validity. In a production dimensional warehouse, enforce corresponding direct dimensional keys in the gold model and consider surrogate keys, slowly changing dimensions and a governed calendar.

## SQL exploration

Use sql/analytics_queries.sql with SQLite to explore reporting, row accountability, category contribution, failure reasons and source lineage. The exported CSVs can also be consumed by Power BI.

## Proposed cloud deployment (conceptual)

| Local prototype | Production mapping |
|---|---|
| ERP CSV extracts | SFTP, enterprise APIs, governed landing zone |
| Python batch | Azure Data Factory or Fabric Data Pipeline |
| Bronze / Silver tables | OneLake Lakehouse with Delta tables and governed schemas |
| Gold fact and views | Fabric Warehouse or curated Gold Lakehouse |
| Gold consumes USD monetary values | Managed FX table, effective dates, precision policy |
| SQL reports / CSVs | Certified Power BI semantic model, RLS, incremental refresh |
| Audit and tests | Pipeline metrics, alerting, retry policy, schema contracts, data catalog |

Cloud deployment, security configuration, SLAs, CDC and monitoring orchestration are future implementation work; the portfolio does not claim they were deployed. No access tokens, connection strings or private data are needed.

## Further production hardening

- Immutable append-only Bronze with source-file hashes and retention; incremental MERGE with source update watermarks and late-arrival handling.
- Decimal data types in target warehouse; governed daily FX rates, effective-dated standard/actual costs, returns and credit memos.
- Quarantine remediation workflow and replay; fail the batch or alert on agreed rejection thresholds.
- Enterprise security, access control, service identities, secret vault and lineage/catalog.
- CI/CD, environment-specific configuration, integration tests, volume/performance tests, source contracts, retry recovery and alert thresholds.

No actual companies, customers, or proprietary data are represented.
