# ScamShield Telegram Bot

This guide explains how to create and run the ScamShield Telegram bot on Windows.

The bot reads text messages and checks them with ScamShield's local rule engine. It cannot currently read images or files.

## What you need

Before starting, install:

- Python 3.11 or newer
- `uv`
- A Telegram account
- Internet access

The project packages must also be installed. From the project root:

```powershell
uv sync
```

These features are optional:

- Ollama can provide a local AI explanation.
- Gemini or Claude can provide a cloud AI explanation.
- The Telegram bot does not need a separate API server.

The normal scam-rule check does not need an API key or Ollama.

## 1. Create a bot with BotFather

1. Open Telegram and search for **BotFather**.
2. Start a chat with BotFather.
3. Send `/newbot`.
4. Enter a display name for the bot.
5. Enter a unique username ending in `bot`, for example `ScamShieldExampleBot`.
6. BotFather will create the bot and give you a token.

A Telegram bot token looks similar to this:

```text
1234567890:ABCDEFGHIJKLMNOPQRSTUVWXYZ
```

Keep the token private. Anyone with this token can control the bot.

Do not commit the token to GitHub or share it in screenshots, issues, or chat.

## 2. Create the environment file

From the project root, run:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder with the token:

```dotenv
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_USE_LLM=false
```

Until a real token replaces `your_token_here`, the Telegram bot remains disabled and will show a setup message if started. These settings do not affect the web app or API.

Keep `TELEGRAM_USE_LLM=false` for a rules-only bot. This setting does not require Ollama or a cloud API key.

The bot loads settings from the root `.env` file. A `TELEGRAM_BOT_TOKEN` value in `.env.local` is not used by `bot/telegram_bot.py`.

## 3. Start the bot

Open PowerShell in the project root and run:

```powershell
uv run python -m bot.telegram_bot
```

If setup is correct, the terminal stays open and waits for Telegram messages.

Keep this terminal running while using the bot. Press `Ctrl+C` to stop it.

## 4. Test the bot

1. Open Telegram.
2. Find the bot using the username created in BotFather.
3. Send `/start`.
4. Send test text such as:

```text
Your account is blocked. Send your OTP now and pay a fee to https://example.com/verify.
```

The bot should reply with:

- a score from 0 to 99;
- a scam-risk verdict;
- the main warning signs;
- safer next steps; and
- a reminder that a low score is not proof of safety.

Do not send real OTPs, passwords, PINs, CVVs, bank details, payment details, or identity numbers.

## Optional: use Ollama

Rules-only mode is the simplest setup. For a local AI explanation, install Ollama, start it, and prepare a model:

```powershell
ollama pull qwen3:4b
```

Set these values in `.env`:

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_TIMEOUT_SECONDS=90
TELEGRAM_USE_LLM=true
```

Keep Ollama running before starting the Telegram bot.

The bot will still use rule findings even if Ollama is unavailable.

## Optional: use Gemini or Claude

For Gemini:

```dotenv
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-2.5-flash
TELEGRAM_USE_LLM=true
```

For Claude:

```dotenv
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_anthropic_api_key
CLAUDE_MODEL=claude-3-5-haiku-latest
TELEGRAM_USE_LLM=true
```

Gemini and Claude send the submitted text and rule findings to their providers. Use rules-only or Ollama mode if you do not want to send message text outside your computer.

## Common problems

### `Set TELEGRAM_BOT_TOKEN in the root .env file`

This means the bot did not find a token.

Check that:

- the file is named `.env`, not `.env.example` or `.env.local`;
- the file is in the project root, beside `pyproject.toml`;
- the line is `TELEGRAM_BOT_TOKEN=...`;
- there are no quote marks around the token; and
- the token has no extra spaces.

### `Unauthorized` or `InvalidToken`

Copy a new or existing token from BotFather into `.env`. Restart the bot after changing `.env`.

Do not place the token in a Telegram chat or in source code.

### `Conflict: terminated by other getUpdates request`

Only one running copy should poll the same bot token. Stop the other terminal, application, or hosting process using that token, then start this bot again.

### `Local Ollama is unavailable`

The rule check may still work. Start Ollama or set:

```dotenv
TELEGRAM_USE_LLM=false
```

### The bot does not reply

Check that:

- the bot process is still running;
- the message is text, not a photo or file;
- the message has 15,000 characters or fewer;
- the bot was found by its username, not only by the display name; and
- the terminal shows no authentication or network error.

## Privacy and limits

Telegram processes messages sent to Telegram bots. Do not send private or sensitive information to a test bot.

The bot accepts text only. It currently does not support image OCR.

The result is a warning signal, not a final judgment. Scam attempts change over time, and legitimate messages can also contain warning words.
