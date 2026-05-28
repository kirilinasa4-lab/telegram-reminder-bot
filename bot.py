import logging
import traceback
from datetime import time

import pytz
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, Application

# ─────────────────────────────────────────────
#  CREDENTIALS
# ─────────────────────────────────────────────
TOKEN   = "8604301321:AAEn9Sc3HXgKSvkRB81agmSTvBL801SQSDc"
CHAT_ID = 6518594826

# ─────────────────────────────────────────────
#  TIMEZONE
# ─────────────────────────────────────────────
JERUSALEM = pytz.timezone("Asia/Jerusalem")

# ─────────────────────────────────────────────
#  WEEKLY SCHEDULE  (0=Sunday … 6=Saturday)
# ─────────────────────────────────────────────
WEEKLY_SCHEDULE = {
    0: [  # Sunday
        (19, 30,
         "Пришло время позаниматься английским 30 минут, ивритом 30 минут, "
         "ну и на TryHackMe 1 час-полтора, если силы будут 😁 "
         "ну и в зал конечно же: грудь / трицепс!"),
    ],
    1: [  # Monday
        (18, 30,
         "🇬🇧 Английский — 30 мин\n"
         "🇮🇱 Иврит — 30–40 мин\n"
         "💻 TryHackMe — 1.5–2 часа (практика + заметки)\n"
         "Отдых вечером 🫣"),
    ],
    2: [  # Tuesday
        (19, 30,
         "🇬🇧 Английский чтение — 30 мин\n"
         "🇮🇱 Иврит — 20–30 мин (лёгкий режим)\n"
         "🏋️ Зал — спина / бицепс\n"
         "💻 TryHackMe — 45–60 мин (лайт)"),
    ],
    3: [  # Wednesday
        (16, 0,
         "💻 TryHackMe — 2 часа (основной прогресс)\n"
         "🇬🇧 Английский — 30–40 мин\n"
         "🇮🇱 Иврит — 30 мин"),
    ],
    4: [  # Thursday
        (13, 30,
         "🇬🇧 Английский — 30 мин (что-то интересное, не скучное)\n"
         "🇮🇱 Иврит — 20–30 мин\n"
         "🏋️ Зал — ноги / плечи (или отдых, если устал)\n"
         "Лёгкий TryHackMe — 30–60 мин максимум"),
    ],
    5: [  # Friday
        (16, 0,
         "💻 TryHackMe — 2–3 часа (основной рывок недели)\n"
         "🇬🇧 Английский — 40 мин\n"
         "🇮🇱 Иврит — 30–40 мин\n"
         "Отдых / музыка / игры вечером 🎮🎧"),
    ],
    6: [  # Saturday
        (16, 0,
         "Лёгкий английский 20 минут, лёгкий иврит 20 минут "
         "и по желанию кибербезопасность 🛡️"),
    ],
}

# ─────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)


# ─────────────────────────────────────────────
#  REMINDER CALLBACK
# ─────────────────────────────────────────────
async def send_reminder(context: ContextTypes.DEFAULT_TYPE) -> None:
    message: str = context.job.data  # type: ignore[union-attr]
    await context.bot.send_message(chat_id=CHAT_ID, text=message)
    logger.info("Sent: %s", message[:60])


# ─────────────────────────────────────────────
#  ERROR HANDLER
# ─────────────────────────────────────────────
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled exception:", exc_info=context.error)

    tb_text = "".join(
        traceback.format_exception(
            type(context.error), context.error, context.error._traceback_
        )
    )[-3000:]

    try:
        await context.bot.send_message(
            chat_id=CHAT_ID,
            text=f"⚠️ Bot Error Detected\n\n\n{tb_text}\n",
            parse_mode="Markdown",
        )
    except Exception:
        logger.exception("Failed to deliver error notification to Telegram.")


# ─────────────────────────────────────────────
#  JOB REGISTRATION
# ─────────────────────────────────────────────
def register_jobs(app: Application) -> None:
    jq = app.job_queue
    total = 0

    for day_index, entries in WEEKLY_SCHEDULE.items():
        for (hour, minute, message) in entries:
            jq.run_daily(
                callback=send_reminder,
                time=time(hour=hour, minute=minute, tzinfo=JERUSALEM),
                days=(day_index,),
                data=message,
                name=f"day{day_index}_{hour:02d}{minute:02d}",
            )
            total += 1
            logger.info("Scheduled — day=%d  %02d:%02d", day_index, hour, minute)

    logger.info("Total reminders registered: %d", total)


# ─────────────────────────────────────────────
#  STARTUP / SHUTDOWN
# ─────────────────────────────────────────────
async def on_startup(app: Application) -> None:
    logger.info("Bot is online. Schedule active — Asia/Jerusalem timezone.")

async def on_shutdown(app: Application) -> None:
    logger.info("Bot shutting down gracefully.")


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
def main() -> None:
    app = (
        ApplicationBuilder()
        .token(TOKEN)
        .post_init(on_startup)
        .post_shutdown(on_shutdown)
        .build()
    )

    app.add_error_handler(error_handler)
    register_jobs(app)

    logger.info("Polling started — Ctrl+C to stop.")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
