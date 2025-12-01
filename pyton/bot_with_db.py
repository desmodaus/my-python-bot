print("Bot started")

import os
from dotenv import load_dotenv
import sqlite3
import logging
from typing import Dict, Any, Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.constants import ParseMode 
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    ContextTypes, 
    CallbackQueryHandler, 
    MessageHandler, 
    filters
)

# --- Настройки и Константы ---
# Читаем конфигурацию из переменных окружения и .env (если есть)
load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
# Путь к sqlite базе можно переопределить переменной окружения FRAGMENT_DB
DB_NAME = os.getenv("FRAGMENT_DB", "fragment_bot.db")
WEBAPP_URL = os.getenv("WEBAPP_URL")  # https://example.com/order_confirmation.html (must be HTTPS for Telegram WebApp)

# Включаем логирование
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
# Debug: do not log token value — log only presence to help diagnose environment issues
logger.debug("TELEGRAM_BOT_TOKEN present in os.environ?: %s", bool(os.environ.get('TELEGRAM_BOT_TOKEN')))


# --- Управление Базой Данных (SQLite) ---

def init_db():
    """Инициализирует базу данных и создает таблицу подписок."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                user_id INTEGER NOT NULL,
                lot_url TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                UNIQUE (user_id, lot_url)
            )
        """)
        conn.commit()
        conn.close()
        logger.info("База данных SQLite инициализирована.")
    except Exception as e:
        logger.error(f"Ошибка инициализации БД: {e}")

def subscribe_user(user_id: int, lot_url: str) -> bool:
    """Подписывает пользователя на лот или активирует существующую подписку."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Попытка вставить, если не существует, или обновить, если существует
        cursor.execute("""
            INSERT INTO subscriptions (user_id, lot_url, is_active) 
            VALUES (?, ?, 1)
            ON CONFLICT(user_id, lot_url) DO UPDATE SET is_active = 1
        """, (user_id, lot_url))
        
        conn.commit()
        conn.close()
        logger.info(f"Пользователь {user_id} подписан на лот {lot_url}")
        return True
    except Exception as e:
        logger.error(f"Ошибка при подписке: {e}")
        return False

def unsubscribe_user(user_id: int, lot_url: str) -> bool:
    """Отключает подписку пользователя на лот."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE subscriptions SET is_active = 0 WHERE user_id = ? AND lot_url = ?
        """, (user_id, lot_url))
        conn.commit()
        conn.close()
        logger.info(f"Пользователь {user_id} отписан от лота {lot_url}")
        return cursor.rowcount > 0 
    except Exception as e:
        logger.error(f"Ошибка при отписке: {e}")
        return False
        
def check_subscription_status(user_id: int, lot_url: str) -> Optional[bool]:
    """Проверяет, активна ли подписка."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT is_active FROM subscriptions WHERE user_id = ? AND lot_url = ?
        """, (user_id, lot_url))
        result = cursor.fetchone()
        conn.close()
        
        if result is None:
            return False 
        return result[0] == 1 
    except Exception as e:
        logger.error(f"Ошибка при проверке подписки: {e}")
        return None


# --- Заглушка Парсера Fragment ---

def parse_fragment(url: str) -> Dict[str, str]:
    """Заглушка парсера данных с Fragment. Замените на реальный вызов API."""
    return {
        "deal_price": "4500 TON (~$13500)",
        "security_deposit": "225 TON (~$675)",
        "telegram_username": "@horarfr",
        "web_address": "t.me/horarfr",
        "web3_address": "horarfr.t.me",
        "kyc_info": (
            "You do not need to complete KYC verification, "
            "as the buyer is a verified merchant on Fragment "
            "with a security deposit of 💎 25,000."
        ),
        "lot_url": url 
    }


# --- Обработчики Команд и Сообщений ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает команду /start."""
    await update.message.reply_text(
        "👋 Привет! Я бот для отслеживания лотов Fragment. Отправь мне ссылку, и я покажу детали и предложу подписку."
    )


