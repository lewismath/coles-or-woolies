import pyarrow.parquet as pq, numpy as np, struct, json, collections, base64, os, gzip
CLS={'motorway':0,'trunk':1,'primary':2,'secondary':3,'tertiary':4,'residential':5,'unclassified':6,'living_street':7,
     'motorway_link':0,'trunk_link':1,'primary_link':2,'secondary_link':3,'tertiary_link':4}
t=pq.read_table('roads_au.parquet').to_pydict()
Q=100000  # 1e-5 deg units
lines=[]
for g,st,cl in zip(t['geometry'],t['subtype'],t['class']):
    if st!='road' or cl not in CLS: continue
    bo='<' if g[0]==1 else '>'
    typ=struct.unpack(bo+'I',g[1:5])[0]
    if typ%1000!=2: continue
    n=struct.unpack(bo+'I',g[5:9])[0]
    a=np.frombuffer(g,dtype=bo+'f8',count=2*n,offset=9).reshape(n,2)
    q=np.round(a*Q).astype(np.int64)
    keep=np.ones(len(q),bool); keep[1:]=np.any(np.diff(q,axis=0)!=0,axis=1); q=q[keep]
    if len(q)<2: continue
    lines.append((CLS[cl],q))
print('lines',len(lines),'points',sum(len(q) for _,q in lines))
np.save('lines.npy',np.array(lines,dtype=object),allow_pickle=True)
