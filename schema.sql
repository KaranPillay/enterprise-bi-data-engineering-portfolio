PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS bronze_orders (
  record_id TEXT PRIMARY KEY, source_file TEXT NOT NULL, source_row INTEGER NOT NULL,
  entity TEXT, order_id TEXT, line_no TEXT, order_date TEXT, updated_at TEXT,
  product_id TEXT, customer_id TEXT, quantity TEXT, unit_price TEXT, currency TEXT,
  raw_payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_product (
  product_id TEXT PRIMARY KEY, category TEXT NOT NULL, description TEXT NOT NULL,
  standard_cost_cents INTEGER NOT NULL CHECK(standard_cost_cents>=0)
);
CREATE TABLE IF NOT EXISTS dim_entity (entity TEXT PRIMARY KEY, currency TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dim_customer (
  entity TEXT NOT NULL, customer_id TEXT NOT NULL, PRIMARY KEY(entity, customer_id),
  FOREIGN KEY (entity) REFERENCES dim_entity(entity)
);
CREATE TABLE IF NOT EXISTS dim_date (date_key TEXT PRIMARY KEY, year INTEGER, month INTEGER, day INTEGER);
CREATE TABLE IF NOT EXISTS dim_fx (currency TEXT PRIMARY KEY, usd_per_unit TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS silver_orders (
  entity TEXT NOT NULL, order_id TEXT NOT NULL, line_no INTEGER NOT NULL,
  order_date TEXT NOT NULL, updated_at TEXT NOT NULL, product_id TEXT NOT NULL,
  customer_id TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>0),
  unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents>=0), currency TEXT NOT NULL,
  record_id TEXT NOT NULL UNIQUE,
  PRIMARY KEY(entity,order_id,line_no), FOREIGN KEY(record_id) REFERENCES bronze_orders(record_id),
  FOREIGN KEY(product_id) REFERENCES dim_product(product_id),
  FOREIGN KEY(entity) REFERENCES dim_entity(entity),
  FOREIGN KEY(entity,customer_id) REFERENCES dim_customer(entity,customer_id),
  FOREIGN KEY(order_date) REFERENCES dim_date(date_key),
  FOREIGN KEY(currency) REFERENCES dim_fx(currency)
);
CREATE TABLE IF NOT EXISTS quality_quarantine (
  record_id TEXT PRIMARY KEY, failure_reason TEXT NOT NULL,
  FOREIGN KEY(record_id) REFERENCES bronze_orders(record_id)
);
CREATE TABLE IF NOT EXISTS dedup_audit (
  record_id TEXT PRIMARY KEY, kept_record_id TEXT NOT NULL, disposition TEXT NOT NULL,
  FOREIGN KEY(record_id) REFERENCES bronze_orders(record_id),
  FOREIGN KEY(kept_record_id) REFERENCES bronze_orders(record_id)
);
CREATE TABLE IF NOT EXISTS fact_sales (
  entity TEXT NOT NULL, order_id TEXT NOT NULL, line_no INTEGER NOT NULL,
  order_date TEXT NOT NULL, product_id TEXT NOT NULL, customer_id TEXT NOT NULL,
  quantity INTEGER NOT NULL, revenue_usd_cents INTEGER NOT NULL, cost_usd_cents INTEGER NOT NULL,
  gross_profit_usd_cents INTEGER NOT NULL,
  PRIMARY KEY(entity,order_id,line_no),
  FOREIGN KEY(entity,order_id,line_no) REFERENCES silver_orders(entity,order_id,line_no)
);
CREATE TABLE IF NOT EXISTS etl_run_audit (
  batch_id TEXT PRIMARY KEY, source_rows INTEGER NOT NULL, accepted_rows INTEGER NOT NULL,
  quarantined_rows INTEGER NOT NULL, superseded_rows INTEGER NOT NULL, revenue_usd_cents INTEGER NOT NULL,
  reconciliation_status TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS gold_sales_by_entity AS
 SELECT entity,substr(order_date,1,7) AS month,COUNT(*) AS order_lines,SUM(quantity) AS units,
 SUM(revenue_usd_cents)/100.0 AS revenue_usd,SUM(cost_usd_cents)/100.0 AS cogs_usd,
 SUM(gross_profit_usd_cents)/100.0 AS gross_profit_usd,
 CAST(SUM(gross_profit_usd_cents) AS REAL)/NULLIF(SUM(revenue_usd_cents),0) AS gross_margin
 FROM fact_sales GROUP BY entity,substr(order_date,1,7);
CREATE VIEW IF NOT EXISTS gold_sales_by_category AS
 SELECT p.category,substr(f.order_date,1,7) AS month,COUNT(*) AS order_lines,SUM(f.quantity) AS units,
 SUM(f.revenue_usd_cents)/100.0 AS revenue_usd,SUM(f.gross_profit_usd_cents)/100.0 AS gross_profit_usd
 FROM fact_sales f JOIN dim_product p ON f.product_id=p.product_id GROUP BY p.category,substr(f.order_date,1,7);
