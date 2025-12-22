"""
Скрипт для получения ID группы.
Запустите этот скрипт, затем отправьте любое сообщение в группу.
"""
import os
from dotenv import load_dotenv
import requests

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TOKEN:
    print("❌ TELEGRAM_BOT_TOKEN не найден в .env")
    exit(1)

print("\n" + "="*60)
print("📋 Инструкция:")
print("="*60)
print("1. Добавьте бота в вашу группу")
print("2. Отправьте любое сообщение в группу (например: /start)")
print("3. Нажмите Enter здесь...")
print("="*60)
input()

url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
response = requests.get(url)

if response.status_code != 200:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.text)
    exit(1)

data = response.json()
if not data.get("result"):
    print("❌ Нет сообщений. Отправьте сообщение в группу и попробуйте снова.")
    exit(1)

print("\n" + "="*60)
print("✅ Найденные чаты:")
print("="*60)

found_groups = set()
for update in data["result"]:
    if "message" in update:
        chat = update["message"]["chat"]
        chat_type = chat.get("type")
        chat_id = chat.get("id")
        chat_title = chat.get("title", "Без названия")
        
        if chat_type in ["group", "supergroup"]:
            found_groups.add((chat_id, chat_title, chat_type))

if not found_groups:
    print("❌ Группы не найдены. Убедитесь что:")
    print("   1. Бот добавлен в группу")
    print("   2. Вы отправили сообщение в группу")
    exit(1)

for chat_id, title, chat_type in found_groups:
    print(f"\n📱 Группа: {title}")
    print(f"   Тип: {chat_type}")
    print(f"   ✅ ID: {chat_id}")
    print(f"\n   Скопируйте это в .env:")
    print(f"   NOTIFICATION_CHAT_ID={chat_id}")
    print("="*60)
