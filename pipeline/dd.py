import pandas as pd, numpy as np, re, sys
k=pd.read_parquet('keep2.parquet')
R=6371000
def norm(n):
    n=n.lower().strip(); n=re.sub(r'^(coles|woolworths)\s*(supermarket|local|metro|central)?\s*','',n); return n.strip()
k['nn']=k.name.apply(norm)
def dedupe(d,rad,conf):
    d=d[(d.conf>=conf)|d.sid.notna()].copy()
    # merge exact sid first
    d['score']=d.sid.notna()*4+d.ds.apply(lambda x:'AllThePlaces' in list(x))*3+(d.nn!='')*1+d.conf
    d=d.sort_values('score',ascending=False)
    d=d[~(d.sid.notna()&d.sid.duplicated())]
    lat=np.radians(d.lat.values);lon=np.radians(d.lon.values);nn=d.nn.values;sid=d.sid.values
    used=np.zeros(len(d),bool);keep=[]
    for i in range(len(d)):
        if used[i]: continue
        dist=np.hypot((lon-lon[i])*np.cos(lat[i])*R,(lat-lat[i])*R)
        cand=(dist<rad)&~used
        # do not merge two different known store IDs
        if isinstance(sid[i],str):
            cand&=~np.array([isinstance(s,str) and s!=sid[i] for s in sid])
        # do not merge two different explicit suburb names unless very close
        diffname=np.array([(a!='' and nn[i]!='' and a!=nn[i]) for a in nn])
        cand&=~(diffname&(dist>150))
        used|=cand; used[i]=True; keep.append(i)
    return d.iloc[keep]
out=pd.concat([dedupe(k[k.chain==ch],400,0.7) for ch in 'CW'])
print(out[out.tp!='grocery_store'][['chain','name','tp','web']].to_string()[:4000])
print(out.name.str.lower().str.extract(r'^(coles|woolworths)\s*(\w*)')[1].value_counts().head(12))
out['state']=out.reg.fillna('').str.replace('AU-','')
out[['chain','name','lon','lat','loc','state','fmt','sid','tp']].to_parquet('stores_final.parquet')
