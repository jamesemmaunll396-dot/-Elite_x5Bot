import os
import sqlite3
import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- CONFIGURATION ---
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
DM_LINK = "https://wa.me/601167662623"
CHANNEL_LINK = "https://www.whatsapp.com/channel/0029VbEh5Db4dTnD6HHeAx3s"

WELCOME_TEXT = (
    "This channel changed my financial story! It helped me pay my debts, and you can join us to learn Forex and Gold trading and work towards improving your financial situation.\n\n"
    "🔥 Welcome to our Forex & Gold Trading Community!"
)

# Make sure these image names match EXACTLY what you uploaded to GitHub
REMINDER_IMAGES = [
    "photo_5798462302557245955_x.jpg",
    "photo_5798462302557245956_x.jpg",
    "photo_5798462302557245957_x.jpg",
    "photo_5798462302557245959_x.jpg",
    "photo_5798462302557245960_w.jpg"
]

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            image_index INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def add_user(user_id):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, image_index FROM users")
    users = cursor.fetchall()
    conn.close()
    return users

def update_user_image_index(user_id, new_index):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET image_index = ? WHERE user_id = ?", (new_index, user_id))
    conn.commit()
    conn.close()

# --- BUTTONS ---
def get_buttons():
    keyboard = [
        [InlineKeyboardButton("💬 DM NOW", url=DM_LINK)],
        [InlineKeyboardButton("📢 JOIN CHANNEL", url=CHANNEL_LINK)]
    ]
    return InlineKeyboardMarkup(keyboard)

# --- HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    add_user(user_id)
    
    # Send Welcome Message with the first image (The Orange one)
    # IMPORTANT: Make sure your orange image is named "This Channel Pay My Depth.png"
    image_path = "This Channel Pay My Depth.png"
    
    try:
        with open(image_path, "rb") as photo:
            await update.message.reply_photo(
                photo=photo,
                caption=WELCOME_TEXT,
                reply_markup=get_buttons()
            )
    except Exception as e:
        # If image fails, send text so the bot doesn't look dead
        logger.error(f"Error sending welcome image: {e}")
        await update.message.reply_text(
            text=WELCOME_TEXT,
            reply_markup=get_buttons()
        )

# --- BACKGROUND REMINDER TASK ---
async def reminder_loop(app: Application):
    # Wait for 3 hours before sending the first reminder
    await asyncio.sleep(3 * 60 * 60) 
    
    while True:
        users = get_all_users()
        for user_id, img_idx in users:
            try:
                # Get the next image in the rotation
                image_path = REMINDER_IMAGES[img_idx % len(REMINDER_IMAGES)]
                
                with open(image_path, "rb") as photo:
                    await app.bot.send_photo(
                        chat_id=user_id,
                        photo=photo,
                        caption=WELCOME_TEXT,
                        reply_markup=get_buttons()
                    )
                
                # Update the database to use the next image next time
                next_index = (img_idx + 1) % len(REMINDER_IMAGES)
                update_user_image_index(user_id, next_index)
                
                # Small delay to prevent hitting Telegram API limits too fast
                await asyncio.sleep(0.5) 
            except Exception as e:
                logger.error(f"Failed to send message to {user_id}: {e}")
        
        # Wait another 3 hours
        await asyncio.sleep(3 * 60 * 60)

async def post_init(app: Application):
    # CRITICAL FIX: Delete any old webhooks that might be blocking the bot
    await app.bot.delete_webhook(drop_pending_updates=True)
    logger.info("Webhook cleared. Starting background reminder task...")
    
    # Start the background loop when the bot starts
    asyncio.create_task(reminder_loop(app))

def main():
    init_db()
    
    # Create the Application
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    # Add handler
    app.add_handler(CommandHandler("start", start))

    # Run the bot
    logger.info("Bot is starting...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
