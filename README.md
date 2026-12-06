# ScamShield

ScamShield is a local web app for checking suspicious messages, emails, offers,
call scripts, and links. Paste in the content (or upload a screenshot) and it
shows the warning signs it found, the text that triggered them, and what you
can do next.

It is a second opinion, not a guarantee. A low score does not mean a message is
safe, and ScamShield cannot verify who sent it.

## How ScamShield works, end to end

ScamShield is an evidence-based checker. It looks for warning signs in text and
links, adds those signs together, and shows you why it reached a result.

1. You paste a message, offer, email, or call script into the web page. You can
   also upload a screenshot or use the browser extension or Telegram bot.
2. The browser or extension sends the content to the local FastAPI service.
3. If the input is a screenshot, Tesseract OCR reads the text on it.
4. The rule engine compares the text with the patterns in `data/patterns.json`.
   It looks for things such as urgency, threats, requests for passwords or
   OTPs, upfront fees, secrecy, and pressure to download an app.
5. The engine extracts links and checks each one for signs of risk. It may flag
   an IP address, shortened link, lookalike brand name, punycode domain,
   suspicious domain ending, or misleading URL. Trusted brand domains are kept
   in `data/brands.json`.
6. Every match has a weight. ScamShield adds the weights, applies any relevant
   combination boosts, and turns the total into a score from 0 to 99.
7. The app displays the score, a verdict, the exact matching text or URL,
   explains why each finding matters, and suggests safer next steps.

The score ranges are:

| Score | Verdict |
| --- | --- |
| 0–17 | Low-risk |
| 18–41 | Be cautious |
| 42–69 | Likely scam |
| 70–99 | Almost certainly a scam |

A model such as Ollama or Claude can add a plain-language explanation when
enabled. The model does not calculate the score or change the rule findings.
Reputation services such as Google Safe Browsing or VirusTotal are optional and
only run for links when they are configured.

The complete flow is:

```text
Web page, browser extension, or Telegram bot
                    |
                    v
               FastAPI service
                    |
        +-----------+------------+
        |                        |
        v                        v
  Text rules and            Screenshot OCR
  URL checks                       |
        |                        |
        +-----------+------------+
                    |
                    v
         Score, findings, and advice
                    |
                    v
       Optional model or reputation check
```

ScamShield does not open links or visit websites while checking them.

## Requirements

For the regular local setup:

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- Ollama is optional; install it if you want local AI explanations.
- Tesseract OCR is optional for screenshot checks. Install the language data
  you need (`eng`, `hin`, or `kan`).

The core checker does not need Azure, a database, or a cloud service. Ollama
needs to download its model once; after that, inference runs locally.

## Start ScamShield in Windows

Use this path when you want to run ScamShield from the project folder.

### 1. Prepare the project

Open PowerShell in the project directory and run:

```powershell
uv sync
Copy-Item .env.example .env
```

The first command installs the Python dependencies. The second command creates
your local `.env` file from the example. The project can be used without API
keys.

### 2. Choose the analysis mode

Open `.env` and set `LLM_PROVIDER`:

- `LLM_PROVIDER=none` starts rules-only mode. This is the simplest setup.
- `LLM_PROVIDER=ollama` uses a model running on your own computer.
- `LLM_PROVIDER=claude` sends the submitted text to Anthropic and requires an
  API key.

For rules-only mode, change these lines:

```dotenv
LLM_PROVIDER=none
```

For Ollama, install Ollama, keep it running, and run:

```powershell
ollama pull qwen3:4b
```

Then use:

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_TIMEOUT_SECONDS=90
```

For Claude, use:

```dotenv
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_key_here
CLAUDE_MODEL=claude-3-5-haiku-latest
```

Claude sends the submitted message text to Anthropic. If you do not want to
send message text outside your computer, use rules-only or Ollama mode.

### 3. Start the API and web page

Run:

```powershell
uv run uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Keep this terminal open. Then open:

