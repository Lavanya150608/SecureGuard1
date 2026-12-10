-- Legacy one-time SQL migration. For a safe, repeatable migration, run
-- `python migrate_attendance_location.py` from the backend directory instead.
-- Existing attendance rows remain unchanged and retain a NULL source.
ALTER TABLE attendance
    ADD COLUMN check_in_location_method VARCHAR(16) NULL,
    ADD COLUMN check_out_location_method VARCHAR(16) NULL;
