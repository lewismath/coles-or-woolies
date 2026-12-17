import json, fsspec, pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc, concurrent.futures as cf, sys
base="https://overturemaps-us-west-2.s3.amazonaws.com/"
hits=json.load(open('rhits.json'))
fs=fsspec.filesystem("http")
jobs=[(k,r) for k,h,_,_ in hits for r in h]
pf0=pq.ParquetFile(fs.open(base+jobs[0][0],block_size=4<<20)); print(pf0.schema_arrow.names,file=sys.stderr)
def get(job):
    k,r=job
    for a in range(4):
        try:
            pf=pq.ParquetFile(fs.open(base+k, block_size=4<<20))
            t=pf.read_row_group(r,columns=["geometry","bbox","subtype","class"])
            b=t["bbox"];xmin=pc.struct_field(b,"xmin");ymin=pc.struct_field(b,"ymin")
            m=pc.and_(pc.and_(pc.greater_equal(xmin,112),pc.less_equal(xmin,154.5)),pc.and_(pc.greater_equal(ymin,-44.5),pc.less_equal(ymin,-9)))
            t=t.filter(m)
            return pa.table({"geometry":t["geometry"],"subtype":t["subtype"],"class":t["class"]})
        except Exception as e: err=e
    raise err
out=[]
with cf.ThreadPoolExecutor(24) as ex:
    for i,t in enumerate(ex.map(get,jobs)):
        out.append(t)
        if i%40==0: print(i,len(jobs),file=sys.stderr,flush=True)
t=pa.concat_tables(out); pq.write_table(t,"roads_au.parquet"); print(t.num_rows)
