import numpy as np, collections, gzip, base64, os, json, shutil
lines=np.load('lines_s.npy',allow_pickle=True)
G=1200; RS=2048  # squares per region
RDEG=RS/G
def zz(v): return (v<<1)^(v>>63)
def varints(arr,out):
    for v in arr:
        v=int(v)
        while v>=128: out.append((v&127)|128); v>>=7
        out.append(v)
regions=collections.defaultdict(list); major=[]
for c,q in lines:
    lon=q[:,0]/1e5; lat=q[:,1]/1e5
    ix0=int((lon.min()-112)//RDEG); ix1=int((lon.max()-112)//RDEG); iy0=int((-9-lat.max())//RDEG); iy1=int((-9-lat.min())//RDEG)
    for ix in range(ix0,ix1+1):
        for iy in range(iy0,iy1+1): regions[(ix,iy)].append((c,q))
    if c<=3: major.append((c,q))
def enc(ls,ox,oy):
    out=bytearray(); varints([len(ls)],out)
    for c,q in ls:
        out.append(c); varints([len(q)],out)
        d=q.copy(); d[0,0]-=ox; d[0,1]-=oy; d[1:]=np.diff(q,axis=0)
        varints([zz(int(v)) for v in d.ravel()],out)
    return bytes(out)
od='/home/user/coles-vs-woolies/roads'; shutil.rmtree(od,ignore_errors=True); os.makedirs(od)
tot=0; idx={}
for (ix,iy),ls in regions.items():
    if not (0<=ix<=30 and 0<=iy<=25): continue
    ox=int(round((112+ix*RDEG)*1e5)); oy=int(round((-9-iy*RDEG)*1e5))
    b=base64.b64encode(gzip.compress(enc(ls,ox,oy),9))
    open(f'{od}/r{ix}_{iy}.txt','wb').write(b); tot+=len(b); idx[f'{ix}_{iy}']=len(b)
import importlib.util,sys
from rsimp_fn import dp
mj=[]
for c,q in major:
    lat=q[0,1]/1e5; x=(q[:,0]*np.cos(np.radians(lat))).astype(np.float64); y=q[:,1].astype(np.float64)
    k=np.zeros(len(q),np.bool_); dp(x,y,10.0,k); mj.append((c,q[k]))
print('major pts',sum(len(q) for _,q in mj))
mb=base64.b64encode(gzip.compress(enc(mj,11200000,-900000),9))
open('/home/user/coles-vs-woolies/roads_major.txt','wb').write(mb)
json.dump(idx,open('/home/user/coles-vs-woolies/roads/index.json','w'))
print('regions',len(idx),'total MB',tot/1e6,'max',max(idx.values())/1e6,'major MB',len(mb)/1e6, 'major lines',len(major))
