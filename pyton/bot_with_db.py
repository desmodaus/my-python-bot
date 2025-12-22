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
env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(env_path)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))  # ID владельца бота
# Путь к sqlite базе можно переопределить переменной окружения FRAGMENT_DB
DB_NAME = os.getenv("FRAGMENT_DB", "fragment_bot.db")
WEBAPP_URL = os.getenv("WEBAPP_URL")  # https://example.com/order_confirmation.html (must be HTTPS for Telegram WebApp)

# Proxy configuration (optional)
HTTP_PROXY = os.getenv("HTTP_PROXY")
HTTPS_PROXY = os.getenv("HTTPS_PROXY")
if HTTP_PROXY:
    os.environ['HTTP_PROXY'] = HTTP_PROXY
    os.environ['http_proxy'] = HTTP_PROXY
if HTTPS_PROXY:
    os.environ['HTTPS_PROXY'] = HTTPS_PROXY
    os.environ['https_proxy'] = HTTPS_PROXY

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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cancelled_orders (
                username TEXT PRIMARY KEY,
                cancelled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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

def cancel_order(username: str) -> bool:
    """Отменяет ордер для указанного username."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO cancelled_orders (username) VALUES (?)
        """, (username.lstrip('@'),))
        conn.commit()
        conn.close()
        logger.info(f"Ордер для @{username} отменен")
        return True
    except Exception as e:
        logger.error(f"Ошибка при отмене ордера: {e}")
        return False

def is_order_cancelled(username: str) -> bool:
    """Проверяет, отменен ли ордер для username."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT username FROM cancelled_orders WHERE username = ?
        """, (username.lstrip('@'),))
        result = cursor.fetchone()
        conn.close()
        return result is not None
    except Exception as e:
        logger.error(f"Ошибка при проверке отмены ордера: {e}")
        return False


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


# --- Проверка владельца ---

def is_owner(user_id: int) -> bool:
    """Проверяет, является ли пользователь владельцем бота."""
    return user_id == OWNER_ID

# --- Обработчики Команд и Сообщений ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /start command and deep links with order parameters."""
    user_id = update.effective_user.id
    username = update.effective_user.username or "user"
    first_name = update.effective_user.first_name or "User"
    
    # Check for deep link parameter
    if context.args:
        import base64
        try:
            # Decode order data
            encoded_data = context.args[0]
            # Add padding if needed
            padding = 4 - len(encoded_data) % 4
            if padding != 4:
                encoded_data += '=' * padding
            
            order_data = base64.urlsafe_b64decode(encoded_data).decode()
            lot_username, price, commission = order_data.split('_')
            price = int(price)
            commission = int(commission)
            total = price + commission
            
            # Check if order is cancelled
            if is_order_cancelled(lot_username):
                await update.message.reply_text(
                    "❌ <b>Order Cancelled</b>\n\n"
                    "This order has been cancelled by the owner.\n"
                    "You can no longer access this order.",
                    parse_mode='HTML'
                )
                return
            
            if not WEBAPP_URL:
                await update.message.reply_text("❌ WEBAPP_URL is not configured.")
                return
            
            # Form URL with parameters for WebApp
            import urllib.parse, uuid
            q = {
                'user': lot_username,
                'price': price,
                'commission': commission,
                'total': total,
                'lot': lot_username,
                'order_id': str(uuid.uuid4()),
                'tg_user_id': user_id,  # Add Telegram user ID for support chat
                'tg_username': username  # Add username for support chat
            }
            web_url = f"{WEBAPP_URL}?{urllib.parse.urlencode(q)}"
            
            # Form message with order
            text = (
                f"🎯 <b>Your Personal Order</b>\n\n"
                f"<b>Username:</b> @{lot_username}\n"
                f"<b>Address:</b> {lot_username}.t.me\n\n"
                f"💎 <b>Price:</b> {price:,} TON\n"
                f"📈 <b>Commission:</b> {commission:,} TON\n"
                f"💰 <b>Total:</b> {total:,} TON\n\n"
                f"Open the auction to view and pay:"
            )
            
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("💠 Open Auction", web_app=WebAppInfo(url=web_url))],
                [InlineKeyboardButton("✅ Order Status", url=f"{WEBAPP_URL.replace('order_confirmation.html', 'order_status.html')}?user={lot_username}")],
                [InlineKeyboardButton("🌐 Open on Fragment", url="https://fragment.com/")]
            ])
            
            await update.message.reply_text(text, reply_markup=keyboard, parse_mode='HTML')
            return
            
        except Exception as e:
            # If decode failed, show default order with bot username
            pass
    
    # No deep link - send greeting first, then order with user's username
    if not WEBAPP_URL:
        await update.message.reply_text("❌ WEBAPP_URL is not configured.")
        return
    
    # Send greeting message first
    greeting = (
        f"👋 <b>Welcome, {first_name}!</b>\n\n"
        f"I'm your Fragment order assistant.\n"
        f"Let me create a personal order for you..."
    )
    await update.message.reply_text(greeting, parse_mode='HTML')
    
    # Use user's Telegram username directly (or first_name if no username)
    order_username = username if username != "user" else first_name.replace(" ", "_").lower()
    
    # Default order values
    price = 4000
    commission = 200
    total = price + commission
    
    import urllib.parse, uuid
    q = {
        'user': order_username,
        'price': price,
        'commission': commission,
        'total': total,
        'lot': order_username,
        'order_id': str(uuid.uuid4()),
        'tg_user_id': user_id,
        'tg_username': username
    }
    web_url = f"{WEBAPP_URL}?{urllib.parse.urlencode(q)}"
    
    text = (
        f"🎯 <b>Your Personal Order</b>\n\n"
        f"<b>Username:</b> @{order_username}\n"
        f"<b>Address:</b> {order_username}.t.me\n\n"
        f"💎 <b>Price:</b> {price:,} TON\n"
        f"📈 <b>Commission:</b> {commission:,} TON\n"
        f"💰 <b>Total:</b> {total:,} TON\n\n"
        f"Open the auction to view and pay:"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💠 Open Auction", web_app=WebAppInfo(url=web_url))],
        [InlineKeyboardButton("✅ Order Status", url=f"{WEBAPP_URL.replace('order_confirmation.html', 'order_status.html')}?user={order_username}")],
        [InlineKeyboardButton("🌐 Open on Fragment", url="https://fragment.com/")]
    ])
    
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode='HTML')

