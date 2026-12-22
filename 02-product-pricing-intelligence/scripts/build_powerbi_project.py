import json, pathlib, pandas as pd, base64, uuid, shutil
from pathlib import Path
base=Path(__file__).resolve().parents[1]
name='ProductIntelligence';report=base/(name+'.Report');model=base/(name+'.SemanticModel');definition=report/'definition';pg=definition/'pages'/'Executive';tables=model/'definition'/'tables'
tables.mkdir(parents=True,exist_ok=True);pg.mkdir(parents=True,exist_ok=True)
schema='https://developer.microsoft.com/json-schemas/fabric/'
R='item/report/definition/'
pct='0.0%;-0.0%;0.0%'
def writej(path,d):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')

def writet(path,txt):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(txt,encoding='utf-8')

def sch(x):return schema+x+'/schema.json'

def q(x):return "'"+x+"'" if ' ' in x or '-' in x else x

def table(n,df,keys=(),hidden=(),sort={},ms=None):
 lines=['table '+n,'\tlineageTag: '+str(uuid.uuid5(uuid.NAMESPACE_URL,n))]
 if ms:
  for m,(expr,form) in ms.items():
   lines+=['','\tmeasure '+q(m)+' = '+expr,'\t\tlineageTag: '+str(uuid.uuid5(uuid.NAMESPACE_URL,n+'.'+m))]
   if form:lines+=['\t\tformatString: '+form]
 types=[]
 for c in df.columns:
  tp='dateTime' if c in ('Date','MonthStart') else 'int64' if pd.api.types.is_integer_dtype(df[c]) else 'double' if pd.api.types.is_float_dtype(df[c]) else 'string'
  mt={'dateTime':'type date','int64':'Int64.Type','double':'type number','string':'type text'}[tp];types.append('{"'+c+'", '+mt+'}')
  lines+=['','\tcolumn '+q(c),'\t\tdataType: '+tp,'\t\tsourceColumn: '+c,'\t\tlineageTag: '+str(uuid.uuid5(uuid.NAMESPACE_URL,n+'.'+c)), '\t\tsummarizeBy: none']
  if c in hidden:lines+=['\t\tisHidden']
  if c in keys:lines+=['\t\tisKey']
  if c in sort:lines+=['\t\tsortByColumn: '+q(sort[c])]
  if c in ('Date','MonthStart'):lines+=['\t\tformatString: Short Date','\t\tannotation UnderlyingDateTimeDataType = Date']
 # Use literal base64 CSV, cross-platform without external paths. No credentials needed.
 encoded=base64.b64encode(df.to_csv(index=False,lineterminator='\n').encode()).decode()
 lines+=['','\tpartition '+n+' = m','\t\tmode: import','\t\tsource =','\t\t\t\tlet','\t\t\t\t    Source = Csv.Document(Binary.FromText("'+encoded+'", BinaryEncoding.Base64), [Delimiter=",", Columns='+str(len(df.columns))+', Encoding=65001, QuoteStyle=QuoteStyle.Csv]),','\t\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),','\t\t\t\t    Typed = Table.TransformColumnTypes(Headers, {'+', '.join(types)+'}, "en-US")','\t\t\t\tin','\t\t\t\t    Typed','','\tannotation PBI_ResultType = Table']
 writet(tables/(n+'.tmdl'),'\n'.join(lines)+'\n')

def lit(v):
 if isinstance(v,bool):return {'expr':{'Literal':{'Value':str(v).lower()}}}
 if isinstance(v,(int,float)):return {'expr':{'Literal':{'Value':str(v)+'D'}}}
 return {'expr':{'Literal':{'Value':"'"+v.replace("'","''")+"'"}}}

def color(v):return {'solid':{'color':lit(v)}}

def props(**kw):return [{'properties':{k:lit(v) for k,v in kw.items()}}]

def field(t,n,measure=False):return {('Measure' if measure else 'Column'):{'Expression':{'SourceRef':{'Entity':t}},'Property':n}}

