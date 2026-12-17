import json, fsspec, pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc, concurrent.futures as cf, sys
base="https://overturemaps-us-west-2.s3.amazonaws.com/"
hits=json.load(open('bhits.json'))
fs=fsspec.filesystem("http")
jobs=[(k,r) for k,h,_,_ in hits for r in h]
def get(job):
    k,r=job
    for a in range(4):
        try:
            pf=pq.ParquetFile(fs.open(base+k, block_size=4<<20))
            cols=[c for c in ["bbox","subtype","class"] if c in pf.schema_arrow.names]
            t=pf.read_row_group(r,columns=cols)
            b=t["bbox"]
            xmin=pc.struct_field(b,"xmin");xmax=pc.struct_field(b,"xmax");ymin=pc.struct_field(b,"ymin");ymax=pc.struct_field(b,"ymax")
            m=pc.and_(pc.and_(pc.greater_equal(xmin,112),pc.less_equal(xmin,154.5)),pc.and_(pc.greater_equal(ymin,-44.5),pc.less_equal(ymin,-9)))
            return pa.table({"xmin":xmin,"xmax":xmax,"ymin":ymin,"ymax":ymax,"subtype":t["subtype"],"class":t["class"]}).filter(m)
        except Exception as e:
            err=e
    raise err
out=[];n=0
with cf.ThreadPoolExecutor(24) as ex:
    for t in ex.map(get,jobs):
        out.append(t); n+=1
        if n%50==0: print(n,len(jobs),file=sys.stderr,flush=True)
t=pa.concat_tables(out); pq.write_table(t,"bld_au.parquet"); print(t.num_rows)
