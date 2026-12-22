import pandas as pd, numpy as np, json, pathlib
root=pathlib.Path(__file__).resolve().parents[1]; (root/'data').mkdir(exist_ok=True)
rng=np.random.default_rng(91)
cats=['Braking','Electrical','Engine','Suspension','Cooling','Accessories']
brands=['Apex','Meridian','Forge','Summit','Vector']
rows=[]
for i in range(360):
 cat=cats[i%6];brand=brands[i%5];base=float(rng.uniform(18,340)); gm=float(np.clip(rng.normal(.40,.10),.15,.62))
 prior_price=round(base,2); cost=round(base*(1-gm),2)
 current_price=round(base*(1+rng.uniform(-.04,.13)),2)
 current_cost=round(cost*(1+rng.uniform(-.025,.18)),2)
 demand=max(1,int(rng.lognormal(2.5,.85)))
 discount=float(np.clip(rng.normal(.08,.04),.01,.23)); ret=float(np.clip(rng.normal(.04,.02),.005,.14)); growth=float(rng.uniform(.75,1.29))
 if i%37==0: current_cost=round(current_price*.87,2); demand=max(demand,25)
 if i%43==0: growth=.60
 desc=f'{cat} Component {i+1:03}'
 rows.append([f'SKU-{i+1:04}',desc,cat,brand,prior_price,cost,current_price,current_cost,demand,discount,ret,growth])
prod=pd.DataFrame(rows,columns=['Item','Description','Category','Brand','PriorRetail','PriorCost','CurrentRetail','CurrentCost','Demand','Discount','ReturnProbability','Growth'])
sales=[]; inv=[]
months=pd.date_range('2024-12-01','2026-11-01',freq='MS')
for i,r in prod.iterrows():
 for dt in months:
  newer=dt>=pd.Timestamp('2025-12-01')
  season=[.85,.91,1.08,1.15,1.13,1.09,1.05,.98,1.03,.97,1.04,.88][dt.month-1]
  grossunits=int(rng.poisson(max(.5,r.Demand*season*(r.Growth if newer else 1))))
  returns=int(rng.binomial(grossunits,r.ReturnProbability))
  net=max(0,grossunits-returns)
  retail=r.CurrentRetail if newer else r.PriorRetail;cost=r.CurrentCost if newer else r.PriorCost
  asp=round(retail*(1-np.clip(r.Discount+rng.normal(0,.02),0,.35)),2)
  rev=round(net*asp,2); cogs=round(net*cost,2)
  # month-end snapshot, elevated stock for slow movers; period snapshot value = quantity × cost
  qoh=max(0,round(r.Demand*rng.uniform(.4,3.8)*(2 if r.Growth<.78 else 1)))
  sales.append([dt.strftime('%Y-%m-%d'),r.Item,grossunits,returns,net,rev,cogs,round(grossunits*retail,2)])
  inv.append([dt.strftime('%Y-%m-%d'),r.Item,qoh,round(qoh*cost,2)])
s=pd.DataFrame(sales,columns=['MonthStart','Item','GrossUnits','ReturnedUnits','NetUnits','NetRevenue','NetCOGS','GrossRetailValue'])
v=pd.DataFrame(inv,columns=['MonthStart','Item','QOH','InventoryValue'])
p=prod[['Item','Description','Category','Brand','PriorRetail','PriorCost','CurrentRetail','CurrentCost']]
p.to_csv(root/'data'/'Product.csv',index=False);s.to_csv(root/'data'/'SalesMonthly.csv',index=False);v.to_csv(root/'data'/'InventoryMonthly.csv',index=False)
c=pd.DataFrame({'MonthStart':months.strftime('%Y-%m-%d'),'MonthLabel':months.strftime('%b %Y'),'MonthSort':months.strftime('%Y%m').astype(int),'Year':months.year,'MonthNumber':months.month})
c.to_csv(root/'data'/'Calendar.csv',index=False)
def calc():
 cur=s[s.MonthStart>='2025-12-01'];prior=s[s.MonthStart<'2025-12-01']; iv=v[v.MonthStart>='2025-12-01']
 a=cur.groupby('Item').sum(numeric_only=True).join(prior.groupby('Item').NetRevenue.sum().rename('PriorRevenue')).join(iv.groupby('Item').InventoryValue.mean().rename('AvgInventoryValue')).join(iv[iv.MonthStart=='2026-11-01'].set_index('Item')[['QOH','InventoryValue']]).join(p.set_index('Item'))
 a['GrossProfit']=a.NetRevenue-a.NetCOGS;a['RealizedGM']=a.GrossProfit/a.NetRevenue;a['TheoreticalGM']=(a.CurrentRetail-a.CurrentCost)/a.CurrentRetail
 a['Growth']=a.NetRevenue/a.PriorRevenue-1;a['GMROI']=a.GrossProfit/a.AvgInventoryValue;a['WeeksSupply']=a.QOH/(a.NetUnits/52);a['ReturnRate']=a.ReturnedUnits/a.GrossUnits;a['ASP']=a.NetRevenue/a.NetUnits;a['MarginGap']=(a.RealizedGM-a.TheoreticalGM)*10000
 a['Signal']=np.select([(a.RealizedGM<.20)&(a.WeeksSupply>16),a.RealizedGM<.20,a.WeeksSupply>16,(a.GMROI>=3)&(a.Growth>.10)],['Margin + stock risk','Margin review','Inventory review','Growth opportunity'],'Monitor')
 a.round(6).to_csv(root/'data'/'Product_Intelligence_Current.csv')
 return a
a=calc()
print('products',len(p),'sales rows',len(s),'inventory rows',len(v))
print(a[['NetRevenue','PriorRevenue','GrossProfit','NetUnits','InventoryValue','AvgInventoryValue']].sum())
print('margin',a.GrossProfit.sum()/a.NetRevenue.sum(),'gmroi',a.GrossProfit.sum()/a.AvgInventoryValue.sum(),'signals',a.Signal.value_counts().to_dict())
