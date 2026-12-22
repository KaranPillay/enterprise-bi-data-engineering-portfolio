from pathlib import Path
import csv, sqlite3, tempfile, unittest, sys, shutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pipeline import run
class PipelineTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name);self.db=self.base/'warehouse.sqlite'
  self.summary=run(self.db,self.base/'output')
 def tearDown(self):self.temp.cleanup()
 def query(self,q):
  with sqlite3.connect(self.db) as c:return c.execute(q).fetchall()
 def test_reconciliation(self):
  s=self.summary;self.assertEqual(s['bronze'],s['silver']+s['quarantine']+s['superseded']);self.assertEqual((s['bronze'],s['silver'],s['quarantine'],s['superseded']),(3078,3000,18,60))
 def test_idempotent(self):
  r=run(self.db,self.base/'output');self.assertEqual(r,self.summary);self.assertEqual(self.query('SELECT COUNT(*) FROM fact_sales'),[(3000,)]);self.assertEqual(self.query('SELECT COUNT(*) FROM etl_run_audit'),[(1,)])
 def test_business_keys_and_integrity(self):
  self.assertEqual(self.query('PRAGMA integrity_check'),[('ok',)]);self.assertEqual(self.query('PRAGMA foreign_key_check'),[])
  self.assertEqual(self.query('SELECT COUNT(*) FROM (SELECT entity,order_id,line_no,COUNT(*) n FROM fact_sales GROUP BY 1,2,3 HAVING n>1)'),[(0,)])
 def test_money_reconciles(self):
  self.assertEqual(self.query('SELECT SUM(revenue_usd_cents)-SUM(cost_usd_cents)-SUM(gross_profit_usd_cents) FROM fact_sales'),[(0,)])
  self.assertEqual(self.query('SELECT SUM(revenue_usd_cents) FROM fact_sales'),[(207611793,)])
  self.assertAlmostEqual(self.query('SELECT SUM(revenue_usd) FROM gold_sales_by_entity')[0][0],2076117.93,places=2)
  self.assertAlmostEqual(self.query('SELECT SUM(revenue_usd) FROM gold_sales_by_category')[0][0],2076117.93,places=2)
 def test_latest_source_revision_wins(self):
  rows=self.query("SELECT updated_at FROM silver_orders WHERE order_id='ORD-00011'");self.assertEqual(len(rows),3);self.assertTrue(all(r[0].endswith('T18:00:00') for r in rows))
  self.assertEqual(self.summary['dedup_dispositions'],{'EXACT_REPEAT':30,'SUPERSEDED_UPDATE':30})
 def test_quality_reasons(self):
  self.assertEqual(set(self.summary['reject_reasons'].values()),{3});self.assertEqual(len(self.summary['reject_reasons']),6)
 def test_bad_reference_rejected_before_mutation(self):
  dest=self.base/'raw';shutil.copytree(ROOT/'data'/'raw',dest);(dest/'fx_rates.csv').write_text('currency,usd_per_unit\nUSD,1\nGBP,0\nEUR,1.09\n')
  with self.assertRaises(ValueError):run(self.db,self.base/'output',dest)
  self.assertEqual(self.query('SELECT COUNT(*) FROM fact_sales'),[(3000,)])
if __name__=='__main__':unittest.main()
