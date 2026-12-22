"""Run local multi-entity bronze -> silver -> gold reference pipeline. Python stdlib only."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import csv, datetime as dt, hashlib, json, sqlite3, collections, argparse
ROOT=Path(__file__).resolve().parent
RAW=ROOT/'data'/'raw'
MAPS={
'north_america.csv':dict(zip(('entity','order_id','line_no','order_date','updated_at','product_id','customer_id','quantity','unit_price','currency'),('entity','order_id','line_no','order_date','updated_at','product_id','customer_id','quantity','unit_price','currency'))),
'united_kingdom.csv':dict(zip(('entity','order_id','line_no','order_date','updated_at','product_id','customer_id','quantity','unit_price','currency'),('company','document_no','line','posting_date','last_modified','item_no','account_no','qty','sell_price','currency_code'))),
'europe.csv':dict(zip(('entity','order_id','line_no','order_date','updated_at','product_id','customer_id','quantity','unit_price','currency'),('entity_code','sales_order','position','transaction_date','modified_timestamp','sku','buyer_code','units','price_local','iso_currency')))}
ENTITIES={'NORTH_AMERICA':'USD','UNITED_KINGDOM':'GBP','EUROPE':'EUR'}
def read(path):
 with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def money_cents(s):
 v=Decimal(str(s))
 if not v.is_finite() or v<0:raise ValueError('invalid unit price')
 return int((v*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def export(c,query,path):
 path.parent.mkdir(parents=True,exist_ok=True);cur=c.execute(query)
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f);w.writerow([x[0] for x in cur.description]);w.writerows(cur.fetchall())
def run(db=ROOT/'output'/'analytics.sqlite',out=ROOT/'output',raw=RAW):
 db=Path(db);out=Path(out);raw=Path(raw);db.parent.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 products={r['product_id']:r for r in read(raw/'product_master.csv')}
 fx={r['currency']:Decimal(r['usd_per_unit']) for r in read(raw/'fx_rates.csv')}
 if set(fx)!=set(ENTITIES.values()) or any(not x.is_finite() or x<=0 for x in fx.values()):raise ValueError('invalid FX reference')
 batch=hashlib.sha256()
 for p in sorted(raw.glob('*.csv')):batch.update(p.name.encode());batch.update(p.read_bytes())
 batch_id=batch.hexdigest()[:16]
 c=sqlite3.connect(db);c.execute('PRAGMA foreign_keys=ON');c.executescript((ROOT/'sql'/'schema.sql').read_text())
 raw_rows=[]; candidates=collections.defaultdict(list); quarantine=[]
 for file,mapping in MAPS.items():
  for i,r in enumerate(read(raw/file),2):
   norm={k:r.get(v,'').strip() for k,v in mapping.items()}
   rid=f'{file}:{i}';raw_rows.append((rid,file,i,*norm.values(),json.dumps(r,sort_keys=True)))
   try:
    # deterministic parse + business validation; fail one reason per record
    if norm['entity'] not in ENTITIES:raise ValueError('INVALID_ENTITY')
    if not norm['order_id']:raise ValueError('MISSING_ORDER_ID')
    try:line_no=int(norm['line_no']);assert line_no>0
    except (ValueError,AssertionError):raise ValueError('INVALID_LINE_NO')
    try:date=dt.date.fromisoformat(norm['order_date']);updated=dt.datetime.fromisoformat(norm['updated_at']);assert updated.date()>=date and updated.tzinfo is None
    except (ValueError,AssertionError):raise ValueError('INVALID_DATE')
    if norm['product_id'] not in products:raise ValueError('UNKNOWN_PRODUCT')
    if not norm['customer_id']:raise ValueError('MISSING_CUSTOMER')
    try:qty=int(norm['quantity']);assert qty>0
    except (ValueError,AssertionError):raise ValueError('INVALID_QUANTITY')
    try:unit_cents=money_cents(norm['unit_price'])
    except (ArithmeticError,ValueError):raise ValueError('INVALID_PRICE')
    if norm['currency'] not in fx or ENTITIES[norm['entity']]!=norm['currency']:raise ValueError('INVALID_CURRENCY')
    key=(norm['entity'],norm['order_id'],line_no)
    data=(norm['entity'],norm['order_id'],line_no,date.isoformat(),updated.isoformat(),norm['product_id'],norm['customer_id'],qty,unit_cents,norm['currency'],rid)
    candidates[key].append(data)
   except ValueError as e:quarantine.append((rid,str(e)))
 kept=[];dedup=[]
 for key,entries in sorted(candidates.items()):
  # latest source update wins; record id tie-break ensures deterministic repeat.
  entries.sort(key=lambda r:(r[4],r[10]))
  selected=entries[-1];kept.append(selected)
  for r in entries[:-1]:
   dedup.append((r[10],selected[10],'EXACT_REPEAT' if r[:-1]==selected[:-1] else 'SUPERSEDED_UPDATE'))
 facts=[]
 for r in kept:
  entity,oid,line,date,_,pid,cid,qty,price,currency,_=r
  revenue=int((Decimal(qty*price)*fx[currency]).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
  cost=qty*money_cents(products[pid]['standard_cost_usd']);facts.append((entity,oid,line,date,pid,cid,qty,revenue,cost,revenue-cost))
 if len(raw_rows)!=len(kept)+len(quarantine)+len(dedup):raise RuntimeError('row reconciliation failed')
 try:
  with c:
   # Rebuild controlled batch atomically. This is full-snapshot refresh, not incremental CDC.
   for t in ['fact_sales','silver_orders','dedup_audit','quality_quarantine','bronze_orders','dim_customer','dim_date','dim_product','dim_entity','dim_fx']:
    c.execute('DELETE FROM '+t)
   c.executemany('INSERT INTO bronze_orders VALUES ('+','.join('?'*14)+')',raw_rows)
   c.executemany('INSERT INTO dim_product VALUES (?,?,?,?)',[(r['product_id'],r['category'],r['description'],money_cents(r['standard_cost_usd'])) for r in products.values()])
   c.executemany('INSERT INTO dim_entity VALUES (?,?)',ENTITIES.items())
   c.executemany('INSERT INTO dim_fx VALUES (?,?)',[(a,str(b)) for a,b in fx.items()])
   c.executemany('INSERT INTO dim_customer VALUES (?,?)',sorted({(r[0],r[6]) for r in kept}))
   dates=sorted({dt.date.fromisoformat(r[3]) for r in kept})
   c.executemany('INSERT INTO dim_date VALUES (?,?,?,?)',[(d.isoformat(),d.year,d.month,d.day) for d in dates])
   c.executemany('INSERT INTO silver_orders VALUES ('+','.join('?'*11)+')',kept)
   c.executemany('INSERT INTO quality_quarantine VALUES (?,?)',quarantine)
   c.executemany('INSERT INTO dedup_audit VALUES (?,?,?)',dedup)
   c.executemany('INSERT INTO fact_sales VALUES ('+','.join('?'*10)+')',facts)
   rev=sum(r[7] for r in facts)
   c.execute('INSERT OR REPLACE INTO etl_run_audit VALUES (?,?,?,?,?,?,?)',(batch_id,len(raw_rows),len(kept),len(quarantine),len(dedup),rev,'PASS'))
   assert c.execute('SELECT COALESCE(SUM(revenue_usd_cents),0) FROM fact_sales').fetchone()[0]==rev
   assert not c.execute('PRAGMA foreign_key_check').fetchall()
  for table in ['gold_sales_by_entity','gold_sales_by_category','etl_run_audit','quality_quarantine','dedup_audit']:
   export(c,'SELECT * FROM '+table+' ORDER BY 1',out/(table+'.csv'))
  summary={'batch_id':batch_id,'bronze':len(raw_rows),'silver':len(kept),'quarantine':len(quarantine),'superseded':len(dedup),'revenue_usd':rev/100,'gross_profit_usd':sum(r[9] for r in facts)/100,'units':sum(r[6] for r in facts),'reconciliation':'PASS','reject_reasons':dict(collections.Counter(r[1] for r in quarantine)),'dedup_dispositions':dict(collections.Counter(r[2] for r in dedup))}
  (out/'run_summary.json').write_text(json.dumps(summary,indent=2)+'\n');return summary
 finally:c.close()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--db',type=Path,default=ROOT/'output'/'analytics.sqlite');a.add_argument('--out',type=Path,default=ROOT/'output');args=a.parse_args();print(json.dumps(run(args.db,args.out),indent=2))
