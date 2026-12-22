from pathlib import Path
import unittest, sqlite3,pandas as pd
ROOT=Path(__file__).resolve().parents[1]
class ManufacturingTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=pd.read_csv(ROOT/'Manufacturing_Data.csv')
  c=sqlite3.connect(':memory:');cls.d.to_sql('Production',c,index=False)
  cls.sql=pd.read_sql_query((ROOT/'sql/manufacturing_kpis.sql').read_text(),c);c.close()
 def test_grain(self):
  self.assertEqual(len(self.d),3432);self.assertFalse(self.d.duplicated(['Date','PlantKey','ShiftKey']).any())
 def test_units_and_minutes(self):
  d=self.d
  self.assertTrue((d.GoodUnits<=d.TotalUnits).all())
  self.assertTrue((d.RunMinutes<=d.PlannedMinutes).all())
  self.assertTrue((d.RunMinutes+d.DowntimeMinutes==d.PlannedMinutes).all())
  self.assertTrue((d.OnTimeOrders<=d.Orders).all())
 def test_executive_reconciliation(self):
  d=self.d
  oee=(d.RunMinutes.sum()/d.PlannedMinutes.sum())*(d.IdealMinutes.sum()/d.RunMinutes.sum())*(d.GoodUnits.sum()/d.TotalUnits.sum())
  self.assertAlmostEqual(oee,.817384,places=6)
  self.assertEqual(d.GoodUnits.sum(),2039871)
  self.assertAlmostEqual(d.GoodUnits.sum()/d.PlanUnits.sum(),.952131,places=6)
 def test_sql_plant_metrics(self):
  for _,row in self.sql.iterrows():
   d=self.d[self.d.Plant==row.Plant]
   self.assertAlmostEqual(row.OEE,(d.RunMinutes.sum()/d.PlannedMinutes.sum())*(d.IdealMinutes.sum()/d.RunMinutes.sum())*(d.GoodUnits.sum()/d.TotalUnits.sum()),places=8)
  self.assertEqual(self.sql.iloc[0].Plant,'Phoenix');self.assertEqual(self.sql.iloc[-1].Plant,'Detroit')
if __name__=='__main__':unittest.main()
