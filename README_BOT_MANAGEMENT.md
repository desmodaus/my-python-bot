# 🤖 Управление ботом Fragment

## 📁 Файлы для управления

В папке `C:\Users\artem\Desktop\333\` теперь есть 3 скрипта для управления ботом:

### 1. **start_bot.ps1** - Запуск бота
```powershell
.\start_bot.ps1
```
- Останавливает старые процессы
- Запускает Flask сервер
- Запускает Telegram бота
- Показывает статус

### 2. **stop_bot.ps1** - Остановка бота
```powershell
.\stop_bot.ps1
```
- Останавливает все Python процессы
- Очищает фоновые задачи
- Полностью завершает работу бота

### 3. **check_status.ps1** - Проверка статуса
```powershell
.\check_status.ps1
```
- Показывает запущенные процессы
- Показывает фоновые задачи
- Выводит последние логи Flask и бота

---

## 🚀 Быстрый старт

### Способ 1: Двойной клик (простой)
1. Откройте папку `C:\Users\artem\Desktop\333\`
2. Найдите файл `start_bot.ps1`
3. Кликните правой кнопкой → **"Выполнить с помощью PowerShell"**
4. Готово! Бот запущен ✅

### Способ 2: Через PowerShell (рекомендуется)
1. Откройте PowerShell
2. Перейдите в папку:
```powershell
cd C:\Users\artem\Desktop\333
```
3. Запустите бот:
```powershell
.\start_bot.ps1
```

---

## 📊 Проверка работы

После запуска проверьте статус:
```powershell
.\check_status.ps1
```

Вы должны увидеть:
- ✅ 2 Python процесса запущены
- ✅ Job 1 (Flask) - Running
- ✅ Job 3 (Bot) - Running

---

## 🛑 Остановка бота

Когда нужно остановить бота:
```powershell
.\stop_bot.ps1
```

---

## 📝 Просмотр логов

### Логи Flask сервера:
```powershell
Receive-Job -Id 1 -Keep
```

### Логи Telegram бота:
```powershell
Receive-Job -Id 3 -Keep
```

### Последние 20 строк логов:
```powershell
Receive-Job -Id 1 -Keep | Select-Object -Last 20
Receive-Job -Id 3 -Keep | Select-Object -Last 20
```

---

## ⚙️ Настройки бота

Все настройки находятся в файле `.env`:
```
C:\Users\artem\Desktop\333\.env
```

Основные параметры:
- `TELEGRAM_BOT_TOKEN` - токен бота
- `OWNER_ID` - ID владельца (8403329907 - Adelia)
- `NOTIFICATION_CHAT_ID` - ID группы для уведомлений (-5010459238)
- `WEBAPP_URL` - URL WebApp (ngrok)

---

## ❗ Важно

1. **Бот работает только когда компьютер включен**
2. **Ngrok должен быть запущен** для работы WebApp
3. **Не закрывайте PowerShell** если запускаете бота через консоль
4. **При перезагрузке компьютера** нужно запустить бота заново

---

## 🔧 Решение проблем

### Бот не запускается
```powershell
# Полностью остановите все процессы
.\stop_bot.ps1

# Подождите 3 секунды
Start-Sleep -Seconds 3

# Запустите заново
.\start_bot.ps1
```

### Бот не отвечает на команды
1. Проверьте статус: `.\check_status.ps1`
2. Посмотрите логи бота: `Receive-Job -Id 3 -Keep | Select-Object -Last 30`
3. Перезапустите: `.\stop_bot.ps1` → `.\start_bot.ps1`

### Не приходят уведомления
1. Проверьте что бот добавлен в группу **💰** (ID: -5010459238)
2. Проверьте что бот имеет права администратора в группе
3. Проверьте логи Flask: `Receive-Job -Id 1 -Keep | Select-Object -Last 30`

---

## 📱 Информация о боте

- **Бот:** @frarment_bot
- **Владелец:** Adelia (@w545w, ID: 8403329907)
- **Группа уведомлений:** 💰 (ID: -5010459238)
- **WebApp:** https://gablelike-modesta-disarmingly.ngrok-free.dev
- **Receiver Wallet:** UQCpeFhbczXKY14VJco3n04gQ-ke_FcDI6xFFNEqZGPUUQ6O

---

## 🎯 Команды бота

**Для всех:**
- `/start` - Запуск бота и получение формы заказа

**Только для владельца (Adelia):**
- `/info` - Информация о пользователе (переслать сообщение)
- `/getchatid` - Получить ID текущего чата
- `/bot` - Отправить заказ с username
- `/send` - Отправить заказ с order_id
- `/history` - История заказов

---

## 🌐 TonConnect

Бот использует TonConnect для подключения кошельков TON. 

Поддерживаемые кошельки:
- Tonkeeper
- MyTonWallet
- TonHub
- OpenMask
- И другие TON кошельки

---

Если возникнут вопросы - просто проверьте логи командой `.\check_status.ps1` 📊
