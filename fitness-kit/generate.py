"""Generate CSV tables and a JSON Lines turnstile journal; no real identities."""
import csv
import json
import random
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
R = random.Random(2026)
OUT = Path(__file__).parent / 'data'
OUT.mkdir(exist_ok=True)
first = date(2025, 1, 1)
last = date(2025, 12, 31)
day = timedelta(days=1)
def stamp(d,h,m=0):
    return datetime.combine(d,time(h,m))
def csv_table(name,columns,rows):
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(columns.split());w.writerows(rows)
clients=[]; memberships=[]; trainers=[]; sessions=[]; bookings=[]; visits=[]
rates=['Базовый','Свободный','Длительный']
prices=[3000,5400,7800]
csv_table('tariffs','tariff_id tariff_name base_price description is_active',
          [(i+1,n,prices[i],None,1) for i,n in enumerate(rates)])
disciplines=['Йога','Силовая','Пилатес','Мобилити','Круговая']
for i in range(1,11):
    trainers.append((i,'Тренер'+str(i),'Инструктор',disciplines[(i-1)%5],f'TEST-T-{i:03}'))
csv_table('trainers','trainer_id last_name first_name specialization phone',trainers)
days=[first+i*day for i in range(365)]
def sale(cid,start,reg):
    rate=R.choices([1,2,3],[5,3,2])[0]
    duration={1:60,2:90,3:120}[rate]
    buy=max(reg,start-R.randint(0,5)*day)
    return (len(memberships)+1,cid,rate,buy,start,start+(duration-1)*day,
            prices[rate-1]*R.choice([100,100,90])//100,50 if rate==1 else None)
for cid in range(1,501):
    start=R.choices(days,weights=[5 if d.month in (1,9) else 1 for d in days])[0]
    reg=max(first,start-R.randint(0,7)*day)
    clients.append((cid,'Клиент'+str((cid-1)%70),'Имя'+str(cid),f'TEST-C-{(cid-1)//2:04}',reg))
    memberships.append(sale(cid,start,reg))
eligible=[m for m in memberships if m[5]+day<=last]
# Some clients buy the next membership within 30 days, others return later.
for m in R.sample(eligible,300):
    gap=R.choice([1,1,4,12,23,30,31,45])
    nxt=min(last,m[5]+gap*day)
    memberships.append(sale(m[1],nxt,m[5]-5*day))
csv_table('clients','client_id last_name first_name phone registered_at',clients)
csv_table('memberships','membership_id client_id tariff_id purchased_at start_date end_date sale_price visit_limit',memberships)
active={d:[m for m in memberships if m[4]<=d<=m[5]] for d in days}
busy=set(); attended={}; booked_day=set()
for sid in range(1,601):
    while True:
        d=R.choice(days[6:]);tr=R.randint(1,10);h=R.choice([9,12,14,17,18,19,20])
        if (tr,d,h) not in busy and len(active[d])>=10:break
    busy.add((tr,d,h));ts=stamp(d,h);cap=R.choice([8,10,12,15])
    sessions.append((sid,tr,disciplines[(tr-1)%5],ts,ts+timedelta(minutes=50),cap))
    candidates=[m for m in active[d] if (m[1],d) not in booked_day]
    for m in R.sample(candidates,min(len(candidates),7 if sid<=400 else 6)):
        booked_day.add((m[1],d))
        status=R.choices(['attended','absent','cancelled'],[80 if h>=17 else 59,12,14])[0]
        bt=ts-timedelta(minutes=R.randint(10,240))
        bookings.append((m[0],sid,bt,status))
        if status=='attended':
            entered=ts-timedelta(minutes=R.randint(5,20))
            attended[m[1],d]=(m[0],entered,ts+timedelta(minutes=R.randint(51,75)))
csv_table('sessions','session_id trainer_id title starts_at ends_at capacity',sessions)
csv_table('bookings','membership_id session_id booked_at status',bookings)
visit_by_day=dict(attended);counts=defaultdict(int)
for mid,_,_ in attended.values():counts[mid]+=1
weights=[(5 if d.month in (1,9) else 1.5)*(1 if d.weekday()<5 else .65) for d in days]
while len(visit_by_day)<20000:
    d=R.choices(days,weights=weights)[0]
    if not active[d] or d==first:continue
    m=R.choice(active[d])
    if (m[1],d) in visit_by_day or (m[7] and counts[m[0]]>=m[7]):continue
    h=R.choices(list(range(7,22)),[1,2,3,3,2,4,3,2,3,4,8,13,19,10,4])[0]
    t=stamp(d,h,R.randrange(60))
    visit_by_day[m[1],d]=(m[0],t,t+timedelta(minutes=R.randint(40,110)))
    counts[m[0]]+=1
with (OUT/'visits.jsonl').open('w') as f:
    for vid,(mid,ts,te) in enumerate(sorted(visit_by_day.values(),key=lambda s:s[1]),1):
        item=dict(visit_id=vid,membership_id=mid,entered_at=str(ts),exited_at=str(te))
        f.write(json.dumps(item)+'\n')
    f.write(json.dumps(item)+'\n')
    f.write(json.dumps({**item,'visit_id':20001,'membership_id':999999})+'\n')
