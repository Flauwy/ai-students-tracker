# Lab Booking — Система записи в лабораторию

Веб-сервис для записи студентов на очные занятия в лаборатории Робототехники и ИИ УрФУ. Интегрируется с Moodle через протокол LTI 1.1 — студенты и преподаватели открывают сервис прямо из курса, без отдельной авторизации.

**Production:** https://schedule.mirrobotics.ru

---

## Концепция

Лаборатория имеет физическую аудиторию с ограниченной вместимостью (16 мест). Студент в рамках дисциплины обязан посетить определённое количество очных занятий за семестр (по умолчанию 24). Сервис позволяет студенту самостоятельно выбирать удобное время для посещения из доступных слотов, а преподавателю — управлять расписанием, отмечать посещаемость и формировать ведомость.

### Ключевые ограничения

- Вместимость привязана к **аудитории**, а не к дисциплине: все студенты разных дисциплин делят одни и те же физические слоты
- Студент выбирает **одну дисциплину** на семестр (сохраняется в localStorage); если дисциплина предзадана через LTI — выбор скрыт
- Запись доступна только на **завтра и позже** — дедлайн 23:59 предыдущего дня
- Повторная запись на слот **после отмены возможна** (частичный уникальный индекс на активные записи)
- При **блокировке слота** преподавателем все активные записи на него автоматически отменяются
- Слоты генерируются **автоматически** при создании дисциплины по заданным парам и дням недели
- Поддерживаются пары 1–7 (в т.ч. вечерние); выбор произвольного набора пар и дней при создании дисциплины

---

## Информационная архитектура

```
Аудитория (Room)
├── name: "Т-403"
├── capacity: 16
└── Слоты (Slot) — выбранные дни × выбранные пары × весь семестр
    ├── date
    ├── pair_number (1–7)
    ├── is_blocked
    └── Записи (Booking)
        ├── moodle_user_id
        ├── discipline_id   ← к какой дисциплине относится запись
        ├── status: active | cancelled
        └── attended: true | false | null  ← отметка преподавателя

Дисциплина (Discipline)
├── name: "Управление и CV (YOLO)"
├── track: robotics | neural
├── semester: autumn | spring
├── date_from / date_to
├── required_visits: 24
├── enabled_pairs: [1,2,3,4,5]   ← какие пары генерировать
├── enabled_days:  [0,1,2,3,4]   ← какие дни (0=Пн … 4=Пт)
└── room_id → Аудитория
```

### Расписание пар (Мира 19)

| Пара | Время |
|------|-------|
| 1 | 08:30 – 10:00 |
| 2 | 10:15 – 11:45 |
| 3 | 12:00 – 13:30 |
| 4 | 14:15 – 15:45 |
| 5 | 16:00 – 17:30 |
| 6 | 17:40 – 19:10 |
| 7 | 19:15 – 20:40 |

---

## Сценарии использования

### Преподаватель

1. Открывает сервис через Moodle (роль Instructor определяется автоматически из LTI)
2. Вкладка **Дисциплины** — создаёт дисциплины для каждого трека:
   - Указывает название, трек (Робототехника / Нейронные сети), семестр
   - Устанавливает даты начала и окончания семестра
   - Выбирает аудиторию и количество обязательных посещений
   - Выбирает **пары** (чекбоксы 1–7) и **дни недели** (Пн–Пт)
   - Нажимает «Создать» — слоты генерируются автоматически
   - В карточке дисциплины доступен `discipline_id=N` (копирование одним кликом)
   - Кнопка **Moodle ▼** раскрывает готовую инструкцию по подключению к Moodle с полями для копирования (URL, ключ, секрет, custom параметр)
3. Вкладка **Слоты** — просматривает недельную сетку:
   - Видит заполненность каждого слота (записалось / вместимость)
   - Кликает на ячейку чтобы заблокировать/разблокировать слот
   - При блокировке все записи на слот автоматически отменяются
4. Вкладка **Все записи** — таблица всех записей:
   - Фильтры: дисциплина, дата, поиск по имени/email студента
   - Кнопка **Скрыть отменённые**
   - Сортировка по клику на заголовок: Дата ↑↓, Пара ↑↓, Статус ↑↓, Посещение ↑↓
   - Отметка посещения для каждой записи: «Посетил» / «Не пришёл» / не отмечено
   - Экспорт CSV (включает колонку «Посещение»)
