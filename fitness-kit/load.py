"""One atomic initial import; rerunning on a populated database fails before writing."""
import csv
import json
from pathlib import Path
from db import connect
DIR=Path(__file__).parent/'data'
order=['clients','tariffs','trainers','memberships','sessions','bookings','visits']
def read_rows(t):
    if t=='visits':
        with (DIR/'visits.jsonl').open() as f:return [json.loads(line) for line in f]
    with (DIR/(t+'.csv')).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
audits={
 'overlap memberships':'''SELECT COUNT(*) FROM memberships a JOIN memberships b ON a.client_id=b.client_id
 AND a.membership_id<b.membership_id AND a.start_date<=b.end_date AND b.start_date<=a.end_date''',
 'invalid booking':'''SELECT COUNT(*) FROM bookings JOIN sessions USING(session_id) JOIN memberships USING(membership_id)
 WHERE DATE(starts_at) NOT BETWEEN start_date AND end_date''',
 'capacity':'''SELECT COUNT(*) FROM (SELECT session_id FROM bookings JOIN sessions USING(session_id)
 WHERE status IN ('booked','attended','absent') GROUP BY session_id,capacity HAVING COUNT(*)>capacity) x''',
 'invalid visit':'''SELECT COUNT(*) FROM visits JOIN memberships USING(membership_id)
 WHERE DATE(entered_at) NOT BETWEEN start_date AND end_date''',
 'limit':'''SELECT COUNT(*) FROM (SELECT membership_id FROM visits JOIN memberships USING(membership_id)
 GROUP BY membership_id,visit_limit HAVING COUNT(*)>visit_limit) x''',
 'unclosed or overlapping visit':'''SELECT COUNT(*) FROM (SELECT exited_at,
 LEAD(entered_at) OVER(PARTITION BY client_id ORDER BY entered_at) nxt FROM visits JOIN memberships USING(membership_id)) v
 WHERE nxt IS NOT NULL AND (exited_at IS NULL OR nxt<exited_at)''',
 'trainer overlap':'''SELECT COUNT(*) FROM sessions a JOIN sessions b ON a.trainer_id=b.trainer_id AND
 a.session_id<b.session_id AND a.starts_at<b.ends_at AND b.starts_at<a.ends_at'''
}
def run():
    with connect() as db,db.cursor() as c:
        c.execute("SELECT GET_LOCK('fitness.initial_import',15)")
        if c.fetchone()[0] != 1:raise RuntimeError('Import is locked')
        db.begin()
        try:
            for t in order:
                c.execute(f'SELECT COUNT(*) FROM {t}')
                if c.fetchone()[0]:raise ValueError('Initial import requires empty tables')
                source=read_rows(t);cols=list(source[0])
                c.execute(f"CREATE TEMPORARY TABLE st_{t} ("+','.join(f'{col} VARCHAR(160)' for col in cols)+')')
                values=[tuple(str(r[col]).strip() if r[col] not in ('',None) else None for col in cols) for r in source]
                c.executemany(f"INSERT INTO st_{t} VALUES ("+','.join(['%s']*len(cols))+')',values)
                query=f"SELECT DISTINCT "+','.join('s.'+k for k in cols)+f" FROM st_{t} s"
                if t=='visits':
                    c.execute("SELECT COUNT(*) FROM st_visits s WHERE NOT EXISTS(SELECT 1 FROM memberships m WHERE m.membership_id=s.membership_id)")
                    print('Orphan turnstile rows rejected:',c.fetchone()[0])
                    query+=' JOIN memberships m ON m.membership_id=s.membership_id'
                c.execute(f"INSERT INTO {t} ("+','.join(cols)+') '+query)
                print(t,len(source),'->',c.rowcount)
            for title,q in audits.items():
                c.execute(q);n=c.fetchone()[0];print(title,n)
                if n:raise ValueError(title)
            db.commit()
        except Exception:
            db.rollback();raise
if __name__=='__main__':run()
