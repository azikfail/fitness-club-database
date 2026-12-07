import json
import math
import statistics as stats
from pathlib import Path

from db import connect

root = Path(__file__).resolve().parent
out = root / "protocols/revision-stats.json"
with connect() as db, db.cursor() as cur:
    cur.execute("SELECT VERSION()")
    version = cur.fetchone()[0]
    cur.execute("SELECT MIN(end_date), MIN(start_date) FROM memberships")
    first_end, first_start = cur.fetchone()
    cur.execute("SELECT TIMESTAMPDIFF(SECOND,entered_at,exited_at)/60.0 FROM visits WHERE exited_at >= entered_at AND entered_at >= '2025-01-01' AND entered_at < '2026-01-01'")
    minutes = [float(row[0]) for row in cur.fetchall()]
    cur.execute("""WITH counts AS (
      SELECT m.client_id, COUNT(*) n FROM visits v JOIN memberships m USING(membership_id)
      WHERE v.entered_at >= '2025-01-01' AND v.entered_at < '2026-01-01' GROUP BY m.client_id
    ) SELECT COALESCE(n,0) FROM clients LEFT JOIN counts USING (client_id)""")
    visits = [row[0] for row in cur.fetchall()]
    cur.execute("""WITH timeline AS (
        SELECT client_id,tariff_id,start_date,end_date,membership_id,
               LEAD(start_date) OVER (PARTITION BY client_id ORDER BY start_date,membership_id) next_start
        FROM memberships
    ), eligible AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY start_date,membership_id) rn
        FROM timeline WHERE end_date >= '2025-01-01' AND DATE_ADD(end_date,INTERVAL 30 DAY) <= '2025-12-31'
    ) SELECT t.tariff_name,
          SUM(CASE WHEN e.next_start BETWEEN DATE_ADD(e.end_date,INTERVAL 1 DAY)
                                        AND DATE_ADD(e.end_date,INTERVAL 30 DAY) THEN 1 ELSE 0 END),
          COUNT(*)
        FROM eligible e JOIN tariffs t USING(tariff_id) WHERE rn=1
        GROUP BY t.tariff_id,t.tariff_name ORDER BY t.tariff_id""")
    groups = [(t,int(r),int(n-r)) for t,r,n in cur.fetchall()]
    cur.execute("SELECT 9,COUNT(*) FROM visits WHERE entered_at >= '2025-09-01' AND entered_at < '2025-10-01'")
    september = [(int(m),int(n)) for m,n in cur.fetchall()]

def describe(x):
    return dict(n=len(x), mean=stats.mean(x), median=stats.median(x),
                quartiles=stats.quantiles(x,n=4,method="inclusive"), sd=stats.pstdev(x))

total = sum(a+b for _,a,b in groups)
col = sum(a for _,a,_ in groups)
chi = 0
expected_min = total
for _, a, b in groups:
    for observed, count in ((a,col),(b,total-col)):
        expected = (a+b)*count/total
        expected_min = min(expected_min,expected)
        chi += (observed-expected)**2/expected
assert len(groups)==3 and expected_min>=5
assert sum(visits)==20000 and len(visits)==500 and september==[(9,3291)]
report = dict(mysql=version, first_end=str(first_end), first_start=str(first_start),
              durations=describe(minutes), visits=describe(visits), zero_clients=visits.count(0),
              tariff_renewal=groups, n=total, chi2=chi, df=2, p=math.exp(-chi/2), expected_min=expected_min,
              september=september)
out.write_text(json.dumps(report, ensure_ascii=False, indent=2),encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))

