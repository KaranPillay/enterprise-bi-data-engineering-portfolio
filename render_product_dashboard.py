from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from pathlib import Path
import pandas as pd,numpy as np, calendar
root=Path(__file__).resolve().parents[1]
df=pd.read_csv(root/'data/Product_Intelligence_Current.csv')
s=pd.read_csv(root/'data/SalesMonthly.csv');m=s.groupby('MonthStart').NetRevenue.sum().sort_index()
S=2; W,H=1600,900
img=Image.new('RGB',(W*S,H*S),'#f2f5f8');dr=ImageDraw.Draw(img)
ink='#20384d'; navy='#0e2239'; muted='#61788c'; teal='#0a958d'; amber='#c18434'; red='#c45146'; white='#ffffff'; grid='#e4ebf0'; border='#d9e3eb'
@lru_cache
def ft(sz,b=False):
 # use local Inter where available, otherwise Liberation Sans fallback.
 base=Path('/usr/share/fonts/truetype/artifacts/inter')
 name=base/('Inter_700Bold.ttf' if b else 'Inter_400Regular.ttf')
 if not name.exists():name=Path('/usr/share/fonts/truetype/liberation')/('LiberationSans-Bold.ttf' if b else 'LiberationSans-Regular.ttf')
 try:return ImageFont.truetype(str(name),round(sz*S))
 except OSError:return ImageFont.load_default(size=round(sz*S))
def rect(x,y,w,h,fill,outline=None,rad=0):dr.rounded_rectangle(tuple(round(v*S) for v in (x,y,x+w,y+h)),radius=rad*S,fill=fill,outline=outline,width=S)
def tx(x,y,t,sz=14,fill=ink,b=False,a='lt'):dr.text((round(x*S),round(y*S)),str(t),font=ft(sz,b),fill=fill,anchor=a)
def line(pts,col,wd=1):dr.line([(round(x*S),round(y*S)) for x,y in pts],fill=col,width=round(wd*S),joint='curve')
def dot(x,y,r,c):dr.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=c)
def panel(x,y,w,h,t,sub):rect(x,y,w,h,white,border,10);tx(x+18,y+16,t,16,ink,True);tx(x+18,y+40,sub,12,muted)
def currency(x):return '$'+(f'{x/1e6:.2f}M' if abs(x)>=1e6 else f'{x/1e3:.1f}K' if abs(x)>=1e3 else f'{x:,.2f}')
def pct(x):return f'{x:.1%}'
rev=df.NetRevenue.sum();prior=df.PriorRevenue.sum();gp=df.GrossProfit.sum();margin=gp/rev;gmroi=gp/df.AvgInventoryValue.sum()
# header
rect(0,0,1600,88,navy);rect(0,84,1600,4,'#15b3aa')
rect(30,19,48,48,'#203b52','#4a6478',10)
for i,h in enumerate([12,19,27]):rect(41+i*9,56-h,6,h,'#88d9d2',rad=1)
line([(40,42),(48,35),(57,38),(68,26)],'#ffffff',1.8)
tx(94,20,'C O M M E R C I A L   I N T E L L I G E N C E',11,'#88d9d2',True)
tx(94,40,'Product & Pricing Intelligence  |  Executive Overview',28,white,True)
tx(1570,24,'L12M  |  December 2025 – November 2026',16,white,True,'rt')
tx(1570,49,'Pricing · profitability · inventory productivity',13,'#d0dce5',False,'rt')
tx(30,111,'Product portfolio',14,muted,True)
rect(169,102,168,34,white,border,6);tx(181,112,'All categories',13,ink,True)
rect(352,102,160,34,white,border,6);tx(364,112,'All brands',13,ink,True)
tx(1570,111,'360 SKUs  ·  6 categories  ·  5 brands',13,muted,True,'rt')
# cards
metrics=[('L12M net revenue',currency(rev),f'{(rev/prior-1):+.1%} vs. prior L12M',teal),('Gross profit',currency(gp),'Net revenue less net COGS',muted),('Realized gross margin',pct(margin),'Weighted by net revenue',muted),('Inventory value',currency(df.InventoryValue.sum()),'November closing balance',muted),('GMROI',f'{gmroi:.2f}×','Annual GP / average inventory',teal),('Margin-risk SKUs',str(int((df.RealizedGM<.2).sum())),'Realized margin below 20%',red)]
kw=(1540-5*14)/6
for i,(label,value,note,col) in enumerate(metrics):
 x=30+i*(kw+14);dark=i==0
 rect(x,145,kw,110,'#112d45' if dark else white,'#112d45' if dark else border,10)
 tx(x+14,161,label,12.5,'#b7d5de' if dark else muted,True)
 tx(x+14,185,value,31,white if dark else ink,True)
 tx(x+14,233,note,10.8,'#91e1d9' if dark else col,True)
# mid left revenue trends
panel(30,269,740,294,'Revenue trend','Current L12M vs. same months in prior period')
cur=m.iloc[-12:].to_numpy();prev=m.iloc[:12].to_numpy();L,R,T,B=95,746,343,526
peak=max(cur.max(),prev.max())*1.1;step=250000;hi=np.ceil(peak/step)*step
for v in np.arange(0,hi+.001,step):
 y=B-(B-T)*v/hi;line([(L,y),(R,y)],grid);tx(L-10,y,'$'+f'{v/1e6:.2f}M',10.5,muted,False,'rm')
