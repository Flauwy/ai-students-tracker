# Сервис записи в лабораторию · Технический проект
## LTI 1.1 + FastAPI + PostgreSQL + React · актуальная версия

---

## 1. Контекст и цель

Студенты университета записываются на индивидуальные занятия в лабораторию
робототехники / нейронных сетей через **Moodle**: отдельная регистрация не нужна,
авторизация — через LTI 1.1.

Преподаватель создаёт дисциплины (название, трек, период, требуемое число посещений,
разрешённые пары и дни недели), система автоматически генерирует временные слоты.
Студент выбирает слот через тепловой календарь и записывается. Преподаватель
просматривает все записи, ставит посещаемость, блокирует слоты, экспортирует CSV.

---

## 2. Стек технологий

| Слой | Технология |
|---|---|
| Python | 3.12 |
| БД | PostgreSQL 14 |
| Веб-фреймворк | FastAPI ≥ 0.111 |
| ASGI-сервер | Hypercorn (Netangels) |
| ORM | SQLAlchemy async ≥ 2.0 |
| Миграции | Ручные SQL-файлы (`migration_v*.sql`) |
| Драйвер БД | asyncpg |
| LTI-библиотека | PyLTI |
| Фронтенд | React 18 + Vite 5 |
| HTTP-клиент | Axios |
| Хостинг | Netangels (Python ASGI) |

---

## 3. Структура проекта

```
lab-booking/
├── backend/
│   └── app/
│       ├── main.py               # FastAPI app, lifespan, CORS
│       ├── asgi.py               # точка входа Hypercorn
│       ├── config.py             # pydantic-settings
│       ├── constants.py          # PAIR_TIMES, PAIR_LABELS (пары 1–7)
│       ├── database.py           # async engine, sessionmaker
│       ├── models/
│       │   ├── room.py           # Room
│       │   ├── discipline.py     # Discipline (enabled_pairs, enabled_days)
│       │   ├── slot.py           # Slot
│       │   └── booking.py        # Booking (attended, discipline_id)
│       ├── schemas/
│       │   ├── lti.py            # TokenPayload (с discipline_id)
│       │   ├── slot.py           # SlotOut (с room_name)
│       │   ├── booking.py        # BookingOut, AdminBookingOut, AttendanceUpdate
│       │   └── discipline.py     # DisciplineCreate/Out (enabled_pairs, enabled_days)
│       ├── routers/
│       │   ├── lti.py            # POST /lti/launch
│       │   ├── slots.py          # CRUD слотов + toggle_block
│       │   ├── bookings.py       # бронирование, отмена, прогресс
│       │   ├── disciplines.py    # CRUD дисциплин + генерация слотов
│       │   ├── labs.py           # GET /rooms (аудитории)
│       │   └── admin.py          # все записи, посещаемость, экспорт, lti-config
│       ├── services/
│       │   ├── lti_service.py    # верификация подписи, JWT
│       │   └── booking_service.py # enrich_slot, deadline-check
│       └── middleware/
│           └── session.py        # require_instructor, require_any
├── frontend/
│   └── src/
│       ├── App.jsx               # роутинг по токену, роль → View
│       ├── api/client.js         # Axios instance (JWT из sessionStorage)
│       ├── pages/
│       │   ├── StudentView.jsx   # выбор дисциплины, тепловой календарь, мои записи
│       │   └── InstructorView.jsx # дисциплины, все записи, посещаемость, экспорт
│       └── components/
│           └── HeatCalendar.jsx  # тепловой календарь слотов
├── migration_v2.sql              # partial unique index, attended
├── migration_v3.sql              # enabled_pairs, enabled_days
└── .env.example
```

---

## 4. Схема базы данных

