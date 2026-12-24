# first-render-app

Минимальный веб-сервис на Flask для проверки связки **GitHub → Render**.

- `app.py` — приложение (главная страница с приветствием)
- `requirements.txt` — зависимости (`flask`, `gunicorn`)
- Старт на Render: `gunicorn app:app`

Деплой выполняется автоматически при пуше в ветку `main`.