5. Вкладка **Посещаемость** — ведомость в виде матрицы:
   - Выбор дисциплины
   - Строки — студенты, столбцы — даты занятий
   - Ячейка: посетил / записано (например, 1/2); цвет показывает статус

### Студент

1. Открывает сервис через Moodle (роль Learner)
2. При первом входе выбирает свою дисциплину на семестр (выбор сохраняется); если дисциплина предзадана через LTI — этот шаг пропускается
3. Видит **прогресс-блок**: требуется / записано / осталось + прогресс-бар
4. Вкладка **Календарь слотов** — тепловая карта по неделям:
   - Листает недели кнопками «Пред.» / «След.»
   - Цвет ячейки показывает загруженность слота
   - Доступна запись только на слоты начиная со **следующего дня**
   - Кликает на свободный слот → автоматически записывается
5. Вкладка **Мои записи** — список активных записей:
   - Аудитория, дата, пара, время
   - Статус посещения: **✓ Посетил** (зелёный) или **✗ Не пришёл** (красный)
   - Кнопка «Отменить» для каждой записи

### Цветовая схема тепловой карты

| Цвет | Значение |
|------|----------|
| Серый | 0 записей |
| Зелёный | 1–9 человек |
| Оранжевый | 10–12 человек |
| Красный | 13–16 человек |
| Синий с ✓ | Вы записаны на этот слот |
| 🔒 | Слот заблокирован преподавателем |

---

## Программная архитектура

### Стек

| Компонент | Технология |
|-----------|-----------|
| Бэкенд | Python 3.12, FastAPI, SQLAlchemy (async), asyncpg |
| База данных | PostgreSQL |
| Аутентификация | LTI 1.1 (PyLTI, HMAC-SHA1) + JWT (python-jose) |
| ASGI-сервер | Hypercorn |
| Фронтенд | React 18, Vite 5, Axios |
| Прокси | Nginx |

### Структура проекта

```
lab-booking/
├── backend/
│   └── app/
│       ├── main.py              # FastAPI app, lifespan, static files
│       ├── asgi.py              # точка входа для хостинга
│       ├── config.py            # pydantic-settings, загрузка app.env
│       ├── constants.py         # расписание пар PAIR_TIMES (1–7)
│       ├── database.py          # async engine, get_db
│       ├── models/
│       │   ├── room.py          # Аудитория (вместимость)
│       │   ├── discipline.py    # Дисциплина (пары, дни, период)
│       │   ├── slot.py          # Слот (дата + пара + аудитория)
│       │   └── booking.py       # Запись студента (статус + посещение)
│       ├── schemas/             # Pydantic схемы (in/out)
│       ├── routers/
│       │   ├── lti.py           # POST /lti/launch, извлечение custom_discipline_id
│       │   ├── disciplines.py   # GET /disciplines, CRUD /admin/disciplines
│       │   ├── slots.py         # GET /slots, PATCH /slots/{id}/block (авто-отмена)
│       │   ├── bookings.py      # GET/POST /bookings, прогресс, авто-отмена при блокировке
│       │   └── admin.py         # /admin/bookings, посещение, lti-config, экспорт CSV
│       ├── services/
│       │   ├── booking_service.py  # создание записи (дедлайн, вместимость), enrich_slot
│       │   └── lti_service.py      # JWT: create/decode, discipline_id в payload
│       └── middleware/
│           └── session.py       # JWT-зависимости get_current_user, require_instructor
├── frontend/
│   └── src/
│       ├── App.jsx              # парсинг ?token=, роутинг по роли
│       ├── api/client.js        # axios + хранение токена в памяти
│       ├── pages/
│       │   ├── InstructorView.jsx  # 4 вкладки + Moodle-инструкция в карточке
│       │   └── StudentView.jsx     # Календарь + Мои записи со статусом посещения
│       └── components/
│           └── HeatCalendar.jsx    # тепловая карта слотов
├── migration_v2.sql             # partial unique index + attended
└── migration_v3.sql             # enabled_pairs + enabled_days в disciplines
```