async def webapp_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /webapp — отправляет кнопку открытия Telegram WebApp (мини-окна).
    Если пользователь уже отправил лот — используем данные лота, иначе используем демо-параметры.
    """
    if not WEBAPP_URL:
        await update.message.reply_text(
            "⚠️ WEBAPP не настроен. Чтобы использовать мини-окно Telegram WebApp, запустите локальный сервер и настройте WEBAPP_URL (см. README)."
        )
        return

    # Use last lot data if available
    last_url = context.user_data.get('last_lot_url')
    seller = 'demo_seller'
    price = 5303
    commission = round(price * 0.05, 2)
    total = round(price + commission, 2)
    order_id = 'demo-' + (context.user_data.get('last_lot_url') or 'local')[:8]

    if last_url:
        # try to extract seller from last lot or reuse demo
        seller_val = (context.user_data.get('last_webapp_url') or '').split('seller=')
        if len(seller_val) > 1:
            seller = seller_val[1].split('&')[0]

    import urllib.parse
    q = {
        'seller': seller,
        'price': price,
        'commission': commission,
        'total': total,
        'id': order_id
    }
    qs = urllib.parse.urlencode(q)
    web_url = f"{WEBAPP_URL}?{qs}"

    # send WebApp button
    button = InlineKeyboardButton("Открыть мини-окно (WebApp)", web_app=WebAppInfo(url=web_url))
    kb = InlineKeyboardMarkup([[button]])
    await update.message.reply_text("Открытие мини-окна", reply_markup=kb)


async def mini_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /mini — показываем внутри чата "мини-окно" (fallback, не нужен ngrok).
    Это полезно для тестирования и работы без внешнего WEBAPP_URL.
    """
    user_url = context.user_data.get('last_lot_url') or 'https://fragment.com/example'
    data = parse_fragment(user_url)

    price_val = data.get('deal_price')
    seller = data.get('telegram_username')
    order_id = 'local-' + (context.user_data.get('last_lot_url') or 'demo')[:8]

    text = (
        f"🔷 <b>Mini‑окно — Подтверждение заказа</b>\n\n"
        f"<b>Продавец:</b> {seller}\n"
        f"<b>Цена:</b> {price_val}\n"
        f"<b>Комиссия:</b> 5%\n"
        f"<b>Итого:</b> (внутренний расчёт)\n\n"
        f"Заказ: <code>{order_id}</code>"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton('Подтвердить и перейти к оплате', callback_data='confirm_local')],
        [InlineKeyboardButton('Открыть на Fragment', url=user_url)],
        [InlineKeyboardButton('Отменить', callback_data='cancel_local')]
    ])

    await update.message.reply_html(text, reply_markup=keyboard)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает входящее сообщение (ссылку на лот)."""
    user_url = update.message.text.strip()
    
    # Простая проверка, чтобы не обрабатывать слишком короткие или невалидные строки
    if len(user_url) < 5 or " " in user_url or not ("fragment.com" in user_url or "t.me" in user_url):
        await update.message.reply_text("Пожалуйста, отправьте корректную ссылку на лот Fragment (например, 'https://fragment.com/...')")
        return

    context.user_data['last_lot_url'] = user_url
    
    data = parse_fragment(user_url)
    
    # Проверяем статус подписки для корректного отображения кнопки
    user_id = update.effective_user.id
    is_subscribed = check_subscription_status(user_id, user_url)
    
    subscription_text = "🔔 Подписаться на обновления"
    subscription_data = 'subscribe'
    if is_subscribed:
        subscription_text = "🔕 Отписаться от обновлений"
        subscription_data = 'unsubscribe'


    text = (
        "ℹ️ <b>Информация о лоте Fragment</b> ℹ️\n\n"
        "▼ <b>FRAGMENT LOT</b>\n"
        f"<b>Цена Сделки:</b> {data['deal_price']}\n"
        f"<b>Залог:</b> {data['security_deposit']}\n\n"
        
        "▼ <b>Сведения о продавце</b>\n"
        f"<b>Username:</b> {data['telegram_username']}\n"
        f"<b>Web3 Адрес:</b> {data['web3_address']}\n\n"
        
        f"{data['kyc_info']}\n"
    )

    # build a start-exchange button: prefer a WebApp button if WEBAPP_URL is configured
    def extract_number(s: str) -> Optional[float]:
        import re
        if not s:
            return None
        m = re.search(r"[0-9,.]+", s)
        if not m:
            return None
        raw = m.group(0).replace(',', '')
        try:
            return float(raw)
        except Exception:
            return None

    start_button = InlineKeyboardButton("▶️ Начать Обмен", callback_data='start_exchange')
    if WEBAPP_URL:
        seller = (data.get('telegram_username') or '').lstrip('@')
        price_val = extract_number(data.get('deal_price'))
        commission_val = round(price_val * 0.05, 2) if price_val is not None else None
        total_val = round(price_val + commission_val, 2) if price_val is not None and commission_val is not None else None
        import urllib.parse, uuid
        q = {
            'seller': seller,
            'price': price_val if price_val is not None else data.get('deal_price'),
            'commission': commission_val if commission_val is not None else '',
            'total': total_val if total_val is not None else '',
            'id': uuid.uuid4().hex[:8]
        }
        qs = urllib.parse.urlencode(q)
        web_url = f"{WEBAPP_URL}?{qs}"
        logger.info(f"Generated WEBAPP URL for user {user_id}: {web_url}")
        # remember web app url for this user so button_handler can re-use it
        context.user_data['last_webapp_url'] = web_url
        start_button = InlineKeyboardButton("▶️ Начать Обмен", web_app=WebAppInfo(url=web_url))
        # add a fallback url button so user can open page in external browser and inspect query params
        fallback_button = InlineKeyboardButton("🌐 Открыть мини-страницу (браузер)", url=web_url)

    # include fallback_button when present so user can open in browser if WebApp flow shows interstitial
    rows = [[start_button], [InlineKeyboardButton(subscription_text, callback_data=subscription_data)], [InlineKeyboardButton("🌐 Открыть на Fragment", url=user_url)]]
    if WEBAPP_URL:
        # insert the fallback link above fragment link
        rows.insert(2, [fallback_button])
    keyboard = InlineKeyboardMarkup(rows)

    await update.message.reply_html(text, reply_markup=keyboard)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатия на inline-кнопки."""
    query = update.callback_query
    await query.answer() 

    action = query.data
    user_id = query.from_user.id
    
    # Получаем URL последнего лота из контекста пользователя
    lot_url = context.user_data.get('last_lot_url')
    
    if not lot_url:
        await query.edit_message_text("❌ Ошибка: Не найден URL лота. Пожалуйста, отправьте ссылку снова.")
        return

    # --- Логика Обмена ---
    if action == 'start_exchange':
        # If WEBAPP_URL is configured the start button is normally a web_app button
        # (which won't send this callback). When callback arrives it means no WebApp
        # is available — show an in-chat mini-window/fallback so user can continue
        if WEBAPP_URL:
            await query.edit_message_text("⚠️ WEBAPP доступен — нажмите кнопку открытия мини-окна.")
            return

        # Build an in-chat mini-window as a fallback (works without ngrok / HTTPS)
        data = parse_fragment(lot_url)
        seller = data.get('telegram_username')
        price = data.get('deal_price')
        order_id = 'local-' + (lot_url or '')[:8]

        mini_text = (
            f"🔷 <b>Mini‑окно — Подтверждение заказа</b>\n\n"
            f"<b>Продавец:</b> {seller}\n"
            f"<b>Цена:</b> {price}\n"
            f"<b>Комиссия:</b> 5%\n"
            f"<b>Итого:</b> (внутренний расчёт)\n\n"
            f"Заказ: <code>{order_id}</code>"
        )

        mini_kb = InlineKeyboardMarkup([
            [InlineKeyboardButton('Подтвердить и перейти к оплате', callback_data='confirm_local')],
            [InlineKeyboardButton('Открыть на Fragment', url=lot_url)],
            [InlineKeyboardButton('Отменить', callback_data='cancel_local')]
        ])

        await query.edit_message_text(mini_text, parse_mode=ParseMode.HTML, reply_markup=mini_kb)
        
    # --- Логика Подписки ---
    elif action == 'subscribe':
        if subscribe_user(user_id, lot_url):
            new_text = f"🔔 Вы успешно подписаны на обновления для лота: <code>{lot_url}</code>"
            # rebuild new keyboard using webapp button if available
            new_start = InlineKeyboardButton("▶️ Начать Обмен", callback_data='start_exchange')
            if WEBAPP_URL:
                web_url = context.user_data.get('last_webapp_url')
                if web_url:
                    new_start = InlineKeyboardButton("▶️ Начать Обмен", web_app=WebAppInfo(url=web_url))

            new_keyboard = InlineKeyboardMarkup([
                [new_start],
                [InlineKeyboardButton("🔕 Отписаться от обновлений", callback_data='unsubscribe')],
                [InlineKeyboardButton("🌐 Открыть на Fragment", url=lot_url)],
            ])
            await query.edit_message_text(new_text, reply_markup=new_keyboard, parse_mode=ParseMode.HTML)
        else:
            await query.edit_message_text("❌ Произошла ошибка при оформлении подписки.")

    # --- Логика Отписки ---
    elif action == 'unsubscribe':
        if unsubscribe_user(user_id, lot_url):
            new_text = f"🔕 Вы отписаны от обновлений для лота: <code>{lot_url}</code>"
            new_start2 = InlineKeyboardButton("▶️ Начать Обмен", callback_data='start_exchange')
            if WEBAPP_URL:
                web_url = context.user_data.get('last_webapp_url')
                if web_url:
                    new_start2 = InlineKeyboardButton("▶️ Начать Обмен", web_app=WebAppInfo(url=web_url))

            new_keyboard = InlineKeyboardMarkup([
                [new_start2],
                [InlineKeyboardButton("🔔 Подписаться на обновления", callback_data='subscribe')],
                [InlineKeyboardButton("🌐 Открыть на Fragment", url=lot_url)],
            ])
            await query.edit_message_text(new_text, reply_markup=new_keyboard, parse_mode=ParseMode.HTML)
        else:
            await query.edit_message_text("❌ Произошла ошибка при отписке или подписка не найдена.")

    # local confirmation flow
    elif action == 'confirm_local':
        # simulate generating payment link; send it to user privately
        seller = (context.user_data.get('last_lot_url') or '').split('/')[-1]
        pay_link = f"https://fragment.com/username/{seller}"
        await query.edit_message_text("✅ Спасибо — ссылка на оплату отправлена в чат.")
        await query.message.reply_text(f"Ссылка на оплату: {pay_link}")

    elif action == 'cancel_local':
        await query.edit_message_text("❌ Операция отменена.")

    else:
        await query.edit_message_text("Неизвестное действие.")


def main():
    """Основная функция, которая запускает бота."""
    
    # 1. Инициализация базы данных (создаст файл fragment_bot.db)
    init_db()

    # 2. Настройка приложения Telegram
    # Do NOT log token contents. Only log presence/absence to avoid leaking secrets.
    logger.info("TELEGRAM_BOT_TOKEN is set" if TELEGRAM_BOT_TOKEN else "TELEGRAM_BOT_TOKEN is not set")
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN не задан. Установите переменную окружения TELEGRAM_BOT_TOKEN и повторите запуск.")
        raise SystemExit(1)

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # 3. Добавление обработчиков
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("webapp", webapp_command))
    app.add_handler(CommandHandler("mini", mini_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    
    # Обработка любых текстовых сообщений, которые не являются командами
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен и готов к работе. Теперь отправьте боту команду /start или ссылку на лот Fragment.")
    
    # 4. Запуск бота
    app.run_polling()

if __name__ == "__main__":
    main()