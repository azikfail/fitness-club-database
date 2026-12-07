-- Шаблон. Перед применением на отдельном учебном экземпляре задайте свои пароли.
-- Только для изолированного учебного сервера. Замените учебные пароли перед применением.
USE fitness;
GRANT SELECT ON fitness.trainers TO 'club_admin';
GRANT SELECT ON fitness.bookings TO 'club_admin';
GRANT SELECT ON fitness.visits TO 'club_admin';
-- Справочники администратор читает. Изменения тарифов выполняет владелец схемы.
CREATE USER IF NOT EXISTS 'course_admin'@'localhost' IDENTIFIED BY '<SET_COURSE_ADMIN_PASSWORD>';
CREATE USER IF NOT EXISTS 'coach_1'@'localhost' IDENTIFIED BY '<SET_COURSE_COACH_PASSWORD>';
CREATE USER IF NOT EXISTS 'course_report'@'localhost' IDENTIFIED BY '<SET_COURSE_REPORT_PASSWORD>';
GRANT 'club_admin' TO 'course_admin'@'localhost';
GRANT 'club_coach' TO 'coach_1'@'localhost';
GRANT 'club_manager' TO 'course_report'@'localhost';
SET DEFAULT ROLE 'club_admin' TO 'course_admin'@'localhost';
SET DEFAULT ROLE 'club_coach' TO 'coach_1'@'localhost';
SET DEFAULT ROLE 'club_manager' TO 'course_report'@'localhost';
