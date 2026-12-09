
import os
import json
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.environ["BOT_TOKEN"]

ADMIN_ID = 9001511030
DB_FILE = "channels.json"
WELCOME_FILE = "welcome.json"

OWNER_USERNAME = "hidden_hub_ita"

DEFAULT_WELCOME = (
    "👋 BENVENUTO!\n\n"
    "Scegli cosa vuoi fare:\n\n"
    "📂 Consulta tutti i canali e gruppi disponibili.\n\n"
    "🎁 Vuoi ricevere una ricompensa? "
    "Contattami direttamente e inviami i tuoi contenuti!"
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)


def load_channels():
    try:
        with open(DB_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_channels(channels):
    with open(DB_FILE, "w", encoding="utf-8") as file:
        json.dump(channels, file, ensure_ascii=False, indent=2)


def load_welcome():
    try:
        with open(WELCOME_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            "text": DEFAULT_WELCOME,
            "photo": None
        }


def save_welcome(data):
    with open(WELCOME_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def is_admin(update):
    return update.effective_user.id == ADMIN_ID


def main_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📂 TUTTI I CANALI",
                callback_data="public_list"
            )
        ],
        [
            InlineKeyboardButton(
                "🎁 INVIA CONTENUTI E RICEVI RICOMPENSE",
                url=f"https://t.me/{OWNER_USERNAME}"
            )
        ]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome = load_welcome()

    text = welcome.get("text", DEFAULT_WELCOME)
    photo = welcome.get("photo")

    if photo:
        await update.message.reply_photo(
            photo=photo,
            caption=text,
            reply_markup=main_keyboard()
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=main_keyboard()
        )


async def get_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Il tuo ID Telegram personale è:\n{update.effective_user.id}"
    )


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text(
            "Non sei autorizzato ad accedere al pannello amministratore."
        )
        return

    keyboard = [
        [InlineKeyboardButton("➕ Aggiungi canale/gruppo", callback_data="add")],
        [InlineKeyboardButton("📋 Elenco canali/gruppi", callback_data="list")],
        [InlineKeyboardButton("➖ Rimuovi canale/gruppo", callback_data="remove")],
        [InlineKeyboardButton("✏️ Modifica messaggio iniziale", callback_data="edit_welcome")]
    ]

    await update.message.reply_text(
        "⚙️ PANNELLO AMMINISTRATORE",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "public_list":
        channels = load_channels()

        if not channels:
            await query.message.reply_text(
                "Al momento non ci sono canali disponibili."
            )
            return

        keyboard = []

        for channel in channels:
            keyboard.append([
                InlineKeyboardButton(
                    channel["name"],
                    url=channel["link"]
                )
            ])

        await query.message.reply_text(
            "📂 ECCO TUTTI I CANALI E GRUPPI DISPONIBILI:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if not is_admin(update):
        return

    if query.data == "edit_welcome":
        context.user_data["action"] = "welcome"

        await query.message.reply_text(
            "✏️ MODIFICA MESSAGGIO INIZIALE\n\n"
            "Puoi inviarmi:\n\n"
            "📝 SOLO TESTO:\n"
            "Il testo diventerà il nuovo messaggio di benvenuto.\n\n"
            "🖼 FOTO CON DESCRIZIONE:\n"
            "Invia un'immagine con una didascalia. "
            "L'immagine e il testo saranno mostrati insieme.\n\n"
            "⚠️ Se invii solo testo, l'eventuale immagine precedente verrà rimossa."
        )

    elif query.data == "add":
        context.user_data["action"] = "add"

        await query.message.reply_text(
            "➕ AGGIUNGI CANALE O GRUPPO\n\n"
            "Scrivi nome e link separati da una virgola.\n\n"
            "Esempio:\n"
            "Gaming, https://t.me/mio_canale"
        )

    elif query.data == "list":
        channels = load_channels()

        if not channels:
            await query.message.reply_text("Nessun canale presente.")
            return

        message = "📋 ELENCO CANALI E GRUPPI:\n\n"

        for i, channel in enumerate(channels):
            message += f"{i + 1}. {channel['name']}\n{channel['link']}\n\n"

        await query.message.reply_text(message)

    elif query.data == "remove":
        channels = load_channels()

        if not channels:
            await query.message.reply_text(
                "Non ci sono elementi da eliminare."
            )
            return

        keyboard = []

        for i, channel in enumerate(channels):
            keyboard.append([
                InlineKeyboardButton(
                    f"❌ {channel['name']}",
                    callback_data=f"del_{i}"
                )
            ])

        await query.message.reply_text(
            "Quale elemento vuoi eliminare?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data.startswith("del_"):
        index = int(query.data.split("_")[1])
        channels = load_channels()

        if 0 <= index < len(channels):
            removed = channels.pop(index)
            save_channels(channels)

            await query.message.reply_text(
                f"✅ Eliminato: {removed['name']}"
            )


async def receive_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    action = context.user_data.get("action")

    if action == "welcome":

        if update.message.photo:
            photo = update.message.photo[-1].file_id
            text = update.message.caption or "👋 BENVENUTO!"

            save_welcome({
                "text": text,
                "photo": photo
            })

            context.user_data["action"] = None

            await update.message.reply_text(
                "✅ MESSAGGIO INIZIALE AGGIORNATO!\n\n"
                "La nuova immagine e la sua descrizione verranno "
                "mostrate a tutti gli utenti."
            )
            return

        if update.message.text:
            text = update.message.text.strip()

            if not text:
                await update.message.reply_text("Il testo non può essere vuoto.")
                return

            save_welcome({
                "text": text,
                "photo": None
            })

            context.user_data["action"] = None

            await update.message.reply_text(
                "✅ MESSAGGIO INIZIALE AGGIORNATO!\n\n"
                "Il nuovo testo verrà mostrato a tutti gli utenti."
            )
            return

    elif action == "add" and update.message.text:
        try:
            name, link = update.message.text.split(",", 1)

            name = name.strip()
            link = link.strip()

            if not name:
                raise ValueError

            if not (
                link.startswith("https://t.me/")
                or link.startswith("http://t.me/")
            ):
                raise ValueError

            channels = load_channels()

            channels.append({
                "name": name,
                "link": link
            })

            save_channels(channels)

            context.user_data["action"] = None

            await update.message.reply_text(
                f"✅ CANALE AGGIUNTO!\n\n"
                f"Nome: {name}\n"
                f"Link: {link}"
            )

        except ValueError:
            await update.message.reply_text(
                "Formato non valido.\n\n"
                "Usa questo formato:\n"
                "Nome, https://t.me/tuocanale"
            )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", get_id))
    app.add_handler(CommandHandler("admin", admin))

    app.add_handler(CallbackQueryHandler(buttons))

    app.add_handler(
        MessageHandler(
            (filters.TEXT | filters.PHOTO) & ~filters.COMMAND,
            receive_content
        )
    )

    app.run_polling()


if __name__ == "__main__":
    main()
