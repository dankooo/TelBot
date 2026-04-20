from datetime import datetime, timezone
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler

from storage import storage, Note

WAITING_NOTE = 1
BUTTON_TEXTS = {"📝 Добавить заметку", "📋 Мои заметки", "🗑 Удалить заметку", "❓ Помощь"}

HELP_TEXT = (
    "Доступные команды:\n"
    "/add <текст> — добавить заметку\n"
    "/list — показать заметки\n"
    "/delete <номер> — удалить заметку\n"
    "/help — показать справку"
)
KEYBOARD = ReplyKeyboardMarkup(
    [["📝 Добавить заметку", "📋 Мои заметки"], ["🗑 Удалить заметку", "❓ Помощь"]],
    resize_keyboard=True,
)


def make_note(text: str) -> Note:
    return {"text": text, "created_at": datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M")}


def format_note(i: int, note: Note) -> str:
    return f"{i+1}. {note['text']} ({note['created_at']})"


def _save_note(uid: str, text: str) -> None:
    storage.append_note(uid, make_note(text))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    storage.register_user(str(update.effective_user.id))
    name = update.effective_user.first_name
    await update.message.reply_text(f"Привет, {name}! 👋\n\n{HELP_TEXT}", reply_markup=KEYBOARD)


async def ask_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return ConversationHandler.END
    await update.message.reply_text("Введите текст заметки:")
    return WAITING_NOTE


async def receive_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.effective_user:
        return ConversationHandler.END
    text = update.message.text or ""
    _save_note(str(update.effective_user.id), text)
    await update.message.reply_text(f"✅ Заметка добавлена: {text}", reply_markup=KEYBOARD)
    return ConversationHandler.END


async def add_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    text = " ".join(context.args or [])
    if not text:
        await ask_note(update, context)
        return
    _save_note(str(update.effective_user.id), text)
    await update.message.reply_text(f"✅ Заметка добавлена: {text}", reply_markup=KEYBOARD)


async def list_notes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    user_notes = storage.get_user_notes(str(update.effective_user.id))
    if not user_notes:
        await update.message.reply_text("У вас пока нет заметок.")
        return
    note_list = "\n".join(format_note(i, note) for i, note in enumerate(user_notes))
    await update.message.reply_text(f"Ваши заметки:\n{note_list}")


async def ask_delete(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    user_notes = storage.get_user_notes(str(update.effective_user.id))
    if not user_notes:
        await update.message.reply_text("У вас пока нет заметок.")
        return
    buttons = [
        [InlineKeyboardButton(format_note(i, note), callback_data=f"del:{i}")]
        for i, note in enumerate(user_notes)
    ]
    await update.message.reply_text("Выберите заметку для удаления:", reply_markup=InlineKeyboardMarkup(buttons))


async def confirm_delete(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.callback_query or not update.effective_user:
        return
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split(":")[1])  # type: ignore[union-attr]
    removed = storage.delete_note(str(update.effective_user.id), idx)
    if removed is None:
        await query.edit_message_text("Заметка не найдена.")
        return
    await query.edit_message_text(f"🗑 Заметка удалена: {removed['text']}")


async def delete_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    uid = str(update.effective_user.id)
    user_notes = storage.get_user_notes(uid)
    if not user_notes:
        await update.message.reply_text("У вас пока нет заметок.")
        return
    if not context.args:
        note_list = "\n".join(format_note(i, note) for i, note in enumerate(user_notes))
        await update.message.reply_text(f"Укажите номер заметки:\n{note_list}\n\nПример: /delete 1")
        return
    try:
        idx = int(context.args[0]) - 1
        if idx < 0 or idx >= len(user_notes):
            raise ValueError
    except ValueError:
        await update.message.reply_text(f"Укажите номер от 1 до {len(user_notes)}")
        return
    removed = storage.delete_note(uid, idx)
    if removed:
        await update.message.reply_text(f"🗑 Заметка удалена: {removed['text']}")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(HELP_TEXT)


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    text = update.message.text
    if text == "📋 Мои заметки":
        await list_notes(update, context)
    elif text == "🗑 Удалить заметку":
        await ask_delete(update, context)
    elif text == "❓ Помощь":
        await help_command(update, context)
