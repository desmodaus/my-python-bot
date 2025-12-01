# my-python-bot — локальная инструкция для тестирования Telegram WebApp (мини-окно)

Этот репозиторий содержит бота Telegram и пример мини-страницы WebApp (`pyton/order_confirmation.html`).

Кратко — что вам нужно чтобы открыть мини-окно в Telegram:

1. Запустите локальный сервер, который будет отдавать `order_confirmation.html`.
2. Пробросьте локальный порт в публичный HTTPS URL (например, через ngrok) — Telegram требует HTTPS.
3. Установите переменную окружения `WEBAPP_URL` в адрес ngrok + `/order_confirmation.html`.
4. Запустите бота — при нажатии кнопки WebApp в чате откроется мини-окно Telegram.

Ниже — подробные шаги.

---

## Быстрый запуск (Windows PowerShell)

1) Установите зависимости:

```powershell
python -m pip install -r requirements.txt
```

2) Запустите локальный сервер (файл `pyton/webapp_server.py`):

```powershell
# откройте терминал в папке pyton
cd pyton
python webapp_server.py
# или через flask: $env:FLASK_APP = 'webapp_server.py'; python -m flask run --host=0.0.0.0 --port=8081
```

3) Откройте ngrok и пробросьте порт 8081 (в другом терминале):

```powershell
ngrok http 8081
```

4) Возьмите HTTPS URL, сгенерированный ngrok (пример: `https://abcd-1234.ngrok-free.app`) и установите переменную окружения `WEBAPP_URL` в корневой директории вашего проекта:

```powershell
$env:WEBAPP_URL = 'https://abcd-1234.ngrok-free.app/order_confirmation.html'
$env:TELEGRAM_BOT_TOKEN = '<your_bot_token>'
python pyton/bot_with_db.py
```

5) В Telegram отправьте боту ссылку на лот или используйте команду `/webapp` для открытия демо-мини-окна.

### Использование без ngrok

Если вы не хотите или не можете использовать ngrok — можно работать без WebApp, прямо внутри чата. Бот поддерживает fallback‑режим "мини‑окно" внутри Telegram:

- Отправьте боту ссылку на лот — и нажмите кнопку "▶️ Начать Обмен". Если `WEBAPP_URL` не настроен, бот покажет встроенное "мини‑окно" прямо в чате и предложит кнопки "Подтвердить и перейти к оплате" и "Открыть на Fragment".
- Для теста также можно использовать команду `/mini` — она откроет in-chat мини‑окно с демо‑данными.

Этот режим не требует HTTPS и работает без ngrok.

---

Если что-то пойдет не так — скажите, я помогу настроить ngrok / переменные окружения и проверить логи бота.

### Быстрый запуск — всё в одну команду (сервер + ngrok + бот)

Если хотите, чтобы всё запустилось автоматически и бот получил корректный WEBAPP_URL, используйте helper:

```powershell
# записать токен и опционально ngrok authtoken в .env или в окружение, затем:
$env:TELEGRAM_BOT_TOKEN = '<YOUR_BOT_TOKEN>'
$env:NGROK_AUTHTOKEN = '<YOUR_NGROK_AUTHTOKEN>' # опционально
python pyton/run_with_ngrok.py
```

Helper автоматически запустит локальный webapp-server (порт 8081), откроет публичный HTTPS туннель через ngrok и выставит `WEBAPP_URL` для бота, затем запустит бот. Нажмите Ctrl+C чтобы остановить все процессы.

---

## Публикация WebApp на GitHub Pages (рекомендуется)

Чтобы избежать ограничений бесплатного ngrok и interstitial warning, можно опубликовать `order_confirmation.html` как статическую страницу на GitHub Pages. Я добавил workflow, который автоматически публикует `pyton/order_confirmation.html` в ветку `gh-pages` при пуше в `main`.

После пуша вы получите публичный HTTPS URL такого вида:

```
https://desmodaus.github.io/my-python-bot/order_confirmation.html
```

Установите эту ссылку в переменную окружения `WEBAPP_URL` (либо в `.env`) и затем запустите бота — теперь WebApp будет работать внутри Telegram без предупреждений:

```powershell
$env:WEBAPP_URL = 'https://desmodaus.github.io/my-python-bot/order_confirmation.html'
$env:TELEGRAM_BOT_TOKEN = '<YOUR_BOT_TOKEN>'
python pyton/bot_with_db.py
```

---

Пожалуйста, сделайте push ваших изменений в GitHub (ветка main). После этого workflow автоматически опубликует страницу и вы сможете проверить URL. Если хотите — могу инициировать push / PR за вас (нужен доступ к репозиторию), или подготовить PR для объединения.
