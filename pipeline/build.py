import numpy as np, pandas as pd, json, duckdb, gzip, math
OUT='/home/user/coles-vs-woolies/'
G=1200
# --- population squares (mainland + Tas only)
d=np.load('sq_int.npz'); gx=d['gx'];gy=d['gy'];p=d['p']
lon=112+(gx+0.5)/G; lat=-9-(gy+0.5)/G
m=(lon>=112.5)&(lon<=154)&(lat<=-10)&(lat>=-44)
gx,gy,p,lon,lat=gx[m],gy[m],p[m],lon[m],lat[m]
print('squares',len(gx),'pop',p.sum())
def varint(a):
    out=bytearray()
    for v in np.asarray(a,dtype=np.int64).tolist():
        while v>=128: out.append((v&127)|128); v>>=7
        out.append(v)
    return bytes(out)
dy=np.diff(np.concatenate([[0],gy])); dx=gx.copy(); same=np.concatenate([[False],dy[1:]==0]); dx[same]=gx[same]-np.concatenate([[0],gx[:-1]])[same]
blob=np.array([len(gx)],dtype=np.uint32).tobytes()+varint(dy)+varint(dx)+varint(p)
open(OUT+'pop.bin','wb').write(gzip.compress(blob,9))
# --- stores
s=pd.read_csv('stores.csv')
s=s[(s.lon>=112.5)&(s.lon<=154)&(s.lat<=-10)&(s.lat>=-44)].copy()
s['state']=s.reg.fillna('').str.replace('AU-','')
s['name']=s.name.str.strip()
recs=[[r.chain,r.name,round(r.lon,5),round(r.lat,5),(r.loc if isinstance(r.loc,str) else ''),r.state] for r in s.itertuples()]
json.dump(recs,open(OUT+'stores.json','w'),separators=(',',':'),ensure_ascii=False)
print(s.chain.value_counts())
# --- python reference stats (square centres, haversine)
R=6371.0
def nearest(lat,lon,slat,slon):
    best=np.full(len(lat),1e9)
    for a,b in zip(slat,slon):
        dphi=np.radians(lat-a); dl=np.radians(lon-b)
        h=np.sin(dphi/2)**2+np.cos(np.radians(lat))*np.cos(np.radians(a))*np.sin(dl/2)**2
        best=np.minimum(best,2*R*np.arcsin(np.sqrt(h)))
    return best
c=s[s.chain=='C']; w=s[s.chain=='W']
dC=nearest(lat,lon,c.lat.values,c.lon.values); dW=nearest(lat,lon,w.lat.values,w.lon.values)
P=p.sum()
print('closer to Coles',p[dC<dW].sum()/P,'Woolies',p[dW<dC].sum()/P,'avg dC',(dC*p).sum()/P,'avg dW',(dW*p).sum()/P,'avg nearest',(np.minimum(dC,dW)*p).sum()/P,'median dC',np.median(np.repeat(dC,p)) if False else '')
# --- places
co=duckdb.sql("select names.primary n, subtype st, class cl, (bbox.xmin+bbox.xmax)/2 x, (bbox.ymin+bbox.ymax)/2 y from 'div_au.parquet' where subtype in ('locality','macrohood','neighborhood') and names.primary is not null").df()
cg=120
cell=(np.floor(lon*cg).astype(np.int64)*100000+np.floor(-lat*cg).astype(np.int64))
cs=pd.Series(p).groupby(cell).sum().to_dict()
def popnear(x,y):
    cx=int(math.floor(x*cg)); cy=int(math.floor(-y*cg)); t=0
    for i in (-1,0,1):
        for j in (-1,0,1): t+=cs.get((cx+i)*100000+cy+j,0)
    return t
co=co[(co.x>=112.5)&(co.x<=154)&(co.y<=-10)&(co.y>=-44)]
co['pp']=[popnear(a,b) for a,b in zip(co.x,co.y)]
co['pp']=co.pp+np.where(co.cl=='city',2e6,0)+np.where(co.cl=='town',2e4,0)
co=co.sort_values('pp',ascending=False)
# drop same name within 5 km
keep=[];seen={}
for r in co.itertuples():
    k=r.n.lower(); ok=True
    for (a,b) in seen.get(k,[]):
        if abs(a-r.x)<0.06 and abs(b-r.y)<0.05: ok=False;break
    if ok: keep.append([r.n,round(r.x,4),round(r.y,4),int(r.pp)]); seen.setdefault(k,[]).append((r.x,r.y))
keep=[k for k in keep if k[3]>=30]
json.dump(keep,open(OUT+'places.json','w'),separators=(',',':'),ensure_ascii=False)
print('places',len(keep),keep[:8])
# --- land + states
def rnd(c): 
    if isinstance(c[0],(int,float)): return [round(c[0],3),round(c[1],3)]
    return [rnd(x) for x in c]
cty=json.load(open('ne/ne_50m_admin_0_countries.geojson'))
aus=[f for f in cty['features'] if f['properties'].get('ADM0_A3')=='AUS'][0]['geometry']
polys=aus['coordinates'] if aus['type']=='MultiPolygon' else [aus['coordinates']]
polys=[[ring for ring in poly] for poly in polys]
polys=[poly for poly in polys if any(112<=pt[0]<=155 and -45<=pt[1]<=-9 for pt in poly[0])]
st=json.load(open('ne/ne_50m_admin_1_states_provinces_lines.geojson'))
lines=[]
for f in st['features']:
    if f['properties'].get('ADM0_A3')=='AUS' or f['properties'].get('adm0_a3')=='AUS':
        g=f['geometry']; lines+= g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]
json.dump({'land':rnd(polys),'states':rnd(lines)},open(OUT+'land.json','w'),separators=(',',':'))
print('land polys',len(polys),'state lines',len(lines))
