USE fitness;
-- Продажи и входы агрегируются раздельно, затем соединяются по месяцу.
WITH v AS (
 SELECT MONTH(entered_at) mon, COUNT(*) entries FROM visits
 WHERE entered_at >= '2025-01-01' AND entered_at < '2026-01-01' GROUP BY mon
), s AS (
 SELECT MONTH(purchased_at) mon, COUNT(*) sales, SUM(sale_price) revenue
 FROM memberships WHERE purchased_at BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY mon
) SELECT mon,entries,sales,revenue FROM v JOIN s USING(mon) ORDER BY mon;
-- Числители и знаменатели закрытых когорт.
SELECT cohort,renewed,eligible,ROUND(100*renewed/eligible,2) pct
FROM cohort_retention WHERE closed_on <= '2025-12-31' ORDER BY cohort;
-- Проверка охвата часовой сетки. Праздничные будни включены.
SELECT COUNT(*) total,
 SUM(WEEKDAY(entered_at)>=5) weekend,
 SUM(HOUR(entered_at) NOT BETWEEN 7 AND 21) outside_hours
FROM visits WHERE entered_at >= '2025-01-01' AND entered_at < '2026-01-01';
-- Статусы состоявшихся занятий на фиксированную дату наблюдения.
SELECT b.status,COUNT(*) n FROM bookings b JOIN sessions s USING(session_id)
WHERE s.ends_at < '2026-01-01' GROUP BY b.status;
-- Явка и действующие записи относительно вместимости всех завершённых занятий.
WITH b AS (
 SELECT session_id,SUM(status='attended') attended,
 SUM(status IN ('booked','attended','absent')) reserved
 FROM bookings GROUP BY session_id
) SELECT SUM(COALESCE(attended,0)) attended,SUM(COALESCE(reserved,0)) reserved,
 SUM(capacity) capacity FROM sessions LEFT JOIN b USING(session_id)
WHERE ends_at < '2026-01-01';
-- По одному первому абонементу с закрытым окном на клиента.
WITH timeline AS (
 SELECT *,LEAD(start_date) OVER(PARTITION BY client_id ORDER BY start_date,membership_id) next_start
 FROM memberships
), eligible AS (
 SELECT *,ROW_NUMBER() OVER(PARTITION BY client_id ORDER BY start_date,membership_id) rn
 FROM timeline WHERE end_date >= '2025-01-01' AND end_date+INTERVAL 30 DAY <= '2025-12-31'
) SELECT tariff_id,COUNT(*) eligible,
 SUM(CASE WHEN next_start BETWEEN end_date+INTERVAL 1 DAY AND end_date+INTERVAL 30 DAY THEN 1 ELSE 0 END) renewed
FROM eligible WHERE rn=1 GROUP BY tariff_id ORDER BY tariff_id;
-- Ряды для медиан, квартилей и генерального стандартного отклонения.
SELECT TIMESTAMPDIFF(SECOND,entered_at,exited_at)/60.0 minutes
FROM visits WHERE entered_at >= '2025-01-01' AND entered_at < '2026-01-01'
AND exited_at >= entered_at;
SELECT c.client_id,COUNT(v.visit_id) visits FROM clients c
LEFT JOIN memberships m USING(client_id)
LEFT JOIN visits v ON v.membership_id=m.membership_id
 AND v.entered_at >= '2025-01-01' AND v.entered_at < '2026-01-01'
GROUP BY c.client_id ORDER BY c.client_id;
