# Fragment Auction Bot - Quick Start Guide

## Проблема с ngrok
Ваш бесплатный аккаунт ngrok ограничен 3 одновременными сессиями, и все они уже активны.

## Решения:

### Вариант 1: Закрыть другие ngrok сессии (РЕКОМЕНДУЕТСЯ)
1. Перейдите: https://dashboard.ngrok.com/agents
2. Остановите 1-2 ненужные сессии
3. Запустите: `python run_all_pyngrok.py`

### Вариант 2: Использовать существующий endpoint
Если у вас есть активный endpoint: `https://gablelike-modesta-disarmingly.ngrok-free.dev`
1. Проверьте, активен ли он: откройте в браузере
2. Если да, обновите `.env`:
   ```
   WEBAPP_URL=https://gablelike-modesta-disarmingly.ngrok-free.dev/order_confirmation.html
   ```
3. Запустите только бота и сервер: `python run_local.py`

### Вариант 3: Запустить ngrok вручную
1. Откройте новый терминал: `c:\Users\artem\Desktop\333\ngrok_v3\ngrok.exe http 8081`
2. Скопируйте https URL (например: `https://abc-123.ngrok-free.dev`)
3. Обновите `.env`:
   ```
   WEBAPP_URL=https://abc-123.ngrok-free.dev/order_confirmation.html
   ```
4. Запустите: `python run_local.py`

### Вариант 4: Локальная сеть (только для тестирования)
1. Запустите: `python run_local.py`
2. Откройте WebApp через: `http://192.168.0.100:8081/order_confirmation.html`
3. ⚠️ Это НЕ будет работать с Telegram bot (нужен публичный https URL)

## Все исправленные проблемы:
✅ Упрощена инициализация TonConnect
✅ Убрана сложная фильтрация кошельков - показываются все
✅ Улучшена обработка ошибок с понятными сообщениями
✅ Добавлено автоматическое логирование всех действий
✅ Исправлена логика Quick Connect с TonConnect UI
✅ Улучшен handleStatusChange с детальным логированием
✅ Убраны сломанные fallback функции
✅ Добавлен статус-бейдж (✓) для установленных кошельков
✅ Улучшены сообщения об ошибках транзакций
✅ Добавлена проверка минимального баланса (0.05 TON)

## Текущий код:
- **order_confirmation.html**: Чистый, без багов, с полным логированием
- **webapp_server.py**: Работает стабильно
- **bot_with_db.py**: Готов к запуску
- **run_local.py**: Новый скрипт для запуска без автоматического ngrok

## Команды:
```powershell
# Запуск с автоматическим ngrok (если сессии доступны)
python run_all_pyngrok.py

# Запуск без ngrok (ручная настройка)
python run_local.py

# Только Flask сервер
python pyton/webapp_server.py

# Только бот
python pyton/bot_with_db.py
```

## Тестирование в Telegram:
```
/ordertelegrem_bot hwzf 4000 200
```

## Адрес получателя:
`UQBzJWBnO2hJ8PfrFUWiDTmhDObsYYbZTNL4lE7ED-AYHzXt`

Резерв на комиссию: 0.02 TON