```sql
-- Аудитории
CREATE TABLE rooms (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(255) NOT NULL UNIQUE,
    capacity   INT NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Дисциплины
CREATE TABLE disciplines (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    track           VARCHAR(50),           -- 'robotics' | 'neural'
    date_from       DATE NOT NULL,
    date_to         DATE NOT NULL,
    required_visits INT NOT NULL DEFAULT 1,
    enabled_pairs   JSON NOT NULL DEFAULT '[1,2,3,4,5]',  -- номера пар
    enabled_days    JSON NOT NULL DEFAULT '[0,1,2,3,4]',  -- 0=Пн … 4=Пт
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Слоты (генерируются автоматически при создании дисциплины)
CREATE TABLE slots (
    id            SERIAL PRIMARY KEY,
    room_id       INT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    discipline_id INT REFERENCES disciplines(id) ON DELETE SET NULL,
    date          DATE NOT NULL,
    pair_number   INT NOT NULL,           -- 1–7
    capacity      INT NOT NULL DEFAULT 1,
    is_blocked    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Бронирования
CREATE TABLE bookings (
    id              SERIAL PRIMARY KEY,
    slot_id         INT NOT NULL REFERENCES slots(id) ON DELETE CASCADE,
    discipline_id   INT REFERENCES disciplines(id) ON DELETE SET NULL,
    moodle_user_id  VARCHAR(255) NOT NULL,
    user_email      VARCHAR(255),
    user_fullname   VARCHAR(255),
    course_id       VARCHAR(255),
    status          VARCHAR(20) NOT NULL DEFAULT 'active',
                    -- active | cancelled
    attended        BOOLEAN DEFAULT NULL, -- NULL=не отмечено, true=пришёл, false=не пришёл
    booked_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    cancelled_at    TIMESTAMPTZ
);

-- Частичный unique-индекс: один активный слот на пользователя
-- (повторная запись после отмены разрешена)
CREATE UNIQUE INDEX one_active_booking_per_user
    ON bookings (slot_id, moodle_user_id) WHERE status = 'active';
```

### Пары (PAIR_TIMES)

| № пары | Время |
|---|---|
| 1 | 08:30–10:00 |
| 2 | 10:15–11:45 |
| 3 | 12:00–13:30 |
| 4 | 14:15–15:45 |
| 5 | 16:00–17:30 |
| 6 | 17:40–19:10 |
| 7 | 19:15–20:40 |

---

## 5. LTI 1.1 — принцип работы

```
Студент нажимает элемент курса в Moodle
    │
    │  1. POST /lti/launch  (Moodle формирует с HMAC-SHA1 подписью)
    ▼
Backend:
    - Верификация подписи (PyLTI)
    - Извлечение user_id, roles, email, name, context_id
    - Опционально: custom_discipline_id → дисциплина предзадана для курса
    - Создание JWT (30 мин)
    - Redirect → FRONTEND_URL?token=<jwt>
    │
    ▼
React App:
    - Декодирует JWT из URL (sessionStorage)
    - role == "instructor" → InstructorView
    - role == "student"    → StudentView
```

### LTI custom parameters

Для привязки дисциплины к конкретному курсу Moodle преподаватель добавляет
в настройки элемента «Внешний инструмент» параметр:

```
custom_discipline_id = 5
```

Тогда студент сразу попадает в интерфейс записи выбранной дисциплины,
минуя экран выбора дисциплины.

### JWT payload

```json
{
  "sub": "moodle_user_id_123",
  "email": "student@urfu.ru",
  "name": "Иван Иванов",
  "role": "student",
  "course_id": "course_456",
  "discipline_id": 5,
  "exp": 1234567890
}
```

Поле `discipline_id` присутствует только если передан `custom_discipline_id`.

---

## 6. API эндпоинты

Все `/api/*` требуют заголовка `Authorization: Bearer <jwt>`.

### LTI
```
POST /lti/launch          — точка входа из Moodle, возвращает redirect с JWT
```

### Аудитории
```
GET  /api/rooms           — список аудиторий
```

### Дисциплины
```
GET    /api/disciplines                    — список дисциплин
POST   /api/disciplines                    — создать дисциплину [только Instructor]
DELETE /api/disciplines/{id}               — удалить дисциплину [только Instructor]
```

При создании дисциплины слоты генерируются автоматически:
перебирается каждый день в диапазоне `date_from`–`date_to`, если день
недели входит в `enabled_days` — создаются слоты для каждой пары из `enabled_pairs`
(первая доступная аудитория с `capacity ≥ 1`).

### Слоты
```
GET   /api/slots?discipline_id=N           — слоты дисциплины (студент)
GET   /api/slots/all                       — все слоты [только Instructor]
PATCH /api/slots/{id}/block                — заблокировать / разблокировать [Instructor]
```

Блокировка слота автоматически отменяет все активные записи на него.

### Бронирования
```
GET    /api/bookings/my                         — мои записи (студент)
GET    /api/bookings/my/progress?discipline_id= — прогресс: нужно/записано/осталось
POST   /api/bookings                            — записаться на слот
DELETE /api/bookings/{id}                       — отменить запись
```

Ограничения:
- Запись только на слоты **после сегодня** (дедлайн — завтра и позже).
- Один активный слот на пользователя (частичный unique index).

