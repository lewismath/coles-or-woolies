import duckdb, numpy as np, pandas as pd
c=duckdb.connect()
df=c.sql(r"""select *, taxonomy.primary tp, coalesce(websites[1],'') web from 's2.parquet'
 where regexp_matches(lower(name), '^\s*(coles|woolworths)\b')""").df()
df['chain']=np.where(df.name.str.lower().str.strip().str.startswith('coles'),'C','W')
bad_name=r'express|caltex|petrol|fuel|liquor|rewards|distribution|\bdc\b|warehouse|myer|online|pick ?up|direct|office|head|support|car ?park|parking|atm|bws|dan murphy|reddy|ampol|\beg\b|shell|chemist|pharmacy|cafe|insurance|mobile|financial|money|group|limited|ltd|team|service|club|management|loading|dock|trolley|toilet|cellar|bay$|metrogo|fresh store|customer|delivery|depot|centre$|plaza$'
bad_web=r'colesexpress|coles-express|woolworthspetrol|caltex|ampol|reddyexpress|liquorland|bws\.com|danmurphys|firstchoice|vintagecellars|shell'
ok_tp={'grocery_store','supermarket','shopping','shopping_mall','department_store','convenience_store','food_and_beverage_store',None}
df['why']=''
df.loc[df.name.str.lower().str.contains(bad_name),'why']+='name '
df.loc[df.web.str.lower().str.contains(bad_web),'why']+='web '
df.loc[~df.tp.isin(ok_tp)&df.tp.notna(),'why']+='cat:'+df.tp.fillna('')+' '
df.loc[df.st.fillna('open')!='open','why']+='closed '
df.loc[~((df.lon>=112.5)&(df.lon<=154)&(df.lat<=-10)&(df.lat>=-44)),'why']+='bbox '
keep=df[df.why=='']
print('raw',len(df),'kept',len(keep)); print(keep.groupby(['chain','tp'],dropna=False).size())
# convenience_store survivors
print(keep[keep.tp=='convenience_store'][['name','web','ds']].to_string()[:3000])
keep.to_parquet('keep.parquet')