def proj(t,n,measure=False,active=False):
 d={'field':field(t,n,measure),'queryRef':t+'.'+n,'nativeQueryRef':n}
 if active:d['active']=True
 return d

def qs(**roles):return {'queryState':{r:{'projections':p} for r,p in roles.items()}}

def sort(q,p,direction):q['sortDefinition']={'sort':[{'field':p['field'],'direction':direction}],'isDefaultSort':False};return q

def container(title=None,sub=None,bg='#FFFFFF',dark=False,border=True):
 o={'background':[{'properties':{'show':lit(True),'color':color(bg),'transparency':lit(0)}}],'border':[{'properties':{'show':lit(border),'color':color('#D9E3EB')}}]}
 if title:o['title']=[{'properties':{'text':lit(title),'show':lit(True),'fontColor':color('#FFFFFF' if dark else '#20384D'),'fontSize':lit(14),'titleWrap':lit(True)}}]
 if sub:o['subTitle']=[{'properties':{'show':lit(True),'text':lit(sub),'fontColor':color('#D0DCE5' if dark else '#61788C'),'fontSize':lit(10)}}]
 return o

def visual(n,typ,x,y,w,h,query=None,objects=None,co=None):
 global counter
 counter+=1; v={'visualType':typ,'drillFilterOtherVisuals':True}
 if query:v['query']=query
 if objects:v['objects']=objects
 if co:v['visualContainerObjects']=co
 uid=uuid.uuid5(uuid.NAMESPACE_URL,n).hex[:20]
 writej(pg/'visuals'/uid/'visual.json',{'$schema':sch(R+'visualContainer/2.7.0'),'name':uid,'position':{'x':x,'y':y,'width':w,'height':h,'z':counter*100,'tabOrder':counter*100},'visual':v})

def txt(n,x,y,w,h,paragraphs,bg=None):
 objs={'general':[{'properties':{'paragraphs':[{'textRuns':[{'value':s,'textStyle':{'fontFamily':'Segoe UI Semibold' if bold else 'Segoe UI','fontSize':f'{sz}pt','color':col}}]} for s,sz,col,bold in paragraphs]}}]}
 co=container(bg=bg or '#F1F5F8',border=False) if bg else {'background':props(show=False),'border':props(show=False)}
 visual(n,'textbox',x,y,w,h,objects=objs,co=co)

def m(n):return proj("SalesMonthly",n,True)
def c(t,n):return proj(t,n,False,True)

