import re, requests, fsspec, pyarrow.parquet as pq
base="https://overturemaps-us-west-2.s3.amazonaws.com/"
keys=[];tok=None
while True:
    u=base+"?list-type=2&prefix=release/2026-11-18.0/theme=transportation/type=segment/"+("&continuation-token="+requests.utils.quote(tok) if tok else "")
    x=requests.get(u).text
    keys+=re.findall(r"<Key>([^<]*\.parquet)</Key>",x)
    m=re.search(r"<NextContinuationToken>([^<]*)",x)
    if not m: break
    tok=m.group(1)
print(len(keys))
fs=fsspec.filesystem("http")
import concurrent.futures as cf
def scan(k):
    pf=pq.ParquetFile(fs.open(base+k, block_size=1<<20))
    md=pf.metadata
    names=[md.row_group(0).column(i).path_in_schema for i in range(md.num_columns)]
    ix=names.index("bbox.xmin"); iy=names.index("bbox.ymin")
    hits=[];rows=0
    for r in range(md.num_row_groups):
        rg=md.row_group(r); sx=rg.column(ix).statistics; sy=rg.column(iy).statistics
        if sx.max>=112 and sx.min<=154.5 and sy.max>=-44.5 and sy.min<=-9:
            hits.append(r); rows+=rg.num_rows
    return k,hits,rows,md.num_row_groups
res=list(cf.ThreadPoolExecutor(16).map(scan,keys))
import json
json.dump([r for r in res if r[1]],open('rhits.json','w'))
print(sum(len(r[1]) for r in res), sum(r[2] for r in res), [ (r[0][-20:],len(r[1]),r[3]) for r in res if r[1]][:20])
