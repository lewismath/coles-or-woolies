import re, requests, fsspec, pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc, sys
base="https://overturemaps-us-west-2.s3.amazonaws.com/"
x=requests.get(base+"?list-type=2&prefix=release/2026-11-18.0/theme=places/type=place/").text
keys=re.findall(r"<Key>([^<]*\.parquet)</Key>",x)
fs=fsspec.filesystem("http")
out=[]
for k in keys:
    f=fs.open(base+k, block_size=8*1024*1024)
    pf=pq.ParquetFile(f)
    md=pf.metadata; sch=pf.schema_arrow
    # find column indices for bbox.xmin, bbox.ymin
    names=[md.row_group(0).column(i).path_in_schema for i in range(md.num_columns)]
    ix=names.index("bbox.xmin"); iy=names.index("bbox.ymin")
    rgs=[]
    for r in range(md.num_row_groups):
        rg=md.row_group(r); sx=rg.column(ix).statistics; sy=rg.column(iy).statistics
        if sx.max>=112 and sx.min<=154.5 and sy.max>=-44.5 and sy.min<=-9: rgs.append(r)
    print(k[-40:], md.num_row_groups, len(rgs), file=sys.stderr, flush=True)
    if not rgs: continue
    t=pf.read_row_groups(rgs, columns=["id","names","brand","categories","bbox","addresses","basic_category","operating_status"] if "basic_category" in sch.names else ["id","names","brand","categories","bbox","addresses"])
    xm=pc.struct_field(t["bbox"],"xmin"); ym=pc.struct_field(t["bbox"],"ymin")
    m=pc.and_(pc.and_(pc.greater_equal(xm,112),pc.less_equal(xm,154.5)),pc.and_(pc.greater_equal(ym,-44.5),pc.less_equal(ym,-9)))
    t=t.filter(m)
    out.append(t); print("  rows",t.num_rows,file=sys.stderr,flush=True)
t=pa.concat_tables(out, promote_options="default")
pq.write_table(t,"places_au.parquet")
print(t.num_rows)
