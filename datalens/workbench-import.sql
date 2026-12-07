CREATE DATABASE IF NOT EXISTS fitness CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE fitness;
CREATE TABLE clients (
 client_id INT PRIMARY KEY AUTO_INCREMENT,
 last_name VARCHAR(80) NOT NULL, first_name VARCHAR(80) NOT NULL,
 phone VARCHAR(20) NOT NULL, registered_at DATE NOT NULL
) ENGINE=InnoDB;
CREATE TABLE tariffs (
 tariff_id INT PRIMARY KEY AUTO_INCREMENT, tariff_name VARCHAR(100) NOT NULL UNIQUE,
 base_price DECIMAL(10,2) NOT NULL ,
 description TEXT NULL, is_active BOOLEAN NOT NULL 
) ENGINE=InnoDB;
CREATE TABLE memberships (
 membership_id INT PRIMARY KEY AUTO_INCREMENT, client_id INT NOT NULL, tariff_id INT NOT NULL,
 purchased_at DATE NOT NULL, start_date DATE NOT NULL, end_date DATE NOT NULL,
 sale_price DECIMAL(10,2) NOT NULL ,
 visit_limit INT NULL ,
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
 capacity INT NOT NULL ,
 INDEX ix_trainer_time(trainer_id,starts_at),
 FOREIGN KEY(trainer_id) REFERENCES trainers(trainer_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
CREATE TABLE bookings (
 membership_id INT NOT NULL, session_id INT NOT NULL, booked_at DATETIME NOT NULL,
 status VARCHAR(12) CHARACTER SET ascii COLLATE ascii_bin NOT NULL
 ,
 PRIMARY KEY(membership_id,session_id), INDEX ix_seats(session_id,status),
 FOREIGN KEY(membership_id) REFERENCES memberships(membership_id) ON DELETE RESTRICT,
 FOREIGN KEY(session_id) REFERENCES sessions(session_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
CREATE TABLE visits (
 visit_id INT PRIMARY KEY AUTO_INCREMENT, membership_id INT NOT NULL,
 entered_at DATETIME NOT NULL, exited_at DATETIME NULL,
 UNIQUE KEY uq_visit(membership_id,entered_at),
 FOREIGN KEY(membership_id) REFERENCES memberships(membership_id) ON DELETE RESTRICT
) ENGINE=InnoDB;
