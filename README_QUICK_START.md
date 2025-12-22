# Управление ботом Fragment

## Быстрый старт

### Запуск бота
```powershell
.\start_bot.ps1
```

### Проверка статуса
```powershell
.\check_status.ps1
```

### Остановка бота
```powershell
.\stop_bot.ps1
```

## Информация о боте

- **Бот:** @frarment_bot
- **Владелец:** Adelia (@w545w)
- **Группа уведомлений:**  (Chat ID: -5010459238)
- **WebApp:** https://gablelike-modesta-disarmingly.ngrok-free.dev

## Полезные команды

### Просмотр логов Flask:
```powershell
Receive-Job -Name FlaskJob -Keep
```

### Просмотр логов бота:
```powershell
Receive-Job -Name BotJob -Keep
```

### Список всех фоновых задач:
```powershell
Get-Job
```

## Примечания

- Все скрипты автоматически останавливают старые процессы перед запуском новых
- Бот работает в фоновом режиме через PowerShell Jobs
- Flask сервер запускается на порту 3200
- Используется Python из виртуального окружения `.venv`
