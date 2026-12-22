import numpy as np, pandas as pd, json, pathlib, calendar
rng=np.random.default_rng(46)
dates=pd.date_range('2026-01-01','2026-11-30')
plants=['Phoenix','Dallas','Detroit','Raleigh']
shifts=['A · Day','B · Swing','C · Night']
reasons=['Equipment failure','Changeover','Material shortage','Minor stops','Other']
rows=[]
for d in dates:
  if d.dayofweek==6: continue
  for i,plant in enumerate(plants):
    for j,shift in enumerate(shifts):
      month=d.month
      planned=450
      avail=np.clip([.935,.915,.873,.90][i] + .0025*(month-1)-.011*j+rng.normal(0,.035),.65,.993)
      run=round(planned*avail)
      perf=np.clip([.944,.920,.904,.912][i] + .0015*(month-1)-.01*j+rng.normal(0,.025),.75,.995)
      rate=[1.85,1.55,1.65,1.40][i]
      output=round(run*rate*perf)
      ideal=output/rate
      qr=np.clip([.987,.982,.973,.981][i]+.0004*(month-1)-.0015*j+rng.normal(0,.005),.93,.999)
      good=round(output*qr)
      target=round(planned*rate*.86)
      orders=int(rng.integers(10,28)); ot=int(rng.binomial(orders, np.clip([.975,.964,.925,.952][i]+.001*(month-1)-.004*j,.85,.99)))
      reason=rng.choice(reasons,p=[.37,.25,.18,.13,.07])
      rows.append([d.strftime('%Y-%m-%d'),i+1,j+1,plant,shift,month,d.strftime('%b'),planned,run,round(ideal,3),output,good,target,orders,ot,reason,planned-run])
cols=['Date','PlantKey','ShiftKey','Plant','Shift','MonthNumber','Month','PlannedMinutes','RunMinutes','IdealMinutes','TotalUnits','GoodUnits','PlanUnits','Orders','OnTimeOrders','DowntimeReason','DowntimeMinutes']
df=pd.DataFrame(rows,columns=cols)
df.to_csv('Manufacturing_Data.csv',index=False)
def agg(g):
 s=g.select_dtypes('number').sum()
 a=s.RunMinutes/s.PlannedMinutes;p=s.IdealMinutes/s.RunMinutes;q=s.GoodUnits/s.TotalUnits
 return dict(oee=a*p*q,availability=a,performance=p,quality=q,produced=int(s.TotalUnits),good=int(s.GoodUnits),plan=int(s.PlanUnits),otd=s.OnTimeOrders/s.Orders,scrap=int(s.TotalUnits-s.GoodUnits),downtime=s.DowntimeMinutes/60,attainment=s.GoodUnits/s.PlanUnits, orders=int(s.Orders))
print(df.shape,agg(df))
print([(k,agg(v)) for k,v in df.groupby('Plant')])
print([(k,round(agg(v)['oee']*100,1)) for k,v in df.groupby('MonthNumber')])
# condensed daily grouped data for responsive preview filters
compact=[]
for (m,p,s),g in df.groupby(['MonthNumber','Plant','Shift']):
 t=g.select_dtypes('number').sum()
 compact.append(dict(month=int(m),plant=p,shift=s,planned=int(t.PlannedMinutes),run=int(t.RunMinutes),ideal=round(t.IdealMinutes,3),units=int(t.TotalUnits),good=int(t.GoodUnits),plan=int(t.PlanUnits),orders=int(t.Orders),ontime=int(t.OnTimeOrders),down=int(t.DowntimeMinutes),reasons={k:int(v) for k,v in g.groupby('DowntimeReason').DowntimeMinutes.sum().items()}))
pathlib.Path('dashboard_data.json').write_text(json.dumps(compact,separators=(',',':')))
