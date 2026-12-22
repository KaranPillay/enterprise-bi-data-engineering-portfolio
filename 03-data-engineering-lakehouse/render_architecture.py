from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
ROOT=Path(__file__).resolve().parent
a=json.loads((ROOT/'output'/'run_summary.json').read_text())
S=2;W,H=1600,900
img=Image.new('RGB',(W*S,H*S),'#f2f5f8');d=ImageDraw.Draw(img)
ink='#20384d';navy='#0e2239';muted='#61788c';teal='#0a958d';bronze='#b17640';silver='#487792';gold='#b28a2d';red='#c45146';grid='#d9e3eb';white='#ffffff'
@lru_cache
def font(n,b=False):
 p=Path('/usr/share/fonts/truetype/artifacts/inter')/('Inter_700Bold.ttf' if b else 'Inter_400Regular.ttf')
 if not p.exists():p=Path('/usr/share/fonts/truetype/liberation')/('LiberationSans-Bold.ttf' if b else 'LiberationSans-Regular.ttf')
 try:return ImageFont.truetype(str(p),round(n*S))
 except OSError:return ImageFont.load_default(size=round(n*S))
def rect(x,y,w,h,f,o=None,r=0):d.rounded_rectangle(tuple(round(v*S) for v in (x,y,x+w,y+h)),radius=round(r*S),fill=f,outline=o,width=S)
def tx(x,y,t,n=14,c=ink,b=False,a='lt'):d.text((round(x*S),round(y*S)),str(t),font=font(n,b),fill=c,anchor=a)
def line(ps,c,w=2):d.line([(round(x*S),round(y*S)) for x,y in ps],fill=c,width=w*S,joint='curve')
def arrow(x1,y1,x2,y2,c='#618297'):
 line([(x1,y1),(x2,y2)],c,2)
 import math
 ang=math.atan2(y2-y1,x2-x1)
 pts=[(x2,y2),(x2-9*math.cos(ang-.55),y2-9*math.sin(ang-.55)),(x2-9*math.cos(ang+.55),y2-9*math.sin(ang+.55))]
 d.polygon([(round(x*S),round(y*S)) for x,y in pts],fill=c)
def panel(x,y,w,h,title,sub):
 rect(x,y,w,h,white,grid,10);tx(x+18,y+15,title,16,ink,True);tx(x+18,y+39,sub,12,muted)
rect(0,0,1600,88,navy);rect(0,84,1600,4,'#15b3aa')
rect(30,19,48,48,'#203b52','#4a6478',10)
for i,yy in enumerate([31,43,55]):rect(42,yy,24,5,'#88d9d2',r=2)
line([(54,27),(54,59)],'#ffffff',1)
tx(94,20,'E N T E R P R I S E   D A T A   E N G I N E E R I N G',11,'#88d9d2',True)
tx(94,40,'Multi-Entity Sales Data Platform  |  Medallion Architecture',27,white,True)
tx(1570,24,'NOVEMBER 2026  |  Synthetic ERP feeds',16,white,True,'rt')
tx(1570,50,'Executable Python + SQLite reference implementation',13,'#d0dce5',False,'rt')
# summary cards
vals=[('Source records',f"{a['bronze']:,}",'Three ERP schemas'),('Curated order lines',f"{a['silver']:,}",'Canonical line-level grain'),('Quarantined',str(a['quarantine']),'Six validation reasons'),('Duplicates / revisions',str(a['superseded']),'30 repeats + 30 updates'),('Reporting revenue','$'+f"{a['revenue_usd']/1e6:.2f}M",'USD after illustrative FX'),('Quality reconciliation',a['reconciliation'],'7 automated tests passed')]
kw=(1540-5*14)/6
for i,(t,v,s) in enumerate(vals):
 x=30+i*(kw+14);rect(x,106,kw,111,white,grid,10)
 tx(x+14,120,t,12.4,muted,True);tx(x+14,146,v,33,teal if i in [1,5] else red if i==2 else ink,True);tx(x+14,190,s,11.4,muted)
