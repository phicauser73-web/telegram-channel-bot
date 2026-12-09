
import os
import json
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = 9260199123
DB_FILE = "channels.json"

logging.basicConfig(level=logging.INFO)

def load_channels():
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_channels(channels):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)

def is_admin(update):
    return update.effective_user.id == ADMIN_ID

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    channels = load_channels()
    keyboard = []

    for i, channel in enumerate(channels):
        keyboard.append([
            InlineKeyboardButton(
                channel["name"],
                url=channel["link"]
            )
        ])

    if not keyboard:
        keyboard.append([
            InlineKeyboardButton("Nessun canale disponibile", callback_data="none")
        ])

    await update.message.reply_text(
        "Benvenuto! Scegli un canale o gruppo:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_admin(update):
        await update.message.reply_text(
            f"Accesso negato.\nIl tuo ID Telegram è: {user_id}\n"
            f"ID autorizzato: {ADMIN_ID}"
        )
        return

    keyboard = [
        [InlineKeyboardButton("➕ Aggiungi canale/gruppo", callback_data="add")],
        [InlineKeyboardButton("📋 Elenco canali/gruppi", callback_data="list")],
        [InlineKeyboardButton("➖ Rimuovi canale/gruppo", callback_data="remove")]
    ]

    await update.message.reply_text(
        "Pannello amministratore:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    keyboard = [
        [InlineKeyboardButton("➕ Aggiungi canale/gruppo", callback_data="add")],
        [InlineKeyboardButton("📋 Elenco canali/gruppi", callback_data="list")],
        [InlineKeyboardButton("➖ Rimuovi canale/gruppo", callback_data="remove")]
    ]

    await update.message.reply_text(
        "Pannello amministratore:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not is_admin(update):
        return

    if query.data == "add":
        context.user_data["action"] = "add"
        await query.message.reply_text(
            "Invia il nome e il link separati da una virgola.\n"
            "Esempio:\nGaming, https://t.me/mio_canale"
        )

    elif query.data == "list":
        channels = load_channels()
        if not channels:
            await query.message.reply_text("Non ci sono canali salvati.")
        else:
            result = "\n".join(
                f"{i+1}. {c['name']} - {c['link']}"
                for i, c in enumerate(channels)
            )
            await query.message.reply_text(result)

    elif query.data == "remove":
        channels = load_channels()
        if not channels:
            await query.message.reply_text("Non ci sono elementi da rimuovere.")
            return

        keyboard = [
            [InlineKeyboardButton(c["name"], callback_data=f"del_{i}")]
            for i, c in enumerate(channels)
        ]
        await query.message.reply_text(
            "Quale vuoi eliminare?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data.startswith("del_"):
        index = int(query.data.split("_")[1])
        channels = load_channels()
        if 0 <= index < len(channels):
            removed = channels.pop(index)
            save_channels(channels)
            await query.message.reply_text(
                f"Eliminato: {removed['name']}"
            )

async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if context.user_data.get("action") == "add":
        try:
            name, link = update.message.text.split(",", 1)
            name = name.strip()
            link = link.strip()

            if not name or not (
                link.startswith("https://t.me/") or
                link.startswith("http://t.me/")
            ):
                raise ValueError()

            channels = load_channels()
            channels.append({"name": name, "link": link})
            save_channels(channels)

            context.user_data["action"] = None
            await update.message.reply_text(
                f"✅ Aggiunto: {name}"
            )
        except ValueError:
            await update.message.reply_text(
                "Formato non valido. Riprova:\n"
                "Nome, https://t.me/link"
            )

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))

    app.run_polling()

if __name__ == "__main__":
    main()

