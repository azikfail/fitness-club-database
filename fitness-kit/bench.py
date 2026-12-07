from pathlib import Path
import json,statistics,re,time,sys

from db import connect
q="SELECT COUNT(*) FROM visits WHERE entered_at>='2025-09-15' AND entered_at<'2025-09-16'"
with connect() as db,db.cursor() as c:
    results={}
    for phase in ['before','after']:
        if phase=='after':c.execute('CREATE INDEX ix_visit_time ON visits(entered_at)')
        c.execute('ANALYZE TABLE visits');c.fetchall()
        c.execute('EXPLAIN '+q);cols=[x[0] for x in c.description];ex=dict(zip(cols,c.fetchone()))
        c.execute(q);n=c.fetchone()[0]
        records=[];plans=[]
        for i in range(8):
            c.execute('EXPLAIN ANALYZE '+q);p=c.fetchone()[0]
            elapsed=float(re.search(r'actual time=[\d.]+\.\.([\d.]+)',p)[1])
            if i: records.append(elapsed);plans.append(p)
        results[phase]=dict(explain=ex,n=n,times=records,median=statistics.median(records),plan=plans[3])
    (Path(__file__).parent/'protocols'/'bench.json').write_text(json.dumps(results,default=str,indent=2))
    print(json.dumps(results,default=str,indent=1))
