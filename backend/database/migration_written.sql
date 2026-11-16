-- Written-answer update (mixed multiple-choice + written/spoken answers).
-- Run ONCE on a database that already has the multiple-choice update (your v3 database). Existing questions become 'mcq'.
-- Easier alternative:  flask --app run upgrade-db   (adds only what is missing; safe to run twice)
ALTER TABLE interview_questions ADD COLUMN kind VARCHAR(10) NOT NULL DEFAULT 'mcq';
ALTER TABLE answer_evaluations ADD COLUMN communication FLOAT NULL;
ALTER TABLE interview_answers ADD COLUMN input_method VARCHAR(10) NULL;
