import numpy as np, pandas as pd, openpyxl, pyogrio, shapely, duckdb, time
from shapely import STRtree
S='/tmp/claude-0/s/471062711106/scratchpad/'
G=1200; t0=time.time()
# 1. mesh block counts
cnt={}
wb=openpyxl.load_workbook(S+'absdl/mbcounts.xlsx',read_only=True)
for ws in wb.worksheets:
    if not ws.title.startswith('Table'): continue
    for r in ws.iter_rows(min_row=8,values_only=True):
        if r[0] and str(r[0]).isdigit() and r[4] is not None: cnt[str(r[0])]=int(r[4])
print('mb counts',len(cnt),sum(cnt.values()),time.time()-t0,flush=True)
# 2. ERP 2025 by SA2
wb=openpyxl.load_workbook(S+'absdl/ds3.xlsx',read_only=True); ws=wb['Table 1']
erp={}
rows=list(ws.iter_rows(values_only=True))
hdr=rows[4]; c25=max(i for i,v in enumerate(hdr) if v==2025); c21=max(i for i,v in enumerate(hdr) if v==2021)
for r in rows[6:]:
    if isinstance(r[8],(int,float)) and r[c25] is not None: erp[str(int(r[8]))]=(r[c21],r[c25])
print('erp sa2',len(erp),sum(v[1] for v in erp.values()),flush=True)
# 3. boundaries

meta,_,wkb,fields=pyogrio.raw.read(S+'absdl/mb/MB_2021_AUST_GDA2020.shp',columns=['MB_CODE21','SA2_CODE21'])
mbc=np.asarray(fields[0]).astype(str); sa2=np.asarray(fields[1]).astype(str)
pp=np.array([cnt.get(c,0) for c in mbc],dtype=np.float64)
keep=(pp>0)&np.array([w is not None for w in wkb])
mbc,sa2,pp=mbc[keep],sa2[keep],pp[keep]
geom=shapely.from_wkb(np.asarray(wkb,dtype=object)[keep])
b=shapely.bounds(geom); cx=(b[:,0]+b[:,2])/2; cy=(b[:,1]+b[:,3])/2
inb=(cx>=112.5)&(cx<=154)&(cy<=-10)&(cy>=-44)
print('mbs with pop',len(pp),'in mainland+tas',inb.sum(),pp[inb].sum(),time.time()-t0,flush=True)
# scale to ERP 2025 per SA2 (census count -> ERP 2025)
s2=pd.Series(pp).groupby(sa2).sum()
fac=np.ones(len(pp))
for k,v in s2.items():
    if k in erp and v>0: fac[sa2==k]=erp[k][1]/v
# report unmatched ERP
miss=[k for k in erp if k not in s2.index]; print('erp sa2 w/o census pop',len(miss),sum(erp[k][1] for k in miss))
print('fac pct',np.percentile(fac,[1,10,50,90,99]),'max',fac.max())
pp=pp*fac
geom,pp,mbc=geom[inb],pp[inb],mbc[inb]
print('scaled pop mainland+tas',pp.sum(),flush=True)
shapely.prepare(geom)
tree=STRtree(geom)
# 4. buildings & weights (same as before)
c=duckdb.connect()
bb=c.sql("""select (xmin+xmax)/2 x,(ymin+ymax)/2 y,
 greatest(least((xmax-xmin)*(ymax-ymin)*111320*111320*cos(radians((ymin+ymax)/2)),1500),0) a, coalesce(subtype,'') st, coalesce(class,'') cl from '"""+S+"""bld_au.parquet'""").fetchnumpy()
x=bb['x'];y=bb['y'];a=bb['a'].astype(np.float64)
nonres_st={'outbuilding','commercial','education','industrial','civic','agricultural','religious','service','medical','transportation','entertainment','military'}
nonres_cl={'shed','roof','garage','garages','industrial','warehouse','greenhouse','barn','farm_auxiliary','school','office','university','church','service','retail','commercial','carport','hangar','stable','cowshed','kindergarten','hospital','hut','storage_tank','silo','toilets','grandstand','sports_centre','supermarket','hotel','construction','parking','train_station','public','college'}
sts=pd.Series(bb['st']); cls=pd.Series(bb['cl'])
f=np.ones(len(x)); f[(sts.isin(nonres_st)|cls.isin(nonres_cl)).values]=0.03; f[(cls=='apartments').values]=4.0
w=np.where(a<30,a*0.3,a)*f
print('bld',len(x),time.time()-t0,flush=True)
own=np.full(len(x),-1,dtype=np.int64)
B=500000
for i in range(0,len(x),B):
    pts=shapely.points(x[i:i+B],y[i:i+B])
    pi,gi=tree.query(pts,predicate='within')
    own[i+pi]=gi
    if i%(B*6)==0: print(' assigned',i,time.time()-t0,flush=True)
m=own>=0
ws=np.bincount(own[m],weights=w[m],minlength=len(pp))
bpop=np.zeros(len(x)); bpop[m]=pp[own[m]]*w[m]/np.where(ws[own[m]]>0,ws[own[m]],1)
print('buildings in pop MBs',m.sum(),'pop on bld',bpop.sum(),'MBs w/o bld',(ws==0).sum(),pp[ws==0].sum(),time.time()-t0,flush=True)
kx=[np.floor(x[m]*G).astype(np.int64)]; ky=[np.floor(y[m]*G).astype(np.int64)]; vals=[bpop[m]]
# MBs without building weight: random points inside polygon
rng=np.random.default_rng(1)
for gi in np.where(ws==0)[0]:
    g=geom[gi]; n=int(max(6,min(300,pp[gi]*2))); x0,y0,x1,y1=g.bounds
    got_x=[];got_y=[];tries=0
    while len(got_x)<n and tries<40:
        tries+=1
        px=rng.uniform(x0,x1,n*3); py=rng.uniform(y0,y1,n*3)
        ins=shapely.contains_xy(g,px,py)
        got_x+=list(px[ins]); got_y+=list(py[ins])
    if not got_x: got_x=[g.representative_point().x]; got_y=[g.representative_point().y]
    got_x=np.array(got_x[:n]); got_y=np.array(got_y[:n])
    kx.append(np.floor(got_x*G).astype(np.int64)); ky.append(np.floor(got_y*G).astype(np.int64)); vals.append(np.full(len(got_x),pp[gi]/len(got_x)))
k=np.concatenate(kx)*1000000+(np.concatenate(ky)+100000); v=np.concatenate(vals)
uk,inv=np.unique(k,return_inverse=True); sp=np.bincount(inv,weights=v)
print('squares',len(uk),'pop',sp.sum(),time.time()-t0,flush=True)
np.savez(S+'cen/squares.npz',k=uk,p=sp)
