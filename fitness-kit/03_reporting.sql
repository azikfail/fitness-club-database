USE fitness;
CREATE VIEW active_memberships AS
 SELECT membership_id,client_id,tariff_id,end_date,visit_limit FROM memberships
 WHERE CURRENT_DATE BETWEEN start_date AND end_date;
CREATE VIEW monthly_sales AS
 SELECT DATE_SUB(purchased_at,INTERVAL DAYOFMONTH(purchased_at)-1 DAY) month_start,tariff_id,
        COUNT(*) sales,SUM(sale_price) revenue
 FROM memberships GROUP BY month_start,tariff_id;
CREATE VIEW daily_sales AS
 SELECT purchased_at d,tariff_id,COUNT(*) sales,SUM(sale_price) revenue
 FROM memberships GROUP BY purchased_at,tariff_id;
CREATE VIEW hourly_entries AS
 SELECT DATE(entered_at) d,HOUR(entered_at) h,COUNT(*) entries
 FROM visits GROUP BY DATE(entered_at),HOUR(entered_at);
CREATE VIEW daily_sessions AS
 SELECT DATE(s.starts_at) d,s.trainer_id,s.session_id,s.capacity,
        COUNT(CASE WHEN b.status='attended' THEN 1 END) attended
 FROM sessions s LEFT JOIN bookings b USING(session_id)
 WHERE s.ends_at<CURRENT_TIMESTAMP GROUP BY d,s.trainer_id,s.session_id,s.capacity;
CREATE VIEW cohort_retention AS
 WITH history AS (
   SELECT client_id,end_date,
          DATE_SUB(end_date,INTERVAL DAYOFMONTH(end_date)-1 DAY) cohort,
          LEAD(start_date) OVER(PARTITION BY client_id ORDER BY start_date) next_start
   FROM memberships
 ), ranked AS (
   SELECT history.*,ROW_NUMBER() OVER(PARTITION BY client_id,cohort ORDER BY end_date DESC) rn FROM history
 )
 SELECT cohort,COUNT(*) eligible,
        SUM(CASE WHEN next_start BETWEEN end_date+INTERVAL 1 DAY AND end_date+INTERVAL 30 DAY THEN 1 ELSE 0 END) renewed,
        MAX(end_date)+INTERVAL 30 DAY closed_on
 FROM ranked WHERE rn=1 GROUP BY cohort;
CREATE VIEW coach_roster AS
 SELECT s.session_id,s.starts_at,b.membership_id,c.last_name,c.first_name,b.status
 FROM sessions s JOIN bookings b USING(session_id) JOIN memberships m USING(membership_id) JOIN clients c USING(client_id)
 WHERE SUBSTRING_INDEX(USER(),'@',1)=CONCAT('coach_',s.trainer_id);
CREATE ROLE IF NOT EXISTS 'club_admin','club_coach','club_manager';
GRANT SELECT,INSERT,UPDATE(last_name,first_name,phone) ON fitness.clients TO 'club_admin';
GRANT SELECT ON fitness.memberships TO 'club_admin';
GRANT SELECT ON fitness.tariffs TO 'club_admin';
GRANT SELECT ON fitness.sessions TO 'club_admin';
GRANT SELECT ON fitness.active_memberships TO 'club_admin';
GRANT EXECUTE ON PROCEDURE fitness.sell TO 'club_admin';
GRANT EXECUTE ON PROCEDURE fitness.schedule_session TO 'club_admin';
GRANT EXECUTE ON PROCEDURE fitness.reserve_seat TO 'club_admin';
GRANT EXECUTE ON PROCEDURE fitness.cancel_booking TO 'club_admin';
GRANT EXECUTE ON PROCEDURE fitness.check_in TO 'club_admin';
GRANT EXECUTE ON PROCEDURE fitness.check_out TO 'club_admin';
GRANT SELECT ON fitness.coach_roster TO 'club_coach';
GRANT EXECUTE ON PROCEDURE fitness.mark_attendance TO 'club_coach';
GRANT SELECT ON fitness.daily_sales TO 'club_manager';
GRANT SELECT ON fitness.hourly_entries TO 'club_manager';
GRANT SELECT ON fitness.daily_sessions TO 'club_manager';
GRANT SELECT ON fitness.cohort_retention TO 'club_manager';
GRANT SELECT ON fitness.monthly_sales TO 'club_manager';