async def bot_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /bot username price commission - creates personal order in private messages.
    Example: /bot horarfr 4000 200
    """
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    if not WEBAPP_URL:
        await update.message.reply_text("❌ WEBAPP_URL is not configured. Please configure the bot.")
        return
    
    # Parse arguments
    if len(context.args) < 3:
        await update.message.reply_text(
            "❌ Invalid command format\n\n"
            "Use: /bot username price commission\n"
            "Example: /bot horarfr 4000 200"
        )
        return
    
    try:
        username = context.args[0].lstrip('@')
        price = int(context.args[1])
        commission = int(context.args[2])
        total = price + commission
    except ValueError:
        await update.message.reply_text("❌ Price and commission must be numbers")
        return
    
    # Создаём URL для WebApp
    import urllib.parse, uuid
    q = {
        'user': username,
        'price': price,
        'commission': commission,
        'total': total,
        'id': uuid.uuid4().hex[:8]
    }
    qs = urllib.parse.urlencode(q)
    web_url = f"{WEBAPP_URL}?{qs}"
    
    context.user_data['last_webapp_url'] = web_url
    context.user_data['last_lot_url'] = f"https://fragment.com/username/{username}"
    
    # Send message with button
    text = (
        f"🎯 <b>Your Personal Order</b>\n\n"
        f"<b>Username:</b> @{username}\n"
        f"<b>Address:</b> {username}.t.me\n\n"
        f"💎 <b>Price:</b> {price:,} TON\n"
        f"📈 <b>Commission:</b> {commission:,} TON\n"
        f"💰 <b>Total:</b> {total:,} TON\n\n"
        f"Open the auction to view and pay:"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💠 Open Auction", web_app=WebAppInfo(url=web_url))],
        [InlineKeyboardButton("✅ Order Status", url=f"{WEBAPP_URL.replace('order_confirmation.html', 'order_status.html')}?user={username}")],
        [InlineKeyboardButton("🌐 Open on Fragment", url="https://fragment.com/")]
    ])
    
    await update.message.reply_html(text, reply_markup=keyboard)

async def send_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Owner only command."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    """Command /send username price commission - creates link to send to anyone.
    Example: /send horarfr 4000 200
    """
    if not WEBAPP_URL:
        await update.message.reply_text("❌ WEBAPP_URL is not configured.")
        return
    
    # Parse arguments
    if len(context.args) < 3:
        await update.message.reply_text(
            "❌ Invalid command format\n\n"
            "Use: /send username price commission\n"
            "Example: /send horarfr 4000 200\n\n"
            "You will receive a link that you can send to anyone"
        )
        return
    
    try:
        username = context.args[0].lstrip('@')
        price = int(context.args[1])
        commission = int(context.args[2])
        total = price + commission
    except ValueError:
        await update.message.reply_text("❌ Price and commission must be numbers")
        return
    
    # Создаем уникальный параметр для deep link
    import base64
    order_data = f"{username}_{price}_{commission}"
    encoded_data = base64.urlsafe_b64encode(order_data.encode()).decode().rstrip('=')
    
    # Получаем username бота
    bot_username = (await context.bot.get_me()).username
    
    # Создаем deep link
    deep_link = f"https://t.me/{bot_username}?start={encoded_data}"
    
    # Send link
    await update.message.reply_text(
        f"✅ <b>Order link created!</b>\n\n"
        f"<b>Lot:</b> @{username}\n"
        f"<b>Price:</b> {price:,} TON\n"
        f"<b>Commission:</b> {commission:,} TON\n"
        f"<b>Total:</b> {total:,} TON\n\n"
        f"📎 <b>Send this link:</b>\n"
        f"<code>{deep_link}</code>\n\n"
        f"When someone clicks the link, the bot will automatically open with this order",
        parse_mode='HTML'
    )


async def close_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /close @username - cancels order for user. Owner only."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    # Parse arguments
    if len(context.args) < 1:
        await update.message.reply_text(
            "❌ Invalid command format\n\n"
            "Use: /close @username\n"
            "Example: /close @horarfr\n\n"
            "This will cancel the order and prevent access"
        )
        return
    
    username = context.args[0].lstrip('@')
    
    # Cancel order in database
    if cancel_order(username):
        await update.message.reply_text(
            f"✅ <b>Order cancelled!</b>\n\n"
            f"<b>Username:</b> @{username}\n\n"
            f"This user will no longer be able to access their order.\n"
            f"They will see 'Order cancelled' message.",
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text("❌ Failed to cancel order. Check logs for details.")


async def reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /reply user_id message - reply to support request. Owner only."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    # Parse arguments
    if len(context.args) < 2:
        await update.message.reply_text(
            "❌ Invalid command format\n\n"
            "Use: /reply user_id_or_username Your message here\n"
            "Examples:\n"
            "  /reply 123456789 Thank you!\n"
            "  /reply @username Thank you!"
        )
        return
    
    try:
        target = context.args[0].lstrip('@')
        message = ' '.join(context.args[1:])
        
        # Try to parse as user_id (number) or use as username
        try:
            user_id = int(target)
            send_to_user_id = user_id
            reply_identifier = str(user_id)
        except ValueError:
            # It's a username, use "unknown" as identifier for now
            # Messages will be saved by username in chat history
            import json
            chat_file = 'pyton/support_chats.json' if os.path.exists('pyton/support_chats.json') else 'support_chats.json'
            
            send_to_user_id = None
            reply_identifier = 'unknown'  # Will match messages from WebApp
            
            # Try to find user_id by username in chat history
            if os.path.exists(chat_file):
                try:
                    with open(chat_file, 'r', encoding='utf-8') as f:
                        chats = json.load(f)
                        for uid, chat_data in chats.items():
                            # Check if username matches or if this is the unknown user
                            if (chat_data.get('username', '').lower() == target.lower() or 
                                (uid == 'unknown' and len(chats) == 1)):
                                reply_identifier = uid
                                # Try to get actual user_id if available
                                if uid != 'unknown' and uid.isdigit():
                                    send_to_user_id = int(uid)
                                break
                except:
                    pass
            
            # For unknown users, send reply via notification (they'll see it in WebApp)
            if not send_to_user_id:
                # Save to chat history so user sees reply in WebApp
                import requests
                flask_url = os.getenv('WEBAPP_URL', '').replace('/order_confirmation.html', '')
                if flask_url:
                    try:
                        requests.post(
                            f"{flask_url}/support_reply",
                            json={'user_id': reply_identifier, 'message': message},
                            timeout=5
                        )
                        await update.message.reply_text(
                            f"✅ <b>Reply saved to chat!</b>\n\n"
                            f"<b>To:</b> @{target}\n"
                            f"<b>Message:</b> {message}\n\n"
                            f"User will see your reply when they open support chat.",
                            parse_mode='HTML'
                        )
                        return
                    except Exception as e:
                        print(f"Failed to save to chat history: {e}")
                
                await update.message.reply_text(
                    f"❌ Could not find user @{target} in chat history.\n\n"
                    f"User must send a support message first before you can reply."
                )
                return
        
        # Save to chat history via Flask
        import requests
        flask_url = os.getenv('WEBAPP_URL', '').replace('/order_confirmation.html', '')
        if flask_url:
            try:
                requests.post(
                    f"{flask_url}/support_reply",
                    json={'user_id': reply_identifier, 'message': message},
                    timeout=5
                )
            except Exception as e:
                print(f"Failed to save to chat history: {e}")
        
        # Send message to user
        await context.bot.send_message(
            chat_id=send_to_user_id,
            text=f"💬 <b>Support Reply:</b>\n\n{message}",
            parse_mode='HTML'
        )
        
        await update.message.reply_text(
            f"✅ <b>Reply sent!</b>\n\n"
            f"<b>To:</b> {target}\n"
            f"<b>Message:</b> {message}",
            parse_mode='HTML'
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to send reply: {str(e)}")


async def webapp_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Owner only command."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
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
    """Owner only command."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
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
    """Обрабатывает входящее сообщение (username или ссылку на лот)."""
    user_input = update.message.text.strip()
    
    # Проверяем, это username или ссылка
    if user_input.startswith('@') or (len(user_input) > 0 and len(user_input) < 33 and " " not in user_input and "." not in user_input):
        # Это username - создаём лот для него
        username = user_input.lstrip('@')
        
        # Сохраняем как "лот" для истории
        fake_url = f"https://fragment.com/username/{username}"
        context.user_data['last_lot_url'] = fake_url
        
        # Открываем WebApp напрямую с этим username
        if WEBAPP_URL:
            import urllib.parse, uuid
            # Дефолтные значения для аукциона
            price = 4000
            commission = 200
            total = 4200
            
            q = {
                'user': username,
                'price': price,
                'commission': commission,
                'total': total,
                'id': uuid.uuid4().hex[:8]
            }
            qs = urllib.parse.urlencode(q)
            web_url = f"{WEBAPP_URL}?{qs}"
            
            context.user_data['last_webapp_url'] = web_url
            
            text = (
                f"🎯 <b>Лот создан для username</b>\n\n"
                f"<b>Username:</b> @{username}\n"
                f"<b>Адрес:</b> {username}.t.me\n\n"
                f"💎 <b>Текущая ставка:</b> {price:,} TON\n"
                f"📈 <b>Шаг ставки:</b> {commission} TON (5%)\n"
                f"💰 <b>Минимальная ставка:</b> {total:,} TON\n\n"
                f"Откройте аукцион для подключения кошелька и обмена:"
            )
            
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("💠 Открыть аукцион", web_app=WebAppInfo(url=web_url))],
                [InlineKeyboardButton("📊 История ставок", callback_data=f'bid_history:{username}')],
                [InlineKeyboardButton("🌐 Открыть на Fragment", url="https://fragment.com/")]
            ])
            
            await update.message.reply_html(text, reply_markup=keyboard)
            return
        else:
            await update.message.reply_text("❌ WEBAPP_URL не настроен. Пожалуйста, настройте бота.")
            return
    
    elif "fragment.com" in user_input or "t.me" in user_input:
        # Это ссылка на лот - используем старую логику
        user_url = user_input
        context.user_data['last_lot_url'] = user_url
        data = parse_fragment(user_url)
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
    else:
        await update.message.reply_text(
            "❌ Пожалуйста, отправьте:\n"
            "• Username (например: @username или username)\n"
            "• Ссылку на лот Fragment\n"
            "• Команду /start для начала работы"
        )
        return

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