writej(base/(name+'.pbip'),{'$schema':sch('pbip/pbipProperties/1.0.0'),'version':'1.0','artifacts':[{'report':{'path':name+'.Report'}}],'settings':{'enableAutoRecovery':True}})
writej(model/'definition.pbism',{'$schema':sch('item/semanticModel/definitionProperties/1.0.0'),'version':'4.2','settings':{'qnaEnabled':False}})
writej(report/'definition.pbir',{'$schema':sch('item/report/definitionProperties/2.0.0'),'version':'4.0','datasetReference':{'byPath':{'path':'../'+name+'.SemanticModel'}}})
writet(model/'definition'/'database.tmdl','database\n\tcompatibilityLevel: 1600\n')
writet(model/'definition'/'model.tmdl','model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\treturnErrorValuesAsNull\n\nannotation __PBI_TimeIntelligenceEnabled = 0\n\nannotation PBI_ProTooling = ["DevMode"]\n\nref table Calendar\nref table Product\nref table SalesMonthly\nref table InventoryMonthly\n')
data=base/'data'
cal=pd.read_csv(data/'Calendar.csv');cal['Window']=cal.MonthStart.apply(lambda s:'Current' if s>='2025-12-01' else 'Prior');cal['CycleMonth']=pd.to_datetime(cal.MonthStart).dt.strftime('%b');cal['CycleSort']=(cal.MonthNumber%12)+1
pr=pd.read_csv(data/'Product.csv')
sl=pd.read_csv(data/'SalesMonthly.csv')
iv=pd.read_csv(data/'InventoryMonthly.csv')
curr='REMOVEFILTERS(Calendar), Calendar[Window] = "Current"'
prev='REMOVEFILTERS(Calendar), Calendar[Window] = "Prior"'
mny='$#,0;-$#,0;$0'
measures={
'Net Revenue':('SUM(SalesMonthly[NetRevenue])',mny),
'Net COGS':('SUM(SalesMonthly[NetCOGS])',mny),
'Revenue Current Months':('CALCULATE([Net Revenue], Calendar[Window] = "Current")',mny),
'Revenue Prior Months':('CALCULATE([Net Revenue], Calendar[Window] = "Prior")',mny),
'L12 Net Revenue':('CALCULATE([Net Revenue], '+curr+')',mny),
'Prior L12 Revenue':('CALCULATE([Net Revenue], '+prev+')',mny),
'Revenue Growth':('DIVIDE([L12 Net Revenue] - [Prior L12 Revenue], [Prior L12 Revenue])',pct),
'L12 COGS':('CALCULATE([Net COGS], '+curr+')',mny),
'L12 Gross Profit':('[L12 Net Revenue] - [L12 COGS]',mny),
'Realized GM':('DIVIDE([L12 Gross Profit], [L12 Net Revenue])',pct),
'L12 Net Units':('CALCULATE(SUM(SalesMonthly[NetUnits]), '+curr+')','#,0'),
'L12 Gross Units':('CALCULATE(SUM(SalesMonthly[GrossUnits]), '+curr+')','#,0'),
'L12 Returned Units':('CALCULATE(SUM(SalesMonthly[ReturnedUnits]), '+curr+')','#,0'),
'Return Rate':('DIVIDE([L12 Returned Units], [L12 Gross Units])',pct),
'Realized ASP':('DIVIDE([L12 Net Revenue], [L12 Net Units])','$#,0.00'),
'Current Retail':('SELECTEDVALUE(Product[CurrentRetail])','$#,0.00'),
'Current Cost':('SELECTEDVALUE(Product[CurrentCost])','$#,0.00'),
'Theoretical GM':('DIVIDE([Current Retail] - [Current Cost], [Current Retail])',pct),
'Margin Gap bps':('IF(HASONEVALUE(Product[Item]), 10000 * ([Realized GM] - [Theoretical GM]))','+#,0;-#,0;0'),
'Inventory Value':('CALCULATE(SUM(InventoryMonthly[InventoryValue]), REMOVEFILTERS(Calendar), Calendar[MonthStart] = DATE(2026,11,1))',mny),
'QOH':('CALCULATE(SUM(InventoryMonthly[QOH]), REMOVEFILTERS(Calendar), Calendar[MonthStart] = DATE(2026,11,1))','#,0'),
'Average Inventory Value':('DIVIDE(CALCULATE(SUM(InventoryMonthly[InventoryValue]), '+curr+'), 12)',mny),
'GMROI':('DIVIDE([L12 Gross Profit], [Average Inventory Value])','0.00"x"'),
'Inventory Turns':('DIVIDE([L12 COGS], [Average Inventory Value])','0.00"x"'),
'Weeks Supply':('DIVIDE([QOH], DIVIDE([L12 Net Units], 52))','0.0'),
'Margin Risk SKUs':('COUNTROWS(FILTER(VALUES(Product[Item]), NOT ISBLANK([Realized GM]) && [Realized GM] < 0.2))','#,0'),
'Priority Stock Risk':('IF(NOT ISBLANK([Realized GM]) && [Realized GM] < 0.2 && [Weeks Supply] > 16, 1, 0)','0'),
'Product Signal':('IF(ISBLANK([Realized GM]), BLANK(), SWITCH(TRUE(), [Realized GM] < 0.2 && [Weeks Supply] > 16, "Margin + stock risk", [Realized GM] < 0.2, "Margin review", [Weeks Supply] > 16, "Inventory review", [GMROI] >= 3 && [Revenue Growth] > 0.1, "Growth opportunity", "Monitor"))',None)
}
table('Calendar',cal,keys=['MonthStart'],hidden=['MonthNumber','MonthSort','CycleSort'],sort={'MonthLabel':'MonthSort','CycleMonth':'CycleSort'})
table('Product',pr,keys=['Item'])
table('SalesMonthly',sl,hidden=['MonthStart','Item'],ms=measures)
table('InventoryMonthly',iv,hidden=['MonthStart','Item'])
rels=[]
for fact in ['SalesMonthly','InventoryMonthly']:
 for col,dim in [('MonthStart','Calendar.MonthStart'),('Item','Product.Item')]:
  rels.append('relationship '+str(uuid.uuid5(uuid.NAMESPACE_URL,fact+col))+'\n\tfromColumn: '+fact+'.'+col+'\n\ttoColumn: '+dim)
