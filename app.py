import os

from flask import Flask

app = Flask(__name__)


@app.get("/")
def index():
    return """
    <!doctype html>
    <html lang="ru">
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Первый сервис на Render</title>
    </head>
    <body style="font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; max-width: 640px; margin: 60px auto; padding: 0 16px; line-height: 1.6;">
      <h1>Привет с Render!</h1>
      <p>Этот сайт развёрнут из репозитория <b>Vladimir8619/first-render-app</b> на GitHub.</p>
      <p>Любой <code>git push</code> в ветку <code>main</code> автоматически обновляет этот сервер.</p>
      <p><small>Free instance &middot; Render.com &middot; auto-deploy OK</small></p>
    </body>
    </html>
    """


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
