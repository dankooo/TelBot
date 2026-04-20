import os
from dotenv import load_dotenv
from telegram.ext import (
    Application, CommandHandler,
    MessageHandler, filters, ConversationHandler,
    CallbackQueryHandler,
)
from handlers import (
    WAITING_NOTE, BUTTON_TEXTS,
    start, ask_note, receive_note,
    add_note, list_notes, delete_note,
    ask_delete, confirm_delete,
    help_command, button_handler,
)

load_dotenv()


def main() -> None:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN не задан в .env")

    app = Application.builder().token(token).build()

    button_filter = filters.TEXT & ~filters.COMMAND & ~filters.Regex(
        "^(" + "|".join(BUTTON_TEXTS) + ")$"
    )
    conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📝 Добавить заметку$"), ask_note)],
        states={WAITING_NOTE: [MessageHandler(button_filter, receive_note)]},
        fallbacks=[CommandHandler("start", start)],
    )

    app.add_handler(conv)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_note))
    app.add_handler(CommandHandler("delete", delete_note))
    app.add_handler(CommandHandler("list", list_notes))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(confirm_delete, pattern="^del:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, button_handler))
    app.run_polling()


if __name__ == "__main__":
    main()
