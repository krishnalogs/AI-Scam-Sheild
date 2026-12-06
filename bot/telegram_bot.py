import asyncio
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from backend.app import assess_message

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
MAX_MESSAGE_LENGTH = 15_000


async def start(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "Forward or send a suspicious message for a local rule-based check. "
            "Do not send OTPs, passwords, PINs, CVVs, or full identity details. "
            "Telegram processes messages sent to this bot."
        )


async def analyze_message(update: Update, _context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message or not message.text:
        return
    text = message.text.strip()
    if not text:
        await message.reply_text("Send text to analyze.")
        return
    if len(text) > MAX_MESSAGE_LENGTH:
        await message.reply_text("That message is too long to analyze (15,000 characters maximum).")
        return

    use_llm = os.getenv("TELEGRAM_USE_LLM", "false").lower() in {"1", "true", "yes"}
    result = await asyncio.to_thread(assess_message, text, "telegram", "en", use_llm)
    top_reasons = result["findings"][:3]
    lines = [
        f"ScamShield score: {result['score']}/99 — {result['verdict']}",
        "",
        "Why it may be risky:",
    ]
    if top_reasons:
        lines.extend(f"• {finding['title']}: {finding['why']} Evidence: “{finding['evidence']}”" for finding in top_reasons)
    else:
        lines.append("No strong configured warning signs were detected.")
    lines.extend(["", "Safer next steps:"])
    lines.extend(f"• {item}" for item in result["advice"]["do"][:2])
    lines.extend(["", "A low score is not proof that a message is safe."])
    await message.reply_text("\n".join(lines))


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or token.lower() in {"your_token_here", "your_bot_token_here"}:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in the root .env file before starting the bot.")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, analyze_message))
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