### Администрирование [только Instructor]
```
GET    /api/admin/bookings                      — все записи (фильтр: discipline_id, date, name)
PATCH  /api/admin/bookings/{id}/attend          — отметить посещаемость (true/false/null)
GET    /api/admin/bookings/export               — скачать CSV
GET    /api/admin/lti-config                    — ключ и секрет для Moodle
```

### Системные
```
GET /health                                     — healthcheck
```

---

## 7. Ключевые модели (SQLAlchemy)

### Booking

```python
class Booking(Base):
    __tablename__ = "bookings"

    id              = Column(Integer, primary_key=True)
    slot_id         = Column(Integer, ForeignKey("slots.id"), nullable=False)
    discipline_id   = Column(Integer, ForeignKey("disciplines.id"), nullable=True)
    moodle_user_id  = Column(String(255), nullable=False)
    user_email      = Column(String(255))
    user_fullname   = Column(String(255))
    course_id       = Column(String(255))
    status          = Column(String(20), default="active")
    attended        = Column(Boolean, nullable=True)
    booked_at       = Column(DateTime(timezone=True), server_default=func.now())
    cancelled_at    = Column(DateTime(timezone=True))

    __table_args__ = (
        Index(
            "one_active_booking_per_user",
            "slot_id", "moodle_user_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )
```

### Discipline

```python
class Discipline(Base):
    __tablename__ = "disciplines"

    id              = Column(Integer, primary_key=True)
    name            = Column(String(255), nullable=False)
    track           = Column(String(50))
    date_from       = Column(Date, nullable=False)
    date_to         = Column(Date, nullable=False)
    required_visits = Column(Integer, nullable=False, default=1)
    enabled_pairs   = Column(JSON, nullable=False, default=lambda: [1,2,3,4,5])
    enabled_days    = Column(JSON, nullable=False, default=lambda: [0,1,2,3,4])
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
```

---

## 8. Интерфейс студента

1. **Выбор дисциплины** — список по трекам (Робототехника / Нейронные сети).
   Если дисциплина предзадана через LTI (`custom_discipline_id`), экран пропускается.
2. **Прогресс-бар** — требуется / записано / осталось.
3. **Тепловой календарь** — слоты по дням; цвет ячейки: свободно / занято / мои записи / заблокировано.
4. **Мои записи** — список с кнопкой «Отменить» и бейджем посещаемости (✓ Посетил / ✗ Не пришёл).

## 9. Интерфейс преподавателя

1. **Дисциплины** — форма создания (название, трек, период, required_visits,
   чекбоксы пар 1–7, чекбоксы дней Пн–Пт), список с бейджем `discipline_id=N`
   и кнопкой «Moodle ▼» → раскрывает инструкцию настройки с кнопками копирования.
2. **Все записи** — таблица с фильтрами (дата, имя/email, дисциплина),
   сортировкой по любому столбцу, кнопкой «Скрыть отменённые», экспортом CSV.
3. **Посещаемость** — матрица студент × дата, кликабельные ячейки (✓ / ✗ / —).
4. **Все слоты** — таблица с кнопкой блокировки слота.

---

## 10. Миграции

Миграции применяются вручную через `psql`. Нет Alembic.

```bash
source app.env
PSQL_URL=$(echo $DATABASE_URL | sed 's/postgresql+asyncpg/postgresql/')
psql "$PSQL_URL" -f migration_v2.sql
psql "$PSQL_URL" -f migration_v3.sql
```

### migration_v2.sql — partial unique index + attended

```sql
ALTER TABLE bookings DROP CONSTRAINT IF EXISTS one_booking_per_user;
ALTER TABLE bookings ADD COLUMN IF NOT EXISTS attended BOOLEAN DEFAULT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking_per_user
    ON bookings (slot_id, moodle_user_id) WHERE status = 'active';
```

### migration_v3.sql — enabled_pairs + enabled_days

```sql
ALTER TABLE disciplines
    ADD COLUMN IF NOT EXISTS enabled_pairs JSON NOT NULL DEFAULT '[1,2,3,4,5]';
ALTER TABLE disciplines
    ADD COLUMN IF NOT EXISTS enabled_days  JSON NOT NULL DEFAULT '[0,1,2,3,4]';
```

---

## 11. Переменные окружения (`app.env`)

```env
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db_name
LTI_CONSUMER_KEY=<uuid4>
LTI_CONSUMER_SECRET=<secrets.token_hex(32)>
JWT_SECRET=<secrets.token_hex(32)>
FRONTEND_URL=https://your-domain.ru
```

