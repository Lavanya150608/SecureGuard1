-- Run once against DB_NAME before using guard attendance location capture.
-- Existing attendance rows remain unchanged with NULL coordinates.
ALTER TABLE attendance
    ADD COLUMN check_in_latitude DECIMAL(10, 7) NULL,
    ADD COLUMN check_in_longitude DECIMAL(10, 7) NULL,
    ADD COLUMN check_out_latitude DECIMAL(10, 7) NULL,
    ADD COLUMN check_out_longitude DECIMAL(10, 7) NULL;