writet(model/'definition'/'relationships.tmdl','\n\n'.join(rels)+'\n')
theme={'name':'Product Intelligence','dataColors':['#0B958F','#A4BAC9','#C18434','#315E7D','#C45146'],'background':'#FFFFFF','foreground':'#20384D','tableAccent':'#0B958F','good':'#0B958F','neutral':'#C18434','bad':'#C45146'}
writej(base/'Product_Intelligence_Theme.json',theme);writej(report/'StaticResources'/'RegisteredResources'/'ProductTheme.json',theme)
writej(definition/'version.json',{'$schema':sch(R+'versionMetadata/1.0.0'),'version':'2.0.0'})
writej(definition/'report.json',{'$schema':sch(R+'report/2.0.0'),'themeCollection':{'customTheme':{'name':'ProductTheme.json','reportVersionAtImport':'5.59.0','type':'RegisteredResources'}},'resourcePackages':[{'name':'RegisteredResources','type':'RegisteredResources','items':[{'name':'ProductTheme.json','path':'ProductTheme.json','type':'CustomTheme'}]}]})
writej(definition/'pages'/'pages.json',{'$schema':sch(R+'pagesMetadata/1.0.0'),'pageOrder':['Executive'],'activePageName':'Executive'})
writej(pg/'page.json',{'$schema':sch(R+'page/2.0.0'),'name':'Executive','displayName':'Executive Overview','displayOption':'FitToPage','height':900,'width':1600,'objects':{'background':[{'properties':{'color':color('#F1F5F8'),'transparency':lit(0)}}]}})
counter=0
txt('header',0,0,1600,88,[('COMMERCIAL INTELLIGENCE',12,'#88D9D2',True),('Product & Pricing Intelligence | Executive Overview   •   L12M through November 2026',22,'#FFFFFF',True)],'#0E2239')
for i,n in enumerate(['Category','Brand']):
 visual('filter_'+n,'slicer',30+i*280,100,260,45,qs(Values=[c('Product',n)]),{'data':props(mode='Dropdown'),'header':props(show=False)},container(n,border=True))
txt('scope',1120,100,450,43,[('360 SKUs | 6 categories | 5 brands',12,'#52677B',True)])
for i,(n,title,sub) in enumerate([('L12 Net Revenue','L12M net revenue','Rolling 12 months'),('L12 Gross Profit','Gross profit','Net revenue less net COGS'),('Realized GM','Realized gross margin','Weighted by net revenue'),('Inventory Value','Inventory value','Nov closing balance'),('GMROI','GMROI','Annual GP / avg. inventory'),('Margin Risk SKUs','Margin-risk SKUs','Margin <20%')]):
 dark=i==0;visual('card_'+n,'card',30+i*259,150,245,110,qs(Values=[m(n)]),{'labels':[{'properties':{'color':color('#FFFFFF' if dark else '#20384D'),'fontSize':lit(28),'bold':lit(True)}}],'categoryLabels':props(show=False)},container(title,sub,'#112D45' if dark else '#FFFFFF',dark,not dark))
