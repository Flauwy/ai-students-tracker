# Сторонние компоненты

Зависимости устанавливаются командой `pip install -r requirements.txt` и в проект не входят.

## Python-пакеты

- httpx — BSD-3-Clause — https://github.com/encode/httpx
- python-dotenv — BSD-3-Clause — https://github.com/theskumar/python-dotenv
- anyio — MIT — https://github.com/agronholm/anyio
- certifi — MPL-2.0 — https://github.com/certifi/python-certifi
- h11 — MIT — https://github.com/python-hyper/h11
- httpcore — BSD-3-Clause — https://github.com/encode/httpcore
- idna — BSD-3-Clause — https://github.com/kjd/idna
- typing_extensions — PSF-2.0 — https://github.com/python/typing_extensions

Пакеты anyio, certifi, h11, httpcore, idna и typing_extensions устанавливаются автоматически как зависимости httpx.

## Внешние программы и модели

- Ollama — MIT — https://github.com/ollama/ollama (не входит в поставку)
- Gemma — Gemma Terms of Use — https://ai.google.dev/gemma/terms
  Веса модели не распространяются вместе с проектом: пользователь скачивает их
  самостоятельно через `ollama pull`, принимая условия Gemma.