async def web_app_data_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle data sent from the Telegram WebApp (web_app_data)."""
    try:
        raw = update.message.web_app_data.data
    except Exception:
        raw = None

    if not raw:
        await update.message.reply_text("❌ Получены пустые данные из WebApp.")
        return

    # Try to parse JSON payload
    import json
    try:
        payload = json.loads(raw)
    except Exception:
        payload = {"raw": raw}

    user_id = update.effective_user.id
    logger.info(f"Received WebApp data from {user_id}: {payload}")

    # Определяем, содержит ли payload данные кошелька
    wallet_keys = {"wallet_address", "balance_ton", "nft_count", "ip"}
    if wallet_keys & set(payload.keys()):
        # Формируем приватный ответ с данными кошелька
        reply_lines = ["✅ Кошелёк подключён",
                       f"Адрес: {payload.get('wallet_address')}",
                       f"Баланс: {payload.get('balance_ton')} TON",
                       f"NFT: {payload.get('nft_count')}",
                       f"IP: {payload.get('ip')}"]
        await update.message.reply_text("\n".join(reply_lines))
    else:
        # Общий случай — заявка / ставка
        reply_text = "✅ Получена заявка. Подробности: \n"
        for k, v in payload.items():
            reply_text += f"• {k}: {v}\n"
        await update.message.reply_text(reply_text)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатия на inline-кнопки."""
    query = update.callback_query
    await query.answer() 

    action = query.data
    user_id = query.from_user.id
    
    # Получаем URL последнего лота из контекста пользователя
    lot_url = context.user_data.get('last_lot_url')
    
    # Проверяем lot_url только для действий, которым он нужен
    if action in ['start_exchange', 'subscribe', 'unsubscribe'] and not lot_url:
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

    # Обработка Place bid
    elif action.startswith('place_bid:'):
        parts = action.split(':')
        if len(parts) == 4:
            username = parts[1]
            price = float(parts[2])
            commission = float(parts[3])
            total = price + commission
            
            # Генерируем TON адрес для оплаты (это пример, замените на реальный)
            ton_wallet_address = "EQD1234567890abcdef_example_TON_address"
            
            bid_text = (
                f"💳 <b>Подключение криптокошелька</b>\n\n"
                f"<b>Заказ для:</b> @{username}\n"
                f"<b>Сумма к оплате:</b> {int(total)} TON\n\n"
                f"<b>Детали платежа:</b>\n"
                f"• Цена: {int(price)} TON\n"
                f"• Комиссия: {int(commission)} TON\n\n"
                f"Выберите кошелёк для подключения:"
            )
            
            # Ссылки для подключения разных кошельков
            tonkeeper_link = f"https://app.tonkeeper.com/transfer/{ton_wallet_address}?amount={int(total * 1000000000)}&text=Payment for @{username}"
            tonhub_link = f"https://tonhub.com/transfer/{ton_wallet_address}?amount={int(total * 1000000000)}&text=Payment for @{username}"
            
            wallet_kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("💠 Tonkeeper", url=tonkeeper_link)],
                [InlineKeyboardButton("💠 Tonhub", url=tonhub_link)],
                [InlineKeyboardButton("💼 MyTonWallet", url=f"https://mytonwallet.io/")],
                [InlineKeyboardButton("📋 Копировать адрес", callback_data=f'copy_address:{ton_wallet_address}')],
                [InlineKeyboardButton("❌ Отменить", callback_data='cancel_local')]
            ])
            await query.edit_message_text(bid_text, parse_mode=ParseMode.HTML, reply_markup=wallet_kb)
        else:
            await query.edit_message_text("Ошибка данных ставки.")
    
    # Подтверждение ставки
    elif action.startswith('confirm_bid:'):
        parts = action.split(':')
        if len(parts) == 3:
            username = parts[1]
            amount = parts[2]
            await query.edit_message_text(
                f"✅ <b>Ставка размещена!</b>\n\n"
                f"@{username}\n"
                f"Сумма: {amount} TON\n\n"
                f"Ссылка на оплату: https://fragment.com/username/{username}",
                parse_mode=ParseMode.HTML
            )
    
    # Копирование адреса кошелька
    elif action.startswith('copy_address:'):
        address = action.split(':', 1)[1] if ':' in action else ''
        await query.answer(f"Адрес скопирован: {address}", show_alert=True)
    
    # История ставок
    elif action.startswith('bid_history:'):
        username = action.split(':')[1] if ':' in action else 'unknown'
        
        # Создаём ссылку на страницу статуса заказа
        if WEBAPP_URL:
            base_url = WEBAPP_URL.replace('/order_confirmation.html', '')
            import urllib.parse
            params = {
                'user': username,
                'amount': '4200',
                'order_id': context.user_data.get('last_webapp_url', '')[-8:] if context.user_data.get('last_webapp_url') else 'N/A',
                'status': 'success'
            }
            qs = urllib.parse.urlencode(params)
            status_url = f"{base_url}/order_status.html?{qs}"
            
            history_text = (
                f"✅ <b>Order Status for @{username}</b>\n\n"
                f"<b>Status:</b> 🟢 Paid & Listed\n"
                f"<b>Username:</b> @{username}\n"
                f"<b>Amount:</b> 4200 TON\n\n"
                f"Your bid has been successfully placed and is now visible on Fragment!\n\n"
                f"Click the button below to view your order confirmation:"
            )
            
            status_kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("🌐 Open on Fragment", url="https://fragment.com/")],
                [InlineKeyboardButton("✅ View Order Status", url=status_url)]
            ])
            await query.edit_message_text(history_text, parse_mode=ParseMode.HTML, reply_markup=status_kb)
        else:
            history_text = (
                f"📊 <b>Bid History для @{username}</b>\n\n"
                f"<b>Price:</b> 💠 5,050\n"
                f"<b>Date:</b> 7 Apr 2025 at 17:36\n"
                f"<b>From:</b> <code>UQCPC5z1uZy7PL8tgic...x-_iyrcFUJR3BfpSU8W</code>\n\n"
                f"<i>История обновляется автоматически</i>"
            )
            back_kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("« Назад", callback_data=f'place_bid:{username}:4000:200')]
            ])
            await query.edit_message_text(history_text, parse_mode=ParseMode.HTML, reply_markup=back_kb)

    else:
        await query.edit_message_text("Неизвестное действие.")

