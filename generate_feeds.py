"""Generate three fictional ERP-style feeds; no customer names or real company data."""
from pathlib import Path
import csv,random,datetime
ROOT=Path(__file__).resolve().parent
RAW=ROOT/'data'/'raw';RAW.mkdir(parents=True,exist_ok=True)
rng=random.Random(73)
def write(path,rows):
 with path.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
products=[{'product_id':f'P{i:03}','category':['Engine','Brakes','Electrical','Suspension','Cooling'][i%5],'description':f'Component {i:03}','standard_cost_usd':f'{rng.uniform(5,145):.2f}'} for i in range(1,121)]
write(RAW/'product_master.csv',products)
entities=[('NORTH_AMERICA','USD',1.00),('UNITED_KINGDOM','GBP',1.27),('EUROPE','EUR',1.09)]
write(RAW/'fx_rates.csv',[{'currency':c,'usd_per_unit':r} for _,c,r in entities])
for ix,(entity,currency,fx) in enumerate(entities):
 rows=[]
 for i in range(1,1001):
  p=rng.choice(products);dt=datetime.date(2026,11,rng.randint(1,30))
  row={'entity':entity,'order_id':f'ORD-{i:05}','line_no':1,'order_date':str(dt),'updated_at':str(dt)+'T12:00:00','product_id':p['product_id'],'customer_id':f'C{rng.randint(1,250):04}','quantity':rng.randint(1,10),'unit_price':round(float(p['standard_cost_usd'])/fx*rng.uniform(1.25,2.3),2),'currency':currency}
  rows.append(row)
 for i in range(10):rows.append(dict(rows[i])) # exact repeats
 for i in range(10,20):r=dict(rows[i]);r['updated_at']=r['order_date']+'T18:00:00';r['quantity']+=2;rows.append(r) # latest updates
 for i,key,bad in [(20,'quantity',-3),(21,'unit_price','bad'),(22,'order_date','2026-99-99'),(23,'product_id','UNKNOWN'),(24,'currency','ZZZ'),(25,'customer_id','')]:
  r=dict(rows[i]);r['order_id']=f'ERR-{i:03}';r[key]=bad;rows.append(r)
 if ix==0:write(RAW/'north_america.csv',rows)
 if ix==1:
  names={'entity':'company','order_id':'document_no','line_no':'line','order_date':'posting_date','updated_at':'last_modified','product_id':'item_no','customer_id':'account_no','quantity':'qty','unit_price':'sell_price','currency':'currency_code'}
  write(RAW/'united_kingdom.csv',[{names[k]:v for k,v in r.items()} for r in rows])
 if ix==2:
  names={'entity':'entity_code','order_id':'sales_order','line_no':'position','order_date':'transaction_date','updated_at':'modified_timestamp','product_id':'sku','customer_id':'buyer_code','quantity':'units','unit_price':'price_local','currency':'iso_currency'}
  write(RAW/'europe.csv',[{names[k]:v for k,v in r.items()} for r in rows])
print('Generated 3,078 order-line source records, 120 products and 3 illustrative FX rates.')
