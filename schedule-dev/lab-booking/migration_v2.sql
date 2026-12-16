-- Миграция v2: частичный уникальный индекс + поле attended
-- Запустить один раз на production БД:
--   psql $DATABASE_URL -f migration_v2.sql

-- 1. Удалить старое ограничение (запрещало повторную запись после отмены)
ALTER TABLE bookings DROP CONSTRAINT IF EXISTS one_booking_per_user;

-- 2. Добавить столбец отметки посещения
ALTER TABLE bookings ADD COLUMN IF NOT EXISTS attended BOOLEAN DEFAULT NULL;

-- 3. Создать частичный уникальный индекс — только активные записи
--    Позволяет студенту снова записаться на слот после отмены
CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking_per_user
    ON bookings (slot_id, moodle_user_id)
    WHERE status = 'active';