### Схема БД

```sql
rooms
  id, name, capacity, description, created_at

disciplines
  id, name, track, semester, date_from, date_to,
  required_visits, room_id → rooms.id,
  enabled_pairs (JSON),   -- напр. [1,2,3,5,6]
  enabled_days  (JSON),   -- напр. [0,1,3,4]  (0=Пн)
  created_at

slots
  id, room_id → rooms.id, date, pair_number (1–7),
  is_blocked, created_by, created_at
  UNIQUE(room_id, date, pair_number)

bookings
  id, slot_id → slots.id, discipline_id → disciplines.id,
  moodle_user_id, user_email, user_fullname,
  status (active|cancelled), attended (true|false|null),
  booked_at, cancelled_at
  UNIQUE INDEX WHERE status = 'active' (slot_id, moodle_user_id)
```

### Поток аутентификации

```
Moodle → POST /lti/launch (HMAC-SHA1)
       → PyLTI верифицирует подпись
       → извлекается custom_discipline_id (если задан в настройках LTI-инструмента)
       → создаётся JWT (sub, email, name, role, course_id, discipline_id?)
       → редирект на /?token=<jwt>
       → React сохраняет токен в памяти (не localStorage)
       → все API-запросы: Authorization: Bearer <jwt>
```

### API endpoints

| Метод | URL | Доступ | Описание |
|-------|-----|--------|----------|
| POST | /lti/launch | — | LTI 1.1 launch |
| GET | /api/disciplines | auth | Список дисциплин |
| GET | /api/rooms | auth | Список аудиторий |
| POST | /api/admin/disciplines | instructor | Создать дисциплину (enabled_pairs, enabled_days) |
| DELETE | /api/admin/disciplines/{id} | instructor | Удалить дисциплину |
| GET | /api/slots | auth | Слоты (фильтр: room_id, discipline_id, date_from, date_to) |
| PATCH | /api/slots/{id}/block | instructor | Блокировать/разблокировать (авто-отменяет записи) |
| GET | /api/bookings/my | auth | Мои записи (авто-отменяет записи на заблокированные слоты) |
| GET | /api/bookings/my/progress | auth | Прогресс по дисциплине |
| POST | /api/bookings | auth | Записаться на слот (дедлайн: не ранее чем за 1 день) |
| DELETE | /api/bookings/{id} | auth | Отменить запись |
| GET | /api/admin/bookings | instructor | Все записи (фильтр: discipline_id) |
| PATCH | /api/admin/bookings/{id}/attend | instructor | Отметить посещение (true/false/null) |
| GET | /api/admin/bookings/export | instructor | Экспорт CSV (с колонкой «Посещение») |
| GET | /api/admin/lti-config | instructor | LTI-параметры для настройки Moodle |
| GET | /health | — | Health check |

---

## Настройка на хостинге Netangels (Python ASGI)

### Требования

- Python 3.12
- PostgreSQL (предоставляется хостингом)
- Node.js 20+ (для сборки фронтенда, устанавливается через nvm)

### 1. Структура файлов на сервере

```
~/schedule.mirrobotics.ru/
├── .env/               # Python virtualenv (создаётся хостингом)
├── app/                # бэкенд (FastAPI)
├── frontend/           # исходники React
├── www/                # собранный фронтенд (dist/)
├── app.env             # переменные окружения
├── asgi.py             # точка входа
├── migration_v2.sql    # миграция: partial index + attended
└── migration_v3.sql    # миграция: enabled_pairs + enabled_days
```

### 2. Установка зависимостей Python

```bash
source .env/bin/activate
pip install fastapi hypercorn sqlalchemy[asyncio] asyncpg \
    pydantic-settings python-jose[cryptography] python-multipart \
    pylti aiosmtplib
```

### 3. Файл app.env

```env
DATABASE_URL=postgresql+asyncpg://user:password@host/dbname
LTI_CONSUMER_KEY=your-lti-key
LTI_CONSUMER_SECRET=your-lti-secret
JWT_SECRET=your-random-secret
JWT_EXPIRE_MINUTES=120
FRONTEND_URL=https://your-domain.ru
SMTP_HOST=mail.example.ru
SMTP_PORT=587
SMTP_USER=user@example.ru
SMTP_PASS=password
```

