-- Russian case-insensitive search must work in clusters created with locale C.
-- PostgreSQL 18's built-in collation is independent of the host OS locale.
ALTER TABLE parking_lots ALTER COLUMN name TYPE TEXT COLLATE "pg_unicode_fast";
ALTER TABLE parking_lots ALTER COLUMN address TYPE TEXT COLLATE "pg_unicode_fast";