def xx(i):return L+(R-L)*(i+.5)/12
def yy(v):return B-(B-T)*v/hi
for series,col in [(prev,'#a4bac9'),(cur,teal)]:
 line([(xx(i),yy(v)) for i,v in enumerate(series)],col,3)
 for i,v in enumerate(series):dot(xx(i),yy(v),3.2,col)
for i,dt in enumerate(m.index[-12:]):tx(xx(i),B+14,pd.Timestamp(dt).strftime('%b'),10.5,muted,False,'mt')
rect(534,320,9,9,teal,rad=2);tx(549,318,'Current L12M',11,muted);rect(648,320,9,9,'#a4bac9',rad=2);tx(663,318,'Prior L12M',11,muted)
# category bars
panel(786,269,784,294,'Category performance','Revenue contribution and realized gross margin')
g=df.groupby('Category').agg(rev=('NetRevenue','sum'),gp=('GrossProfit','sum')).sort_values('rev',ascending=False);g['gm']=g.gp/g.rev
tx(803,327,'CATEGORY',11,muted,True);tx(1410,327,'REVENUE',11,muted,True,'rt');tx(1549,327,'REALIZED GM',11,muted,True,'rt')
maxv=g.rev.max()
for i,(cat,r) in enumerate(g.iterrows()):
 y=351+i*33
 tx(803,y,cat,13,ink,True);rect(916,y+1,390,13,'#e5edf2',rad=6);rect(916,y+1,390*r.rev/maxv,13,teal,rad=6)
 tx(1410,y,currency(r.rev),13,ink,True,'rt');tx(1549,y,pct(r.gm),13,teal if r.gm>=margin else amber,True,'rt')
# bottom left quadrant
panel(30,577,740,277,'Portfolio opportunity quadrant','Realized gross margin vs. weeks of supply · each point is one SKU')
L,R,T,B=97,744,656,821;maxw=36
for v in [0,8,16,24,32]:
 x=L+(R-L)*v/maxw;line([(x,T),(x,B)],grid);tx(x,B+10,str(v),10.5,muted,False,'mt')
for v in [-.15,0,.15,.30,.45,.60]:
 y=B-(B-T)*(v+.15)/.8;line([(L,y),(R,y)],grid);tx(L-8,y,pct(v),10,muted,False,'rm')
x=L+(R-L)*16/maxw;y=B-(B-T)*(.2+.15)/.8
line([(x,T),(x,B)],amber,1.5);line([(L,y),(R,y)],amber,1.5)
# Clip exceptionally high weeks to chart max; disclose in subtitle/foot
for _,r in df.iterrows():
 xx=L+(R-L)*min(r.WeeksSupply,maxw)/maxw;yy=B-(B-T)*(max(-.15,min(r.RealizedGM,.65))+.15)/.8
 col=red if r.RealizedGM<.2 else amber if r.WeeksSupply>16 else '#52b0aa'
 dot(xx,yy,2.8,col)
tx(735,640,'Margin shown −15% to 65%; weeks capped at 36',10,muted,False,'rt')
tx(104,642,'High margin',10,muted);
# bottom right exceptions
panel(786,577,784,277,'Priority SKU exceptions','First investigate low-margin SKUs with excess inventory · ranked by stock value')
risk=df[df.Signal=='Margin + stock risk'].sort_values('InventoryValue',ascending=False).head(5)
x0=804;y=641;w=748
rect(x0,y,w,28,'#eef3f7',rad=4)
cols=[x0+8,x0+127,x0+290,x0+398,x0+515,x0+638,x0+w-8]
for j,t in enumerate(['SKU','CATEGORY','GM','WKS','INV VALUE','GMROI','SIGNAL']):
 tx(cols[j],y+8,t,10,muted,True,'lt' if j<2 else 'rt')
for i,(_,r) in enumerate(risk.iterrows()):
 yy=y+29+i*34
 tx(cols[0],yy+10,r.Item,12,ink,True);tx(cols[1],yy+10,r.Category,12,ink)
 tx(cols[2],yy+10,pct(r.RealizedGM),12,red,True,'rt');tx(cols[3],yy+10,f'{r.WeeksSupply:.1f}',12,ink,False,'rt')
 tx(cols[4],yy+10,currency(r.InventoryValue),12,ink,False,'rt');tx(cols[5],yy+10,f'{r.GMROI:.2f}×',12,ink,False,'rt')
 rect(cols[6]-82,yy+6,82,23,'#fae8e5',rad=5);tx(cols[6]-41,yy+12,'REVIEW',10,red,True,'mt')
 if i<4:line([(x0,yy+34),(x0+w,yy+34)],grid)
# footer
line([(0,865),(1600,865)],border);tx(30,877,'KARAN PILLAY  |  BI & DATA ANALYTICS PORTFOLIO',12,'#284e67',True);tx(1570,877,'Simulated data · illustrative thresholds · independent dashboard design preview',12,muted,False,'rt')
out=root/'Product_Pricing_Intelligence.png';img.save(out,optimize=True)
img.save(root/'Product_Pricing_Intelligence.jpg',quality=95,subsampling=0,optimize=True)
img.resize((1600,900),Image.Resampling.LANCZOS).save('/tmp/product_preview.png')