### 4. Файл asgi.py (в корне проекта)

```python
import sys, os
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)
from app.main import app
application = app
```

### 5. Настройка панели Netangels (Python ASGI)

| Поле | Значение |
|------|----------|
| Файл приложения | `/home/user/schedule.mirrobotics.ru/asgi.py` |
| Переменная WSGI/ASGI | `application` |
| Версия Python | 3.12 |

### 6. Миграции БД (выполняются один раз каждая)

```bash
cd ~/schedule.mirrobotics.ru && source .env/bin/activate && source app.env
PSQL_URL=$(echo $DATABASE_URL | sed 's/postgresql+asyncpg/postgresql/')
psql "$PSQL_URL" -f migration_v2.sql   # partial index + attended
psql "$PSQL_URL" -f migration_v3.sql   # enabled_pairs + enabled_days
```

### 7. Создание аудитории в БД

```bash
cd ~/schedule.mirrobotics.ru && source .env/bin/activate
python3 -c "
import asyncio
from app.database import engine
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

async def run():
    async with AsyncSession(engine) as db:
        await db.execute(text(
            \"INSERT INTO rooms (name, capacity, description) \
             VALUES ('Т-403', 16, 'Лаборатория робототехники и ИИ')\"
        ))
        await db.commit()
        print('Done')

asyncio.run(run())
"
```

### 8. Сборка фронтенда

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
source ~/.nvm/nvm.sh && nvm install 20
cd ~/schedule.mirrobotics.ru/frontend
npm install
npm run build && cp -r dist/* ../www/
```

### 9. Настройка Moodle (LTI 1.1)

В курсе Moodle: **Добавить элемент → Внешний инструмент → Настроить вручную**

| Поле | Значение |
|------|----------|
| URL инструмента | `https://your-domain.ru/lti/launch` |
| Версия LTI | LTI 1.0/1.1 |
| Ключ клиента | значение `LTI_CONSUMER_KEY` из app.env |
| Общий секретный ключ | значение `LTI_CONSUMER_SECRET` из app.env |
| Пользовательские параметры | `discipline_id=<N>` ← ID дисциплины из панели преподавателя |

> Все значения доступны в панели преподавателя → кнопка **Moodle ▼** в карточке дисциплины.

> **Важно:** домен должен работать по HTTPS.

### 10. Обновление после изменений

**Бэкенд** — копировать изменённые `.py` файлы (из корня репозитория):

```bash
scp lab-booking/backend/app/routers/bookings.py \
    c2052@h47.netangels.ru:~/schedule.mirrobotics.ru/app/routers/bookings.py
# Затем перезапустить приложение в панели Netangels
```

**Фронтенд** — копировать изменённые `.jsx/.js` файлы, затем пересобрать:

```bash
# Шаг 1: скопировать файл (путь указывается от корня репозитория)
scp lab-booking/frontend/src/components/HeatCalendar.jsx \
    c2052@h47.netangels.ru:~/schedule.mirrobotics.ru/frontend/src/components/HeatCalendar.jsx

# Или из папки lab-booking/frontend/:
scp src/pages/StudentView.jsx \
    c2052@h47.netangels.ru:~/schedule.mirrobotics.ru/frontend/src/pages/StudentView.jsx

# Шаг 2: пересобрать на сервере
ssh c2052@h47.netangels.ru \
    "source ~/.nvm/nvm.sh && nvm use 20 && cd ~/schedule.mirrobotics.ru/frontend && npm run build && rm -rf ../www/* && cp -r dist/* ../www/"
```

---

## Дисциплины (осенний семестр 2026–2027)

### Трек: Робототехника
- Управление и CV (YOLO)
- Одометрия и навигация
- SLAM и автономия

### Трек: Локальные нейронные сети
- Локальные LLM
- RAG и базы знаний
- Кодинг-ассистенты

---

## Бэклог

- **Архив дисциплин** — возможность скрыть дисциплину без удаления (сохранение статистики)
- **Фильтр по году** — переиспользование дисциплины в разных учебных годах

---

## Авторы

Разработано для кафедры робототехники УрФУ.