axis={'categoryAxis':props(showAxisTitle=False,fontSize=10),'valueAxis':props(showAxisTitle=False,fontSize=10),'legend':props(show=True)}
lc=dict(axis);lc['lineStyles']=[{'properties':{'showMarker':lit(True),'strokeWidth':lit(3)}}]
lc['dataPoint']=[{'properties':{'fill':color('#0B958F')},'selector':{'metadata':'SalesMonthly.Revenue Current Months'}},{'properties':{'fill':color('#A4BAC9')},'selector':{'metadata':'SalesMonthly.Revenue Prior Months'}}]
visual('revenue trend','lineChart',30,275,740,288,sort(qs(Category=[c('Calendar','CycleMonth')],Y=[m('Revenue Current Months'),m('Revenue Prior Months')]),c('Calendar','CycleMonth'),'Ascending'),lc,container('Revenue trend','Current L12M vs. prior L12M'))
visual('category performance','clusteredBarChart',786,275,784,288,sort(qs(Category=[c('Product','Category')],Y=[m('L12 Net Revenue')],Tooltips=[m('Realized GM'),m('Revenue Growth')]),m('L12 Net Revenue'),'Descending'),{'labels':props(show=True,fontSize=11),'categoryAxis':props(showAxisTitle=False,fontSize=10),'valueAxis':props(showAxisTitle=False,fontSize=10)},container('Category performance','Revenue by category · margin and growth on hover'))
# native scatter fields as documented by PBIR role references
visual('portfolio quadrant','scatterChart',30,577,740,277,qs(Category=[c('Product','Item')],X=[m('Weeks Supply')],Y=[m('Realized GM')],Size=[m('Inventory Value')],Tooltips=[m('GMROI'),m('Product Signal')]),{'categoryAxis':props(showAxisTitle=True,fontSize=10),'valueAxis':props(showAxisTitle=True,fontSize=10)},container('Portfolio opportunity quadrant','Weeks of supply × realized gross margin; size represents inventory value'))
# visual-level filter configured via measure and advanced comparison; easier use table show all sorted by risk (rank, descending) and inventory.
qtab=qs(Values=[c('Product','Item'),c('Product','Category'),m('Realized GM'),m('Weeks Supply'),m('Inventory Value'),m('GMROI'),m('Product Signal')])
qtab['sortDefinition']={'sort':[{'field':m('Priority Stock Risk')['field'],'direction':'Descending'},{'field':m('Inventory Value')['field'],'direction':'Descending'}],'isDefaultSort':False}
# add priority sort column as a real projection to permit explicit ordering
qtab['queryState']['Values']['projections'].append(m('Priority Stock Risk'))
tabobjs={'grid':props(gridHorizontal=True,rowPadding=6),'columnHeaders':[{'properties':{'fontColor':color('#20384D'),'backColor':color('#F0F5F8'),'fontSize':lit(10),'wordWrap':lit(True)}}],'values':[{'properties':{'fontColor':color('#20384D'),'fontSize':lit(11)}}],'total':props(totals=False)}
visual('sku exceptions','tableEx',786,577,784,277,qtab,tabobjs,container('Product portfolio exceptions','Priority risk first; inventory value descending'))
txt('footer',30,863,1540,35,[('KARAN PILLAY | BI & DATA ANALYTICS PORTFOLIO   •   Simulated commercial data; illustrative thresholds',10,'#52677B',True)])
writet(base/'DAX_Measures.txt','\n\n'.join(k+' = '+v[0] for k,v in measures.items())+'\n')
writet(base/'.gitignore','**/.pbi/localSettings.json\n**/.pbi/cache.abf\n')
print('Built',counter,'native visual definitions')
