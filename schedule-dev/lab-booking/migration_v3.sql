-- Миграция v3: пары и дни недели для генерации слотов, пары 6 и 7
-- Запустить один раз:
--   source app.env
--   PSQL_URL=$(echo $DATABASE_URL | sed 's/postgresql+asyncpg/postgresql/')
--   psql "$PSQL_URL" -f migration_v3.sql

ALTER TABLE disciplines
    ADD COLUMN IF NOT EXISTS enabled_pairs JSON NOT NULL DEFAULT '[1,2,3,4,5]';

ALTER TABLE disciplines
    ADD COLUMN IF NOT EXISTS enabled_days JSON NOT NULL DEFAULT '[0,1,2,3,4]';
