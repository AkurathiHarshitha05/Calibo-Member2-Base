CREATE DATABASE IF NOT EXISTS campus_maintenance_tracker

USE campus_maintenance_tracker;

CREATE TABLE IF NOT EXISTS maintenance_requests (
    request_id INT NOT NULL AUTO_INCREMENT,
    location VARCHAR(100) NOT NULL,
    description VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    PRIMARY KEY (request_id),
    CONSTRAINT chk_maintenance_request_status
      CHECK (status IN ('open', 'in_progress', 'resolved'))
);
