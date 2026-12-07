CREATE DATABASE IF NOT EXISTS fitness_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE fitness_test;
CREATE TABLE clients (
 client_id INT PRIMARY KEY AUTO_INCREMENT,
 last_name VARCHAR(80) NOT NULL, first_name VARCHAR(80) NOT NULL,
 phone VARCHAR(20) NOT NULL, registered_at DATE NOT NULL
) ENGINE=InnoDB;
CREATE TABLE tariffs (
 tariff_id INT PRIMARY KEY AUTO_INCREMENT, tariff_name VARCHAR(100) NOT NULL UNIQUE,
 base_price DECIMAL(10,2) NOT NULL CHECK(base_price>=0),
 description TEXT NULL, is_active BOOLEAN NOT NULL CHECK(is_active IN (0,1))
) ENGINE=InnoDB;
CREATE TABLE memberships (
 membership_id INT PRIMARY KEY AUTO_INCREMENT, client_id INT NOT NULL, tariff_id INT NOT NULL,
 purchased_at DATE NOT NULL, start_date DATE NOT NULL, end_date DATE NOT NULL,
 sale_price DECIMAL(10,2) NOT NULL CHECK(sale_price>=0),
 visit_limit INT NULL CHECK(visit_limit IS NULL OR visit_limit>0),
 CHECK(purchased_at<=start_date AND start_date<=end_date),
 INDEX ix_member_period(client_id,start_date,end_date),
 FOREIGN KEY(client_id) REFERENCES clients(client_id) ON DELETE RESTRICT,
 FOREIGN KEY(tariff_id) REFERENCES tariffs(tariff_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
CREATE TABLE trainers (
 trainer_id INT PRIMARY KEY AUTO_INCREMENT, last_name VARCHAR(80) NOT NULL,
 first_name VARCHAR(80) NOT NULL, specialization VARCHAR(100) NOT NULL, phone VARCHAR(20) NOT NULL
) ENGINE=InnoDB;
CREATE TABLE sessions (
 session_id INT PRIMARY KEY AUTO_INCREMENT, trainer_id INT NOT NULL,
 title VARCHAR(100) NOT NULL, starts_at DATETIME NOT NULL, ends_at DATETIME NOT NULL,
 capacity INT NOT NULL CHECK(capacity>0), CHECK(ends_at>starts_at),
 INDEX ix_trainer_time(trainer_id,starts_at),
 FOREIGN KEY(trainer_id) REFERENCES trainers(trainer_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
CREATE TABLE bookings (
 membership_id INT NOT NULL, session_id INT NOT NULL, booked_at DATETIME NOT NULL,
 status VARCHAR(12) CHARACTER SET ascii COLLATE ascii_bin NOT NULL
 CHECK(status IN ('booked','attended','absent','cancelled')),
 PRIMARY KEY(membership_id,session_id), INDEX ix_seats(session_id,status),
 FOREIGN KEY(membership_id) REFERENCES memberships(membership_id) ON DELETE RESTRICT,
 FOREIGN KEY(session_id) REFERENCES sessions(session_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
CREATE TABLE visits (
 visit_id INT PRIMARY KEY AUTO_INCREMENT, membership_id INT NOT NULL,
 entered_at DATETIME NOT NULL, exited_at DATETIME NULL,
 CHECK(exited_at IS NULL OR exited_at>entered_at),
 UNIQUE KEY uq_visit(membership_id,entered_at),
 FOREIGN KEY(membership_id) REFERENCES memberships(membership_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
USE fitness_test;

DELIMITER //

CREATE PROCEDURE sell(p_client INT,p_tariff INT,p_buy DATE,p_start DATE,p_end DATE,p_price DECIMAL(10,2),p_limit INT)
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT client_id INTO found_id FROM clients WHERE client_id=p_client FOR UPDATE;
 IF EXISTS(SELECT 1 FROM memberships WHERE client_id=p_client AND start_date<=p_end AND end_date>=p_start)
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E01 membership overlap'; END IF;
 INSERT INTO memberships(client_id,tariff_id,purchased_at,start_date,end_date,sale_price,visit_limit)
 VALUES(p_client,p_tariff,p_buy,p_start,p_end,p_price,p_limit);
 COMMIT;
END//

CREATE PROCEDURE schedule_session(p_trainer INT,p_title VARCHAR(100),p_start DATETIME,p_end DATETIME,p_cap INT)
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT trainer_id INTO found_id FROM trainers WHERE trainer_id=p_trainer FOR UPDATE;
 IF EXISTS(SELECT 1 FROM sessions WHERE trainer_id=p_trainer AND starts_at<p_end AND ends_at>p_start)
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E07 trainer overlap'; END IF;
 INSERT INTO sessions(trainer_id,title,starts_at,ends_at,capacity) VALUES(p_trainer,p_title,p_start,p_end,p_cap);
 COMMIT;
END//

CREATE PROCEDURE reserve_seat(p_member INT,p_session INT,p_time DATETIME)
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 DECLARE ts DATETIME; DECLARE cap INT; DECLARE prev VARCHAR(12);
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT starts_at,capacity INTO ts,cap FROM sessions WHERE session_id=p_session FOR UPDATE;
 IF NOT EXISTS(SELECT 1 FROM memberships WHERE membership_id=p_member AND DATE(ts) BETWEEN start_date AND end_date)
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E02 membership invalid on session date'; END IF;
 IF p_time>ts THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='booking time after start'; END IF;
 SELECT MAX(status) INTO prev FROM bookings WHERE membership_id=p_member AND session_id=p_session;
 IF prev IS NOT NULL AND prev<>'cancelled' THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='already reserved'; END IF;
 IF (SELECT COUNT(*) FROM bookings WHERE session_id=p_session AND status IN ('booked','attended','absent'))>=cap
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E03 group full'; END IF;
 IF prev IS NULL THEN
   INSERT INTO bookings VALUES(p_member,p_session,p_time,'booked');
 ELSE UPDATE bookings SET status='booked',booked_at=p_time WHERE membership_id=p_member AND session_id=p_session; END IF;
 COMMIT;
END//

CREATE PROCEDURE check_in(p_member INT,p_time DATETIME)
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 DECLARE cid INT; DECLARE lo,hi DATE; DECLARE lim INT;
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT client_id,start_date,end_date,visit_limit INTO cid,lo,hi,lim FROM memberships WHERE membership_id=p_member;
 SELECT client_id INTO found_id FROM clients WHERE client_id=cid FOR UPDATE;
 IF cid IS NULL OR DATE(p_time) NOT BETWEEN lo AND hi THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E04 inactive membership'; END IF;
 IF lim IS NOT NULL AND (SELECT COUNT(*) FROM visits WHERE membership_id=p_member)>=lim
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E05 visits exhausted'; END IF;
 IF EXISTS(SELECT 1 FROM visits v JOIN memberships m USING(membership_id) WHERE m.client_id=cid AND (v.exited_at IS NULL OR v.exited_at>p_time))
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='E06 overlapping or open visit'; END IF;
 INSERT INTO visits(membership_id,entered_at) VALUES(p_member,p_time);
 COMMIT;
END//

CREATE PROCEDURE check_out(p_visit INT,p_time DATETIME)
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT m.client_id INTO found_id FROM memberships m JOIN visits v USING(membership_id) WHERE v.visit_id=p_visit;
 SELECT client_id INTO found_id FROM clients WHERE client_id=found_id FOR UPDATE;
 UPDATE visits SET exited_at=p_time WHERE visit_id=p_visit AND exited_at IS NULL AND p_time>entered_at;
 IF ROW_COUNT()<>1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='invalid checkout'; END IF;
 COMMIT;
END//

CREATE PROCEDURE cancel_booking(p_member INT,p_session INT)
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT session_id INTO found_id FROM sessions WHERE session_id=p_session FOR UPDATE;
 UPDATE bookings SET status='cancelled' WHERE session_id=p_session AND membership_id=p_member AND status='booked';
 IF ROW_COUNT()<>1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='no active booking'; END IF;
 COMMIT;
END//

CREATE PROCEDURE mark_attendance(p_member INT,p_session INT,p_status VARCHAR(12))
SQL SECURITY DEFINER
BEGIN
 DECLARE found_id INT;
 
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
 START TRANSACTION;
 SELECT trainer_id INTO found_id FROM sessions WHERE session_id=p_session FOR UPDATE;
 IF SUBSTRING_INDEX(USER(),'@',1)<>CONCAT('coach_',found_id) OR p_status NOT IN ('attended','absent')
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='coach scope or status denied'; END IF;
 UPDATE bookings SET status=p_status WHERE membership_id=p_member AND session_id=p_session AND status='booked';
 IF ROW_COUNT()<>1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='no active booking'; END IF;
 COMMIT;
END//

CREATE TRIGGER booking_transition BEFORE UPDATE ON bookings FOR EACH ROW
BEGIN
 IF NEW.membership_id<>OLD.membership_id OR NEW.session_id<>OLD.session_id
 OR NOT (NEW.status=OLD.status OR (OLD.status='booked' AND NEW.status IN ('cancelled','absent','attended'))
 OR (OLD.status='cancelled' AND NEW.status='booked'))
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='invalid booking transition'; END IF;
END//
DELIMITER ;

