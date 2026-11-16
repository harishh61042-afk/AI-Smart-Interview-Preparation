-- Multiple-choice interview update: manual alternative to `flask --app run upgrade-db`.
-- Run ONCE in MySQL Workbench against smart_interview_db. It only ADDS columns; nothing is deleted or changed.
-- (If a statement says "Duplicate column name", that column already exists: skip it. `flask --app run upgrade-db` does this check for you.)
USE smart_interview_db;

ALTER TABLE interview_questions ADD COLUMN options JSON NULL;
ALTER TABLE interview_questions ADD COLUMN correct_index INTEGER NULL;
ALTER TABLE interview_questions ADD COLUMN explanation TEXT NULL;

ALTER TABLE interview_answers ADD COLUMN selected_index INTEGER NULL;
ALTER TABLE interview_answers ADD COLUMN is_correct BOOLEAN NULL;

-- existing rows become 'text' = interviews taken with typed answers (still viewable, not continuable)
ALTER TABLE interview_sessions ADD COLUMN quiz_format VARCHAR(10) NOT NULL DEFAULT 'text';
ALTER TABLE interview_sessions ADD COLUMN correct_count INTEGER NULL;
ALTER TABLE interview_sessions ADD COLUMN incorrect_count INTEGER NULL;
ALTER TABLE interview_sessions ADD COLUMN score_pct FLOAT NULL;