[http://127.0.0.1:8000](http://127.0.0.1:8000)

Check that the service is running:

```powershell
curl.exe http://127.0.0.1:8000/health
```

You should receive a JSON response containing `"status":"ok"`.

### 4. Try an analysis

In another PowerShell terminal, run:

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d '{"text":"Urgent: verify your account at https://example.com/login","source":"sms","lang":"en","use_llm":false}'
```

The response includes the score, verdict, findings, highlighted ranges, URL
flags, and advice.

### API keys and optional settings

| Setting | Needed for | Required? |
| --- | --- | --- |
| `LLM_PROVIDER=none` | Local rule checks without AI | No API key |
| `LLM_PROVIDER=ollama` | Local AI explanation | Ollama running locally; no API key |
| `ANTHROPIC_API_KEY` | Claude explanations | Anthropic API key |
| `TELEGRAM_BOT_TOKEN` | Telegram bot | Telegram bot token |
| `GOOGLE_SAFE_BROWSING_API_KEY` | Google URL reputation checks | Google API key |
| `VIRUSTOTAL_API_KEY` | VirusTotal URL reputation checks | VirusTotal API key |
| `ENABLE_REPUTATION=true` | Turns reputation checks on | No key by itself; providers still need keys |
| `ENABLE_RDAP_AGE=true` | Checks whether a domain is recently registered | No API key |

Reputation checks are off by default. A key is not needed for the normal rule
checker. Do not put real secrets or production credentials into `.env.example`;
keep real values only in `.env`, and never share the file publicly.

### Optional: load the browser extension

1. Start the FastAPI service.
2. Open `chrome://extensions` or Edge's `edge://extensions` page.
3. Turn on Developer mode.
4. Choose **Load unpacked**.
5. Select the project's `extension` folder.
6. Use the popup or right-click selected text or a link and choose
   **Check with ScamShield**.

The extension sends checks to `http://127.0.0.1:8000` and requires the local API
to remain running.

### Optional: start the Telegram bot

Add a bot token to `.env`:

```dotenv
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_USE_LLM=false
```

Start the bot:

```powershell
uv run python -m bot.telegram_bot
```

Keep the terminal running while using the bot. Telegram processes the messages
sent to the bot, so do not send passwords, OTPs, PINs, or identity numbers.

If you want Ollama explanations through Telegram, set
`TELEGRAM_USE_LLM=true`, keep Ollama running, and use `LLM_PROVIDER=ollama`.

On the web page, paste the message or URL, choose its source and language, and
select **Analyze**. To check a screenshot, choose a PNG, JPEG, or WEBP file and
select **Analyze screenshot**. The built-in samples are handy for a quick try.

If Ollama is not running, the rule check still works. To turn off model calls
entirely, set `LLM_PROVIDER=none` in `.env`. The API listens only on your own
machine by default; do not expose it publicly without adding appropriate
security controls.

## Run it on Vercel

This project includes a Vercel FastAPI entry point at `api/index.py` and routing
configuration in `vercel.json`. Push these files with the rest of the project.

In Vercel:

1. Import the repository.
2. Leave the framework preset as FastAPI or Other. Vercel should detect
   `api/index.py` as the Python entry point.
3. Add environment variables in **Project Settings > Environment Variables**.
4. Deploy the project.
5. Open `/health` on the deployed URL. It should return `{"status":"ok"}`.

Recommended environment settings for a hosted rules-only demo:

```dotenv
LLM_PROVIDER=none
ENABLE_REPUTATION=false
ENABLE_RDAP_AGE=false
CORS_ORIGINS=https://your-project.vercel.app
```

Do not use Ollama on Vercel unless you provide a reachable Ollama service.
A normal Ollama installation on your local computer is not available inside the
Vercel serverless function. Claude can be configured with `ANTHROPIC_API_KEY`,
but that sends submitted text to Anthropic.

For URL reputation checks on Vercel, enable the feature and add only the keys
you use:

```dotenv
ENABLE_REPUTATION=true
GOOGLE_SAFE_BROWSING_API_KEY=your_key_here
VIRUSTOTAL_API_KEY=your_key_here
ENABLE_RDAP_AGE=true
```

Vercel serverless instances do not include the complete Tesseract setup used by
the Docker image. Screenshot analysis may be unavailable unless OCR is installed
and configured in the deployment environment. Text analysis and the web interface
remain usable.

The Telegram bot is not started by Vercel. It uses polling and must run as a
separate process on a computer or server.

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