# architecture area
panel(30,232,1540,352,'End-to-end pipeline architecture','Batch snapshot pattern · canonical schema, deterministic deduplication, row-level lineage, reconciliation')
stageY=306; stageH=177
stages=[
(51,250,'SOURCE SYSTEMS','CSV feeds',navy,['North America · USD','United Kingdom · GBP','Europe · EUR','Product master + FX']),
(341,270,'BRONZE — INGEST','3,078 raw records',bronze,['Preserve original payload','Source file + row lineage','Canonical field mapping','Full snapshot per batch']),
(651,270,'SILVER — CURATE','3,000 valid order lines',silver,['Type and schema checks','Currency + product lookup','Latest update wins','Integer cents + business keys']),
(961,270,'GOLD — SERVE','3,000 fact rows',gold,['FactSales at order-line grain','Product / entity / date dims','USD revenue, COGS and GP','Entity + category marts']),
(1271,277,'CONSUMPTION','BI & analytics',teal,['SQL reporting views','Power BI-ready CSV exports','Executive revenue reporting','Batch reconciliation audit'])]
for x,w,t,v,col,bul in stages:
 rect(x,stageY,w,stageH,'#f8fafc',grid,8);rect(x,stageY,w,34,col,r=8);rect(x,stageY+25,w,9,col)
 tx(x+13,stageY+11,t,12,white,True);tx(x+13,stageY+49,v,17,ink,True)
 for i,b in enumerate(bul):
  dotx=x+16;yy=stageY+81+i*20
  d.ellipse(((dotx-2)*S,(yy+4-2)*S,(dotx+2)*S,(yy+4+2)*S),fill=col)
  tx(dotx+9,yy,b,11.4,muted)
for a1,b1 in zip(stages,stages[1:]):arrow(a1[0]+a1[1]+6,stageY+87,b1[0]-6,stageY+87)
# exception branch
arrow(786,stageY+stageH+2,786,509,red)
rect(537,516,498,48,'#fae8e5','#e9c4be',8)
tx(552,525,'QUALITY EXCEPTIONS & DEDUP AUDIT',12,red,True)
tx(552,543,'18 quarantined  +  60 duplicate / superseded rows  =  78 accounted for',11.1,'#803a31')
# lower panels: quality, mapping, control
panel(30,600,487,254,'Data quality and observability','All input rows accounted for; deterministic batch hash')
for i,(k,v) in enumerate(a['reject_reasons'].items()):
 y=664+i*24;tx(48,y,k.replace('_',' ').title(),12.3,ink)
 rect(266,y+2,189,10,'#e6edf2',r=5);rect(266,y+2,189*v/max(a['reject_reasons'].values()),10,'#d58b45',r=5)
 tx(496,y,str(v),12.3,ink,True,'rt')
panel(533,600,491,254,'Reporting model & lineage','Conformed dimensions; deterministic key (entity, order, line)')
# simple star schema with 4 dim nodes
rect(686,690,180,62,'#123a56',r=7);tx(776,704,'FACT SALES',14,white,True,'mt');tx(776,730,'3,000 order lines',11,'#c8dce7',False,'mt')
nodes=[(552,663,112,34,'Dim Product'),(552,774,112,34,'Dim Date'),(884,663,122,34,'Dim Entity'),(884,774,122,34,'Dim Customer')]
for x,y,w,h,t in nodes:
 rect(x,y,w,h,'#e8f1f5','#cfdee7',6);tx(x+w/2,y+10,t,11.7,ink,True,'mt');line([(x+w if x<686 else x,y+h/2),(686 if x<686 else 866,721)],'#7495a8',1)
tx(776,825,'Bronze record_id retained through Silver',11.1,muted,False,'mt')
panel(1040,600,530,254,'Production deployment mapping','Illustrative Azure / Fabric architecture; not cloud-deployed')
maps=[('Local CSV sources','SFTP / ERP extracts'),('Python batch orchestration','Fabric Data Pipeline or ADF'),('SQLite Bronze / Silver','OneLake Lakehouse tables'),('Gold SQL views','Fabric Warehouse / semantic model'),('Unit tests + audit','Pipeline monitoring + quality gates')]
for i,(src,dst) in enumerate(maps):
 y=665+i*33;tx(1058,y,src,12,ink,True);arrow(1240,y+6,1266,y+6,'#7893a6');tx(1278,y,dst,11.8,muted)
line([(0,865),(1600,865)],grid);tx(30,877,'KARAN PILLAY  |  DATA ENGINEERING PORTFOLIO',12,'#284e67',True);tx(1570,877,'Simulated data  •  local implementation tested  •  cloud mapping conceptual',12,muted,False,'rt')
img.save(ROOT/'Data_Engineering_Architecture.png',optimize=True);img.save(ROOT/'Data_Engineering_Architecture.jpg',quality=95,subsampling=0,optimize=True);img.resize((1600,900),Image.Resampling.LANCZOS).save('/tmp/engineering_preview.png')
