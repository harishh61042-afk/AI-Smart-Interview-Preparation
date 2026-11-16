-- Run in MySQL Workbench or:  mysql -u root -p < database/schema.sql
-- Creates only the database and an optional dedicated user. The tables are created by SQLAlchemy:
--     flask --app run init-db
CREATE DATABASE IF NOT EXISTS smart_interview_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Optional: a least-privilege user (change the password, then put the same values in .env)
-- CREATE USER 'smartprep'@'localhost' IDENTIFIED BY 'change-this-password';
-- GRANT ALL PRIVILEGES ON smart_interview_db.* TO 'smartprep'@'localhost';
-- FLUSH PRIVILEGES;