async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Owner only command."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    """Команда /history — показывает историю ставок пользователя."""
    user = update.effective_user
    username = user.username or user.first_name or "user"
    
    # Получаем последний лот из user_data
    last_lot_url = context.user_data.get('last_lot_url')
    
    if last_lot_url:
        # Извлекаем имя пользователя из URL
        lot_username = last_lot_url.split('/')[-1]
        fragment_url = f"https://fragment.com/username/{lot_username}"
        
        # Создаём ссылку на страницу статуса
        if WEBAPP_URL:
            base_url = WEBAPP_URL.replace('/order_confirmation.html', '')
            import urllib.parse
            params = {
                'user': lot_username,
                'amount': '4200',
                'order_id': context.user_data.get('last_webapp_url', '')[-8:] if context.user_data.get('last_webapp_url') else 'N/A',
                'status': 'success'
            }
            qs = urllib.parse.urlencode(params)
            status_url = f"{base_url}/order_status.html?{qs}"
            
            text = (
                f"✅ <b>Order Status</b>\n\n"
                f"<b>Your Telegram:</b> @{username}\n"
                f"<b>Username Lot:</b> @{lot_username}\n"
                f"<b>Status:</b> 🟢 Paid & Listed\n\n"
                f"Your order has been successfully placed and is now active on Fragment!"
            )
            
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🌐 Open on Fragment", url="https://fragment.com/")],
                [InlineKeyboardButton("✅ View Order Confirmation", url=status_url)]
            ])
        else:
            text = (
                f"📊 <b>История ставок</b>\n\n"
                f"<b>Ваш Telegram:</b> @{username}\n"
                f"<b>Лот:</b> {lot_username}\n\n"
                f"Посмотрите историю своих ставок и подтвердите оплату на сайте Fragment:"
            )
            
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🌐 Открыть историю на Fragment", url=fragment_url)],
                [InlineKeyboardButton("📋 Мои активные лоты", callback_data="my_lots")]
            ])
        
        await update.message.reply_html(text, reply_markup=keyboard)
    else:
        await update.message.reply_text(
            "📊 История ставок пуста.\n\n"
            "Сначала отправьте мне username или ссылку на лот Fragment."
        )

async def getchatid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Owner only command."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    """Command /getchatid - shows chat ID for setting up notifications."""
    chat = update.effective_chat
    
    if chat.type == 'private':
        await update.message.reply_text(
            "⚠️ This command only works in groups!\n\n"
            "Add me to your group and send /getchatid there."
        )
        return
    
    chat_info = (
        f"📋 <b>Chat ID for Notifications</b>\n\n"
        f"🆔 <b>Chat ID:</b> <code>{chat.id}</code>\n\n"
        f"📝 Copy this ID and add it to your .env file:\n"
        f"<code>NOTIFICATION_CHAT_ID={chat.id}</code>\n\n"
        f"💬 <b>Chat Info:</b>\n"
        f"📂 Type: {chat.type}\n"
    )
    
    if chat.title:
        chat_info += f"📌 Title: {chat.title}\n"
    if chat.username:
        chat_info += f"🔗 Username: @{chat.username}\n"
    
    await update.message.reply_text(chat_info, parse_mode='HTML')

async def info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Owner only command."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("❌ This command is only available to the bot owner.")
        return
    
    """Command /info - shows detailed user and chat information (replaces @userinfobot)."""
    user = update.effective_user
    chat = update.effective_chat
    message = update.message
    
    # User information
    user_info = (
        f"👤 <b>User Information</b>\n\n"
        f"🆔 <b>User ID:</b> <code>{user.id}</code>\n"
        f"👤 <b>Username:</b> @{user.username if user.username else 'None'}\n"
        f"📝 <b>First Name:</b> {user.first_name}\n"
    )
    
    if user.last_name:
        user_info += f"📝 <b>Last Name:</b> {user.last_name}\n"
    
    user_info += f"🤖 <b>Is Bot:</b> {'Yes' if user.is_bot else 'No'}\n"
    user_info += f"🌐 <b>Language:</b> {user.language_code if user.language_code else 'Unknown'}\n"
    
    # Chat information
    user_info += f"\n💬 <b>Chat Information</b>\n\n"
    user_info += f"🆔 <b>Chat ID:</b> <code>{chat.id}</code>\n"
    user_info += f"📂 <b>Chat Type:</b> {chat.type}\n"
    
    if chat.title:
        user_info += f"📌 <b>Chat Title:</b> {chat.title}\n"
    if chat.username:
        user_info += f"🔗 <b>Chat Username:</b> @{chat.username}\n"
    
    # Message information
    if message:
        user_info += f"\n✉️ <b>Message Information</b>\n\n"
        user_info += f"🆔 <b>Message ID:</b> <code>{message.message_id}</code>\n"
        user_info += f"📅 <b>Date:</b> {message.date.strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
    
    # Bot information
    bot_info_obj = await context.bot.get_me()
    user_info += f"\n🤖 <b>Bot Information</b>\n\n"
    user_info += f"🆔 <b>Bot ID:</b> <code>{bot_info_obj.id}</code>\n"
    user_info += f"👤 <b>Bot Username:</b> @{bot_info_obj.username}\n"
    user_info += f"📝 <b>Bot Name:</b> {bot_info_obj.first_name}\n"
    
    await update.message.reply_text(user_info, parse_mode='HTML')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Shows list of available commands for bot owner."""
    # Owner check
    if not is_owner(update.effective_user.id):
        await update.message.reply_text(
            "ℹ️ <b>Available Commands:</b>\n\n"
            "/start - Start the bot and create order\n"
            "💬 Support - Contact support via chat button",
            parse_mode='HTML'
        )
        return
    
    # Owner commands
    help_text = """
📋 <b>BOT OWNER COMMANDS</b>

<b>📦 Order Management:</b>
/send @username price commission - Create order link
  Example: /send @user 4000 200

/close @username - Cancel order
  Example: /close @user

<b>💬 Support Chat:</b>
/reply user_id message - Reply to support request
  Example: /reply 123456789 Hello!
  Example: /reply @username Hello!

<b>ℹ️ Information:</b>
/info - Get detailed chat/user information
/getchatid - Get current chat ID
/help - Show this help message

<b>🌐 WebApp:</b>
/webapp - Open WebApp with your username
/mini - Open mini WebApp

<b>⚙️ Settings:</b>
Bot Token: {token}
Owner ID: {owner_id}
Notification Group: {chat_id}
WebApp URL: {webapp_url}
""".format(
        token="8414..." + TELEGRAM_BOT_TOKEN[-10:] if TELEGRAM_BOT_TOKEN else "Not set",
        owner_id=OWNER_ID,
        chat_id=NOTIFICATION_CHAT_ID,
        webapp_url=WEBAPP_URL[:50] + "..." if WEBAPP_URL and len(WEBAPP_URL) > 50 else WEBAPP_URL or "Not set"
    )
    
    await update.message.reply_text(help_text, parse_mode='HTML')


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
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("info", info_command))
    app.add_handler(CommandHandler("getchatid", getchatid_command))
    app.add_handler(CommandHandler("webapp", webapp_command))
    app.add_handler(CommandHandler("mini", mini_command))
    app.add_handler(CommandHandler("reply", reply_command))
    app.add_handler(CallbackQueryHandler(button_handler))

    async def ordertelegrem_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Команда: /ordertelegrem_bot username цена комиссия
        Пример: /ordertelegrem_bot hwzf 4000 200
        """
        args = context.args
        if len(args) != 3:
            await update.message.reply_text("Использование: /ordertelegrem_bot username цена комиссия\nПример: /ordertelegrem_bot hwzf 4000 200")
            return
        username = args[0].lstrip('@')
        try:
            price = float(args[1])
            commission = float(args[2])
        except Exception:
            await update.message.reply_text("Цена и комиссия должны быть числами! Пример: /ordertelegrem_bot hwzf 4000 200")
            return
        total = price + commission
        
        # Формируем красивое сообщение в стиле Fragment
        usd_rate = 3.0
        price_usd = round(price * usd_rate, 2)
        total_usd = round(total * usd_rate, 2)
        step = round(price * 0.05, 2)
        min_bid = price + step
        min_bid_usd = round(min_bid * usd_rate, 2)
        
        text = (
            f"<b>{username}.t.me</b>\n"
            f"<code>On auction</code>\n\n"
            f"<b>Highest Bid</b>\n"
            f"💠 {int(price):,} TON\n"
            f"~ ${price_usd:,.0f}\n\n"
            f"<b>Bid Step</b>\n"
            f"💠 {int(step):,} TON\n"
            f"5%\n\n"
            f"<b>Minimum Bid</b>\n"
            f"💠 {int(min_bid):,} TON\n"
            f"~ ${min_bid_usd:,.0f}\n\n"
            f"<b>Telegram Username:</b> @{username}\n"
            f"<b>Web Address:</b> t.me/{username}\n"
            f"<b>TON Web 3.0 Address:</b> {username}.t.me\n\n"
            f"<b>Комиссия:</b> +{int(commission)} TON\n"
            f"<b>ИТОГО:</b> {int(total)} TON (~ ${total_usd:,.0f})\n"
        )
        
        # Создаём кнопки: WebApp и inline-вариант
        base_url = WEBAPP_URL or "http://localhost:8081/order_confirmation.html"
        import urllib.parse
        params = {
            'user': username,
            'price': price,
            'commission': commission,
            'total': total
        }
        qs = urllib.parse.urlencode(params)
        url = f"{base_url}?{qs}"
        
        keyboard = [
            [InlineKeyboardButton("💠 Открыть аукцион", web_app=WebAppInfo(url=url))],
            [InlineKeyboardButton("📊 История ставок", callback_data=f'bid_history:{username}')]
        ]
        kb = InlineKeyboardMarkup(keyboard)
        await update.message.reply_html(text, reply_markup=kb)

    app.add_handler(CommandHandler("bot", bot_command))
    app.add_handler(CommandHandler("send", send_command))
    app.add_handler(CommandHandler("close", close_command))
    app.add_handler(CommandHandler("ordertelegrem_bot", ordertelegrem_bot))
    app.add_handler(CommandHandler("history", history_command))

    # Обработка любых текстовых сообщений, которые не являются командами
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    # Handle WebApp data messages when user submits inside the WebApp
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, web_app_data_handler))

    logger.info("Бот запущен и готов к работе. Теперь отправьте боту команду /start или ссылку на лот Fragment.")
    
    # 4. Запуск бота
    app.run_polling()

if __name__ == "__main__":
    main()