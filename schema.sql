CREATE DATABASE IF NOT EXISTS airport;
USE airport;

CREATE TABLE IF NOT EXISTS flights (
    flight_id INT PRIMARY KEY AUTO_INCREMENT,
    flight_number VARCHAR(10) UNIQUE NOT NULL,
    airline VARCHAR(50),
    source VARCHAR(50),
    destination VARCHAR(50),
    departure_time DATETIME,
    arrival_time DATETIME,
    status VARCHAR(20) DEFAULT 'Scheduled',
    last_status_update DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS passengers (
    passenger_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    flight_id INT NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    seat_number VARCHAR(10),
    status VARCHAR(20) DEFAULT 'Not Checked-in',
    last_status_update DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (flight_id) REFERENCES flights(flight_id)
      ON DELETE CASCADE ON UPDATE CASCADE
);
