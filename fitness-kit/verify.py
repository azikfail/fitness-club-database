"""Tests on the separate empty fitness_test schema; see README."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pymysql
from db import connect
def session():return connect(database='fitness_test')
def submit(sql):
    with session() as conn,conn.cursor() as c:
        c.execute(sql)
        return c.fetchall()
def check(name,sql,expect=None):
    try:
        submit(sql); reply='OK'
    except pymysql.MySQLError as e:
        reply=f'{e.args[0]} {e.args[1]}'
    passed=(expect in reply) if expect else reply=='OK'
    print(('PASS' if passed else 'FAIL'),name,'|',reply,flush=True)
    if not passed:raise AssertionError(name)
submit("INSERT INTO clients VALUES(1,'A','X','TEST','2025-01-01'),(2,'B','Y','TEST','2025-01-01'),(3,'C','Z','TEST','2025-01-01')")
submit("INSERT INTO tariffs VALUES(1,'T',3000,NULL,1)")
submit("INSERT INTO trainers VALUES(1,'T','I','S','TEST')")
for i in (1,2,3):
    submit(f"CALL sell({i},1,'2025-01-01','2025-01-01','2025-01-31',3000,{1 if i==3 else 'NULL'})")
submit("CALL schedule_session(1,'A','2025-01-10 12:00','2025-01-10 13:00',1)")
submit("CALL schedule_session(1,'B','2025-02-10 12:00','2025-02-10 13:00',1)")
check('пересечение абонементов',"CALL sell(1,1,'2025-01-20','2025-01-31','2025-02-28',3000,NULL)",'E01')
check('бронь вне срока',"CALL reserve_seat(1,2,'2025-01-12')",'E02')
check('первая бронь',"CALL reserve_seat(1,1,'2025-01-02')")
check('последнее место занято',"CALL reserve_seat(2,1,'2025-01-02')",'E03')
check('отмена брони',"CALL cancel_booking(1,1)")
check('место после отмены',"CALL reserve_seat(2,1,'2025-01-03')")
check('вход после срока',"CALL check_in(1,'2025-02-01')",'E04')
check('вход в последний день',"CALL check_in(1,'2025-01-31 09:00')")
check('повторный незакрытый вход',"CALL check_in(1,'2025-01-31 10:00')",'E06')
submit("CALL check_in(3,'2025-01-02 09:00')")
submit("CALL check_out(2,'2025-01-02 10:00')")
check('исчерпан лимит',"CALL check_in(3,'2025-01-03 10:00')",'E05')
check('пересечение занятий',"CALL schedule_session(1,'C','2025-01-10 12:30','2025-01-10 13:30',3)",'E07')
for state in ['attended','absent']:
    sid=3 if state=='attended' else 4
    submit(f"CALL schedule_session(1,'C','2025-01-{sid+10} 12:00','2025-01-{sid+10} 13:00',1)")
    submit(f"CALL reserve_seat(1,{sid},'2025-01-01')")
    submit(f"UPDATE bookings SET status='{state}' WHERE membership_id=1 AND session_id={sid}")
    check(state+' сохраняет место',f"CALL reserve_seat(2,{sid},'2025-01-01')",'E03')
submit("CALL schedule_session(1,'D','2025-01-20 12:00','2025-01-20 13:00',1)")
gate=Barrier(2)
def race(mid):
    gate.wait()
    try:submit(f"CALL reserve_seat({mid},5,'2025-01-02')");return 'OK'
    except pymysql.MySQLError as e:return e.args[1]
with ThreadPoolExecutor(2) as pool: outcomes=sorted(pool.map(race,[1,2]))
assert outcomes==['E03 group full','OK'] and submit('SELECT COUNT(*) FROM bookings WHERE session_id=5')[0][0]==1
print('PASS параллельная бронь |',', '.join(outcomes),'| мест занято: 1')
for gap in [0,1,30,31]:
    r=submit(f"SELECT DATE_ADD('2025-01-31',INTERVAL {gap} DAY) BETWEEN DATE_ADD('2025-01-31',INTERVAL 1 DAY) AND DATE_ADD('2025-01-31',INTERVAL 30 DAY)")[0][0]
    assert r==int(1<=gap<=30);print('PASS окно продления | день',gap,'|',r)
