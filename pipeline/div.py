import re, requests, fsspec, pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc, sys
base="https://overturemaps-us-west-2.s3.amazonaws.com/"
x=requests.get(base+"?list-type=2&prefix=release/2026-11-18.0/theme=divisions/type=division/").text
keys=re.findall(r"<Key>([^<]*\.parquet)</Key>",x)
fs=fsspec.filesystem("http"); out=[]
for k in keys:
    pf=pq.ParquetFile(fs.open(base+k, block_size=4<<20)); md=pf.metadata
    names=[md.row_group(0).column(i).path_in_schema for i in range(md.num_columns)]
    ix=names.index("bbox.xmin"); iy=names.index("bbox.ymin")
    rgs=[r for r in range(md.num_row_groups) if md.row_group(r).column(ix).statistics.max>=112 and md.row_group(r).column(ix).statistics.min<=154.5 and md.row_group(r).column(iy).statistics.max>=-44.5 and md.row_group(r).column(iy).statistics.min<=-9]
    print(k[-30:],md.num_row_groups,len(rgs),pf.schema_arrow.names,file=sys.stderr)
    if not rgs: continue
    cols=[c for c in ["names","subtype","class","population","bbox","country","region","prominence"] if c in pf.schema_arrow.names]
    t=pf.read_row_groups(rgs,columns=cols)
    t=t.filter(pc.equal(t["country"],"AU"))
    out.append(t)
t=pa.concat_tables(out); pq.write_table(t,'div_au.parquet'); print(t.num_rows)
