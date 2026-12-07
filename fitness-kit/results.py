from pathlib import Path
import json,sys

from db import connect
q={
'counts':"SELECT (SELECT COUNT(*) FROM clients),(SELECT COUNT(*) FROM memberships),(SELECT COUNT(*) FROM visits),(SELECT COUNT(*) FROM bookings), (SELECT COUNT(DISTINCT client_id) FROM visits JOIN memberships USING(membership_id)),(SELECT SUM(sale_price) FROM memberships)",
'months':"""WITH v AS(SELECT MONTH(d) m,SUM(entries) n FROM hourly_entries GROUP BY m), s AS(SELECT MONTH(d) m,SUM(sales) sold,SUM(revenue) rev FROM daily_sales GROUP BY m) SELECT v.m,n,sold,rev FROM v JOIN s USING(m) ORDER BY m""",
'cohorts':"SELECT DATE_FORMAT(cohort,'%Y-%m'),eligible,renewed,ROUND(renewed*100/eligible,1) FROM cohort_retention WHERE closed_on<='2025-12-31' ORDER BY cohort",
'trainers':"SELECT trainer_id,COUNT(*),SUM(attended),SUM(capacity),ROUND(100*SUM(attended)/SUM(capacity),1) p FROM daily_sessions GROUP BY trainer_id ORDER BY p DESC",
'rates':"SELECT tariff_name,COUNT(*),SUM(sale_price) FROM memberships JOIN tariffs USING(tariff_id) GROUP BY tariff_id ORDER BY tariff_id",
'hours':"SELECT h,SUM(entries),ROUND(SUM(entries)/261,2) FROM hourly_entries WHERE WEEKDAY(d)<5 GROUP BY h ORDER BY h",
'states':"SELECT status,COUNT(*) FROM bookings GROUP BY status ORDER BY status",
'customers':"SELECT COUNT(DISTINCT client_id),COUNT(*) FROM memberships",
'emptydays':"SELECT 365-COUNT(DISTINCT d) FROM hourly_entries",
'groups':"SELECT SUM(attended),SUM(capacity) FROM daily_sessions"
}
with connect() as db,db.cursor() as c:
 out={}
 for key,s in q.items():c.execute(s);out[key]=c.fetchall()
 (Path(__file__).parent/'protocols'/'results.json').write_text(json.dumps(out,default=str,ensure_ascii=False,indent=2), encoding='utf-8')
