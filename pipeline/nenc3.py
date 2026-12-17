import pyarrow.parquet as pq, numpy as np, struct, collections, base64, gzip, os, json, time
from rsimp_fn import dp
CLS={'motorway':0,'trunk':1,'primary':2,'secondary':3,'tertiary':4,'residential':5,'unclassified':6,'living_street':7,
     'motorway_link':0,'trunk_link':1,'primary_link':2,'secondary_link':3,'tertiary_link':4}
t0=time.time()
t=pq.read_table('roads_au.parquet').to_pydict()
names=pq.read_table('road_names.parquet',columns=['name']).column(0).to_pylist()
segs=[]  # (name, cls, q)
for g,st,cl,nm in zip(t['geometry'],t['subtype'],t['class'],names):
    if st!='road' or cl not in CLS or not nm: continue
    if cl.endswith('_link'): continue
    bo='<' if g[0]==1 else '>'
    if struct.unpack(bo+'I',g[1:5])[0]%1000!=2: continue
    n=struct.unpack(bo+'I',g[5:9])[0]
    q=np.round(np.frombuffer(g,dtype=bo+'f8',count=2*n,offset=9).reshape(n,2)*1e5).astype(np.int64)
    k=np.ones(len(q),bool); k[1:]=np.any(np.diff(q,axis=0)!=0,axis=1); q=q[k]
    if len(q)<2: continue
    segs.append((nm.strip(),CLS[cl],q))
print('named segs',len(segs),time.time()-t0,flush=True)
del t
# chain segments with the same name meeting end to end (only where exactly 2 same-name ends meet)
byname=collections.defaultdict(list)
for i,(nm,c,q) in enumerate(segs): byname[nm].append(i)
chains=[]
for nm,ids in byname.items():
    ends=collections.defaultdict(list)
    for i in ids:
        q=segs[i][2]; ends[tuple(q[0])].append(i); ends[tuple(q[-1])].append(i)
    used=set()
    def other(i,pt):
        for j in ends[pt]:
            if j!=i and j not in used and len(ends[pt])==2: return j
        return None
    for i in ids:
        if i in used: continue
        used.add(i); q=segs[i][2]; c=segs[i][1]
        pts=[q]
        # extend forward
        end=tuple(q[-1])
        while True:
            j=other(i if len(pts)==1 else last,end) if False else None
            cand=[j for j in ends[end] if j not in used] if len(ends[end])==2 else []
            if not cand: break
            j=cand[0]; used.add(j); qj=segs[j][2]
            if tuple(qj[0])!=end: qj=qj[::-1]
            pts.append(qj[1:]); end=tuple(qj[-1]); c=min(c,segs[j][1])
        start=tuple(q[0]); pre=[]
        while True:
            cand=[j for j in ends[start] if j not in used] if len(ends[start])==2 else []
            if not cand: break
            j=cand[0]; used.add(j); qj=segs[j][2]
            if tuple(qj[-1])!=start: qj=qj[::-1]
            pre.insert(0,qj[:-1]); start=tuple(qj[0]); c=min(c,segs[j][1])
        chains.append((nm,c,np.concatenate(pre+pts)))
print('chains',len(chains),time.time()-t0,flush=True)

import pickle
G=1200
def zz(v): return (v<<1)^(v>>63)
def varints(arr,out):
    for v in arr:
        v=int(v)
        while v>=128: out.append((v&127)|128); v>>=7
        out.append(v)
items=[]
for nm,c,q in chains:
    lat=q[0,1]/1e5; cl=np.cos(np.radians(lat))
    x=(q[:,0]*cl).astype(np.float64); y=q[:,1].astype(np.float64)
    if np.hypot(np.diff(x),np.diff(y)).sum()*1.113<35: continue
    k=np.zeros(len(q),np.bool_); dp(x,y,2.5,k); q=q[k]
    items.append((nm,c,q,q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()))
print('items',len(items),flush=True)
def enc(ls,ox,oy):
    nl=sorted(set(r[0] for r in ls)); ni={n:i for i,n in enumerate(nl)}
    nb='\n'.join(nl).encode('utf-8')
    out=bytearray(); varints([len(nb)],out); out+=nb; varints([len(ls)],out)
    for r in sorted(ls,key=lambda r:r[1]):
        nm,c,q=r[0],r[1],r[2]
        varints([ni[nm]],out); out.append(c); varints([len(q)],out)
        d=q.copy(); d[0,0]-=ox; d[0,1]-=oy; d[1:]=np.diff(q,axis=0)
        varints([zz(int(v)) for v in d.ravel()],out)
    return base64.b64encode(gzip.compress(bytes(out),9))
od='/home/user/coles-vs-woolies/names'; os.makedirs(od,exist_ok=True)
idx={}; LIM=300000
def bucket(ls,RS):
    RDEG=RS/G; b=collections.defaultdict(list)
    for r in ls:
        ix0=int((r[3]/1e5-112)//RDEG); ix1=int((r[4]/1e5-112)//RDEG); iy0=int((-9-r[6]/1e5)//RDEG); iy1=int((-9-r[5]/1e5)//RDEG)
        for ix in range(ix0,ix1+1):
            for iy in range(iy0,iy1+1): b[(ix,iy)].append(r)
    return b
def go(ls,RS,ix,iy):
    RDEG=RS/G; ox=int(round((112+ix*RDEG)*1e5)); oy=int(round((-9-iy*RDEG)*1e5))
    b=enc(ls,ox,oy)
    if len(b)>LIM and RS>256:
        sub=bucket(ls,RS//2)
        for (jx,jy),l2 in sub.items():
            if 2*ix<=jx<=2*ix+1 and 2*iy<=jy<=2*iy+1: go(l2,RS//2,jx,jy)
        return
    open(f'{od}/{RS}_{ix}_{iy}.txt','wb').write(b); idx[f'{RS}_{ix}_{iy}']=len(b)
for (ix,iy),ls in bucket(items,2048).items():
    if 0<=ix<=30 and 0<=iy<=25: go(ls,2048,ix,iy)
json.dump(idx,open(od+'/index.json','w'),separators=(',',':'))
v=np.array(list(idx.values())); print('files',len(v),'MB',v.sum()/1e6,'max',v.max(),'pct',np.percentile(v,[50,90,99]),collections.Counter(k.split('_')[0] for k in idx))
