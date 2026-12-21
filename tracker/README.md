# AI Students Tracker

Консольный трекер лабораторных работ с ИИ-ассистентом. Студент пишет вопросы обычным текстом, а ассистент на локальной языковой модели смотрит лабораторные, ищет свободные слоты и записывает на сдачу.

## Режимы работы

- `demo` использует SQLite. Доступны лабораторные работы, оценки, слоты и учебные записи.
- `schedule` использует API Schedule. Доступны дисциплины, аудитории, свободные слоты и свои активные записи с отметками посещения. Запись и отмена требуют подтверждения в консоли.

Оба режима сохраняют историю чата в SQLite.

## Требования

- Python 3.11+
- [Ollama](https://ollama.com) с загруженной моделью:

```powershell
ollama pull gemma4:e4b-it-q4_K_M
```

## Установка и запуск демо из корня репозитория

```powershell
cd tracker
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\run.ps1
```

При первом запуске создаются `.env` (из `.env.example`) и база SQLite с демо-данными. В консоли нужно выбрать студента (`ivan`, `maria` или `petr`) и задавать вопросы. Выход — `Ctrl+C`.

## Локальный Schedule

Понадобятся установленное окружение трекера, запущенная Ollama с моделью и Docker Compose. В новом PowerShell из корня репозитория подготовьте файлы настроек.

```powershell
if (!(Test-Path tracker\.env)) { Copy-Item tracker\.env.example tracker\.env }
if (!(Test-Path schedule-dev\lab-booking\.env)) { Copy-Item schedule-dev\lab-booking\.env.example schedule-dev\lab-booking\.env }
```

1. В обоих `.env` укажите одинаковые **локальные тестовые** `LTI_CONSUMER_KEY` и `LTI_CONSUMER_SECRET`. Штатный браузерный эмулятор использует константы из [generate_lti_post.py](../schedule-dev/lab-booking/scripts/generate_lti_post.py). Его тестовая пара публична и подходит только для изолированной разработки.
2. В `schedule-dev/lab-booking/.env` задайте отдельный случайный `JWT_SECRET`. Оставьте его на стороне Schedule. В `tracker/.env` задайте `TRACKER_MODE=schedule`, `SCHEDULE_API_URL=http://localhost:8000`, `SCHEDULE_TIMEOUT=10`. Не коммитьте файлы `.env`.
3. Поднимите Schedule из того же окна.

```powershell
cd schedule-dev\lab-booking
docker compose -p schedule-copy up -d --build
docker compose -p schedule-copy ps
```

Если база пустая, после запуска backend и frontend выполните `python -X utf8 scripts/generate_lti_post.py --role instructor`. В браузере создайте аудиторию и дисциплину с будущими парами. Из `schedule-dev/lab-booking` перейдите в трекер.

```powershell
cd ..\..\tracker
.\run.ps1
```

CLI входит как тестовый студент `student_42`. Выберите дисциплину, если их несколько. Спросите «Какие есть свободные слоты на этой неделе?», затем «Запиши меня на слот №…». Сверьте занятие и введите `да`. Спросите «Покажи мои записи» и при необходимости «Отмени запись №…». Номер записи может отличаться от номера слота. После сбоя связи сначала проверьте свои записи.

Для возврата к демо задайте `TRACKER_MODE=demo` и перезапустите CLI. Остановить локальный Schedule можно из `schedule-dev/lab-booking` командой `docker compose -p schedule-copy down`.

## Структура проекта

```
app/
  cli.py         консоль: выбор студента и диалог
  config.py      настройки
  db.py          подключение к SQLite, создание схемы, демо-данные
  tools.py       описание инструментов для модели и их выполнение
  domain/        модели данных, SQL-запросы и бизнес-правила
  integrations/  вход LTI и HTTP-клиент Schedule
  providers/     выбор источника данных и операции студента
  llm/           провайдер модели, системный промпт, цикл агента
schema.sql       схема базы данных
tests/           тесты
```

## Тесты

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
```

Тесты не обращаются к сети и работают на временной базе.

## Использование ИИ при разработке

При разработке проекта мы использовали ИИ-ассистентов, в том числе Claude и DeepSeek. Поскольку у нас было недостаточно опыта в написании тестов, мы обращались к ИИ за помощью в их составлении и объяснением принципов их работы.

С помощью ИИ были подготовлены:

- тесты для проверки работы приложения;
- системный промпт для ИИ-ассистента.

Предложенные ИИ решения мы запускали и проверяли, чтобы убедиться в их корректности. ИИ использовался как вспомогательный инструмент, а не как замена самостоятельной работе над проектом.

## Лицензии и зависимости

Зависимости не входят в репозиторий и ставятся командой `pip install -r requirements.txt`. Их список с лицензиями — в [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Модель Gemma и программа Ollama в проект не входят. Веса модели скачиваются отдельно командой `ollama pull`, их использование регулируется [Gemma Terms of Use](https://ai.google.dev/gemma/terms) и Prohibited Use Policy.

## Локальная проверка FastAPI

Из каталога `tracker` установите зависимости в виртуальное окружение и задайте на сервере трекера `SCHEDULE_JWT_SECRET` равным `JWT_SECRET` Schedule. Не выводите секреты в консоль и не добавляйте их в документацию.

```powershell
python -m pip --python .\venv\Scripts\python.exe install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Для запросов используйте JWT сессии Schedule в заголовке `Authorization: Bearer <JWT>`. `POST /api/chat` принимает JSON `{ "message": "Какие слоты есть завтра?", "discipline_id": 1 }`, где `discipline_id` необязателен. Ответ содержит `answer` и при необходимости `confirmation_id`. Новое предложение записи или отмены заменяет предыдущее для этого студента. Сверьте детали изменения и в течение пяти минут отправьте отдельный `POST /api/chat/confirm` с JSON `{ "confirmation_id": "...", "confirmed": true }` для подтверждения или `false` для отказа. Также доступны `GET /api/me` и `GET /api/chat/history`.
