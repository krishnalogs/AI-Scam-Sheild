# ScamShield

ScamShield is a local web app for checking suspicious messages, emails, offers,
call scripts, and links. Paste in the content (or upload a screenshot) and it
shows the warning signs it found, the text that triggered them, and what you
can do next.

It is a second opinion, not a guarantee. A low score does not mean a message is
safe, and ScamShield cannot verify who sent it.

## What happens when you check something

The rule engine looks for patterns such as urgent demands, threats, requests
for passwords or OTPs, unusual payment instructions, and pressure to install
an app. It also checks links for things like IP-address hosts, lookalike brand
names, URL shorteners, and suspicious domain endings. The patterns and trusted
domains are kept in `data/patterns.json` and `data/brands.json`.

The app adds up the matching rule weights and calculates a score from 0 to 99.
Each finding includes the reason it matters and the exact text or URL that
matched. The score bands are:

| Score | Verdict |
| --- | --- |
| 0–17 | Low-risk |
| 18–41 | Be cautious |
| 42–69 | Likely scam |
| 70–99 | Almost certainly a scam |

When enabled, Ollama or Claude can provide an additional explanation. The
model does not set the score or replace the rule evidence. Links are examined
as text; ScamShield does not open them.

```text
Browser ──> FastAPI ──> local rules and URL checks
   │                         │
   └── browser extension     ├── Ollama (optional)
                             ├── Tesseract OCR (screenshots)
                             └── reputation APIs (optional, external)

Telegram bot ──> same analysis engine
```

## Requirements

For the regular local setup:

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- Ollama is optional; install it if you want local AI explanations.
- Tesseract OCR is optional for screenshot checks. Install the language data
  you need (`eng`, `hin`, or `kan`).

The core checker does not need Azure, a database, or a cloud service. Ollama
needs to download its model once; after that, inference runs locally.

## Start the app

From the project directory in PowerShell:

```powershell
uv sync
Copy-Item .env.example .env
```

If you want Ollama explanations, install and start Ollama, then download the
default model:

```powershell
ollama pull qwen3:4b
```

Start the app:

```powershell
uv run uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Paste the message or URL,
choose its source and language, and select **Analyze**. To check a screenshot,
choose a PNG, JPEG, or WEBP file and select **Analyze screenshot**. The built-in
samples are handy for a quick try.

If Ollama is not running, the rule check still works. To turn off model calls
entirely, set `LLM_PROVIDER=none` in `.env`. The API listens only on your own
machine by default; don't expose it publicly without adding appropriate
security controls.

## Run it with Docker

Docker Desktop or another Docker-compatible engine is needed. From the project
directory:

```powershell
docker build -t scamshield .
docker run --rm -p 127.0.0.1:8000:8000 scamshield
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The image includes
Tesseract and its English, Hindi, and Kannada language data, runs as a
non-root user, and defaults to rules only. Ollama is restricted to loopback
addresses, so the container cannot use Ollama running on your host; use the
regular `uv` setup for that.

## Model and reputation settings

The `.env` file controls the optional model:

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_TIMEOUT_SECONDS=90
```

Set `LLM_PROVIDER` to `none`, `ollama`, or `claude`. Claude requires
`ANTHROPIC_API_KEY`. Claude sends submitted message text to Anthropic.

Reputation checks are off by default. To enable them, set
`ENABLE_REPUTATION=true` and add a Google Safe Browsing or VirusTotal API key.
`ENABLE_RDAP_AGE=true` also checks registration age using RDAP. When enabled,
the URL is sent to the configured provider; results are cached in memory for
one hour. Reputation data can be incomplete or wrong.

Don't paste real OTPs, passwords, PINs, CVVs, or full payment or identity
numbers. The API doesn't save submitted messages or log their contents.
Messages sent to the optional Telegram bot are handled by Telegram. The bot
uses rules by default; setting `TELEGRAM_USE_LLM=true` enables the configured
model provider.

## Screenshots

Screenshot text is read locally with Tesseract. Install Tesseract and the
language packs on your machine before using image analysis. Hinglish currently
uses the English OCR model. Images over 5 MB, unsupported image formats, or
screenshots with no readable text are rejected.

## API

The API is available at `/analyze`, `/analyze-image`, and `/health`. For
example, from PowerShell:

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d '{"text":"Urgent: verify your account at https://example.com/login","source":"sms","lang":"en","use_llm":false}'
```

`source` can be `sms`, `email`, `whatsapp`, `web`, `call`, `telegram`, or
`screenshot`. `lang` can be `en`, `hi`, `kn`, or `hinglish`. Text is limited to
15,000 characters. The response includes the score, verdict, findings,
evidence, URL flags, highlighted text ranges, advice, and optional model result.

## Browser extension

Start the local API, then load the `extension` folder as an unpacked extension
from Chrome or Edge's extensions page (turn on Developer mode first). The
popup checks pasted content. You can also right-click selected text or a link
and choose **Check with ScamShield**. On a page, the extension checks up to 12
links that have suspicious URL traits and marks risky ones. It sends checks to
the local API and does not open the links. The extension needs permission to
inspect links on web pages; see `extension/README.md`.

## Telegram bot

The bot is optional and requires a Telegram bot token. Add
`TELEGRAM_BOT_TOKEN` to `.env`, then run:

```powershell
uv run python -m bot.telegram_bot
```

Forward or send a text message to the bot to get its score, up to three
findings, and advice. Telegram processes anything you send to the bot, so don't
send secrets or account credentials.

## Tests and examples

Install the development dependencies and run the test suite:

```powershell
uv sync --group dev
uv run --group dev python -m pytest
uv run --group dev python -m tests.evaluate
```

The evaluator uses 24 labeled examples (12 scam, 12 legitimate) and prints a
confusion matrix, precision, and recall. This small sample is for checking
changes, not a measure of real-world accuracy.

## Limitations

- Scam messages change, and the rules can miss new tricks or flag legitimate
  wording. Always check the evidence and verify important requests through
  contact details you find independently.
- A suspicious URL signal does not prove a site is malicious. ScamShield does
  not follow redirects or check whether a real account has been compromised.
- Model output and reputation results can be wrong. Treat them as supporting
  information, not verified facts.
- In India, report financial cyber fraud at **1930** or
  [cybercrime.gov.in](https://cybercrime.gov.in/). SMS spam can be reported to
  **1909** where applicable.

## Demo and next steps

For a short demo, start Ollama and ScamShield, analyze the KYC sample, then
compare it with the legitimate delivery sample. Point out the matching phrases,
URL checks, and advice. Set `LLM_PROVIDER=none` to show the rules-only path.

**Pitch:** ScamShield shows the specific words and link signals behind its
warnings, so people can judge the evidence instead of trusting an unexplained
AI score. Its local rules, OCR, and Ollama option keep the normal workflow on
the user's machine; any external provider is an explicit choice.

Possible future work includes email add-ons, mobile share-sheet support, and an
embeddable SDK. Hosting on Render or Railway, or exposing a temporary demo
tunnel, is not configured. For a hosted demo, use `LLM_PROVIDER=none` and a
start command that binds Uvicorn to `0.0.0.0` and the platform's `PORT`. For
example:

```sh
uv run uvicorn backend.app:app --host 0.0.0.0 --port "${PORT:-8000}"
```

A temporary ngrok or Cloudflare Tunnel can forward to the local port, but it
makes your API reachable from outside your machine. Use synthetic examples,
keep the URL private, and stop the tunnel after the demo. This API has no
authentication, so don't leave it publicly exposed.
