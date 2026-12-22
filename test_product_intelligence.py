from pathlib import Path
import unittest,sqlite3,pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parents[1]
class ProductTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.product=pd.read_csv(ROOT/'data/Product.csv')
  cls.sales=pd.read_csv(ROOT/'data/SalesMonthly.csv')
  cls.inv=pd.read_csv(ROOT/'data/InventoryMonthly.csv')
  cls.result=pd.read_csv(ROOT/'data/Product_Intelligence_Current.csv')
  con=sqlite3.connect(':memory:')
  for n,df in [('Product',cls.product),('SalesMonthly',cls.sales),('InventoryMonthly',cls.inv)]:df.to_sql(n,con,index=False)
  cls.sql=pd.read_sql_query((ROOT/'sql/product_intelligence.sql').read_text(),con);con.close()
 def test_unique_grain(self):
  self.assertEqual(len(self.product),360);self.assertEqual(len(self.sales),8640);self.assertEqual(len(self.inv),8640)
  self.assertFalse(self.sales.duplicated(['Item','MonthStart']).any())
  self.assertFalse(self.inv.duplicated(['Item','MonthStart']).any())
 def test_reference_integrity(self):
  self.assertTrue(set(self.sales.Item).issubset(set(self.product.Item)))
  self.assertTrue(set(self.inv.Item).issubset(set(self.product.Item)))
 def test_net_units(self):self.assertTrue((self.sales.GrossUnits-self.sales.ReturnedUnits==self.sales.NetUnits).all())
 def test_query_reconciles_pandas(self):
  a=self.result.sort_values('Item');b=self.sql.sort_values('Item');self.assertEqual(a.Item.tolist(),b.Item.tolist())
  for col in ['NetRevenue','PriorRevenue','NetCOGS','GrossProfit','RealizedGM','TheoreticalGM','GMROI','WeeksSupply','InventoryValue','ReturnRate','ASP','MarginGap']:
   np.testing.assert_allclose(a[col],b[col],rtol=1e-6,atol=1e-5)
  self.assertEqual(a.Signal.tolist(),b.Signal.tolist())
 def test_executive_totals(self):
  self.assertAlmostEqual(self.result.NetRevenue.sum(),self.sales.loc[self.sales.MonthStart>='2025-12-01','NetRevenue'].sum(),places=2)
  self.assertEqual(int((self.result.RealizedGM<.2).sum()),61);self.assertEqual(int((self.result.Signal=='Margin + stock risk').sum()),8)
 def test_inventory_snapshot_not_sum(self):
  self.assertAlmostEqual(self.result.InventoryValue.sum(),self.inv.loc[self.inv.MonthStart=='2026-11-01','InventoryValue'].sum(),places=2)
  self.assertAlmostEqual(self.result.AvgInventoryValue.sum(),self.inv.loc[self.inv.MonthStart>='2025-12-01','InventoryValue'].sum()/12,places=2)
if __name__=='__main__':unittest.main()