---

## 12. Деплой на Netangels

**Production:** https://schedule.mirrobotics.ru  
**Сервер:** `c2052@h47.netangels.ru`  
**Корень проекта на сервере:** `~/schedule.mirrobotics.ru/`

```
~/schedule.mirrobotics.ru/
├── .env/        # Python virtualenv
├── app/         # бэкенд FastAPI
├── frontend/    # исходники React
├── www/         # собранный фронтенд (dist/)
├── app.env      # переменные окружения
└── asgi.py      # точка входа Hypercorn
```

### Шаг 1 — Переменные окружения

Файл `~/schedule.mirrobotics.ru/app.env`:

```env
DATABASE_URL=postgresql+asyncpg://user:password@host/dbname
LTI_CONSUMER_KEY=...
LTI_CONSUMER_SECRET=...
JWT_SECRET=...
JWT_EXPIRE_MINUTES=120
FRONTEND_URL=https://schedule.mirrobotics.ru
```

### Шаг 2 — Точка входа ASGI

В панели Netangels указать файл `asgi.py`, переменная `application`.

### Шаг 3 — Установить Node 20 и собрать фронтенд

```bash
# На сервере (один раз)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.nvm/nvm.sh && nvm install 20

cd ~/schedule.mirrobotics.ru/frontend
npm install
npm run build && rm -rf ../www/* && cp -r dist/* ../www/
```

### Шаг 4 — Применить миграции

```bash
cd ~/schedule.mirrobotics.ru && source app.env
PSQL_URL=$(echo $DATABASE_URL | sed 's/postgresql+asyncpg/postgresql/')
psql "$PSQL_URL" -f migration_v2.sql
psql "$PSQL_URL" -f migration_v3.sql
```

### Шаг 5 — Зарегистрировать в Moodle

В Moodle → Настройки → Внешние инструменты → Добавить:

| Поле | Значение |
|---|---|
| Базовый URL (Launch URL) | `https://your-domain.ru/lti/launch` |
| Ключ клиента | `LTI_CONSUMER_KEY` |
| Секрет | `LTI_CONSUMER_SECRET` |
| Версия LTI | LTI 1.0/1.1 |
| Контейнер | Встроить (без блоков) |

Значения ключа и секрета доступны из интерфейса преподавателя (кнопка «Moodle ▼»
на карточке дисциплины → раздел «LTI-конфигурация»).

#### Привязка дисциплины к курсу (custom_discipline_id)

В настройках элемента «Внешний инструмент» → Дополнительные параметры:
```
custom_discipline_id = <id дисциплины>
```

ID виден на карточке дисциплины (`discipline_id=5`).

---

## 13. Обновление после изменений

**Бэкенд** — скопировать изменённые `.py` файлы и перезапустить в панели:

```bash
# Из корня репозитория
scp lab-booking/backend/app/routers/bookings.py \
    c2052@h47.netangels.ru:~/schedule.mirrobotics.ru/app/routers/bookings.py
```

**Фронтенд** — скопировать файл, затем пересобрать:

```bash
# Из lab-booking/frontend/
scp src/components/HeatCalendar.jsx \
    c2052@h47.netangels.ru:~/schedule.mirrobotics.ru/frontend/src/components/HeatCalendar.jsx

ssh c2052@h47.netangels.ru \
    "source ~/.nvm/nvm.sh && nvm use 20 && cd ~/schedule.mirrobotics.ru/frontend && npm run build && rm -rf ../www/* && cp -r dist/* ../www/"
```

## 14. Частые проблемы

| Проблема | Причина | Решение |
|---|---|---|
| LTI signature invalid | URL в Moodle и реальный URL сервера не совпадают | Убедиться что `FRONTEND_URL` и Launch URL идентичны (http/https, трейлинг-слэш) |
| 403 при launch | Истёкший timestamp | Проверить синхронизацию времени сервера |
| Не копируется discipline_id | iframe блокирует Clipboard API | Используется `document.execCommand("copy")` — работает в iframe |
| Слот не блокируется | asyncpg не принимает Boolean | Передавать `"block": true` в JSON-теле |
| Студент видит заблокированную запись | Запись была активна до блокировки | Endpoint `GET /bookings/my` авто-отменяет стale записи при загрузке |
| psql: asyncpg в DATABASE_URL | psql не понимает asyncpg-схему | `sed 's/postgresql+asyncpg/postgresql/'` перед вызовом psql |
