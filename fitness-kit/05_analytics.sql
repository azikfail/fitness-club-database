USE fitness;
SET @d1='2025-01-01', @d2='2026-01-01', @asof='2025-12-31';
-- 1. Входы и число уникальных посетителей за период.
SELECT COUNT(*) entries,COUNT(DISTINCT m.client_id) distinct_clients
FROM visits v JOIN memberships m USING(membership_id)
WHERE entered_at>=@d1 AND entered_at<@d2;
-- 2. Входы по часам в будни, включая нулевые значения.
WITH RECURSIVE cal(d) AS (SELECT CAST(@d1 AS DATE) UNION ALL
 SELECT d+INTERVAL 1 DAY FROM cal WHERE d+INTERVAL 1 DAY<@d2),
hours(h) AS (SELECT 7 UNION ALL SELECT h+1 FROM hours WHERE h<21)
SELECT h.h, SUM(COALESCE(e.entries,0)) entries,COUNT(*) days,
 ROUND(AVG(COALESCE(e.entries,0)),2) mean_entries
FROM cal CROSS JOIN hours h LEFT JOIN hourly_entries e ON e.d=cal.d AND e.h=h.h
WHERE WEEKDAY(cal.d)<5 GROUP BY h.h ORDER BY h.h;
-- 3. Продажи и входы агрегируются по месяцу и тарифу до соединения.
WITH sold AS (
 SELECT DATE_FORMAT(purchased_at,'%Y-%m') ym,tariff_id,COUNT(*) sales,SUM(sale_price) revenue
 FROM memberships WHERE purchased_at>=@d1 AND purchased_at<@d2 GROUP BY ym,tariff_id
), arrivals AS (
 SELECT DATE_FORMAT(entered_at,'%Y-%m') ym,m.tariff_id,COUNT(*) entries
 FROM visits v JOIN memberships m USING(membership_id)
 WHERE entered_at>=@d1 AND entered_at<@d2 GROUP BY ym,m.tariff_id
), keys_used AS (SELECT ym,tariff_id FROM sold UNION SELECT ym,tariff_id FROM arrivals)
SELECT k.ym,k.tariff_id,COALESCE(s.sales,0) sales,COALESCE(s.revenue,0) revenue,
 COALESCE(a.entries,0) entries FROM keys_used k LEFT JOIN sold s USING(ym,tariff_id)
 LEFT JOIN arrivals a USING(ym,tariff_id) ORDER BY k.ym,k.tariff_id;
-- 4. Когорты с закрытым окном. Дата наблюдения задана отдельно.
SELECT cohort,eligible,renewed,ROUND(100*renewed/eligible,1) pct FROM cohort_retention
WHERE closed_on<=@asof AND cohort>=@d1 AND cohort<@d2 ORDER BY cohort;
-- 5. Заполняемость с однократным учётом вместимости занятия.
SELECT trainer_id,COUNT(*) sessions,SUM(attended) attended,SUM(capacity) places,
 ROUND(100*SUM(attended)/NULLIF(SUM(capacity),0),1) pct FROM daily_sessions
WHERE d>=@d1 AND d<@d2 GROUP BY trainer_id ORDER BY pct DESC;
