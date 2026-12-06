# ScamShield

ScamShield checks suspicious messages, emails, offers, call scripts, images,
and links. It explains what looks risky and suggests safer next steps.

The hosted app is available here:

[https://ai-scam-shield-one.vercel.app](https://ai-scam-shield-one.vercel.app)

ScamShield is a second opinion, not a final decision. A low score does not mean
that a message is safe.

## How it works

1. The user pastes text or uploads a screenshot.
2. The FastAPI application receives the request.
3. Text rules check the message for pressure, threats, payment requests,
   sensitive information requests, secrecy, and other warning signs.
4. Link checks look for risky domains, shortened URLs, IP addresses, brand
   impersonation, and suspicious endings.
5. The app adds the matched weights and gives a score from 0 to 99.
6. It shows the score, reasons, matching evidence, and safer next steps.

The result bands are:

| Score | Result |
| --- | --- |
| 0-17 | Low-risk |
| 18-41 | Be cautious |
| 42-69 | Likely scam |
| 70-99 | Almost certainly a scam |

ScamShield does not open links or visit the websites it checks.

## What you need

For the normal web app:

- Python 3.11 or newer
- `uv`

Optional tools:

- Ollama for a local AI explanation
- Tesseract for screenshot text
- A Telegram bot token for the Telegram bot
- Claude, Google Safe Browsing, or VirusTotal API keys for those optional features

The normal rule check does not require any API key.

## Run locally on Windows

### 1. Install the project

Open PowerShell in the project folder and run:

```powershell
uv sync
Copy-Item .env.example .env
```

`uv sync` installs the dependencies. `Copy-Item` creates a local settings file.
You do not need an API key for rules-only checking.

### 2. Choose a model mode

Open `.env` and set `LLM_PROVIDER`:

- `LLM_PROVIDER=none` starts rules-only mode. This is the simplest setup.
- `LLM_PROVIDER=ollama` uses a model running on your own computer.
- `LLM_PROVIDER=gemini` uses Google AI Studio and requires a Gemini API key.
- `LLM_PROVIDER=claude` sends the submitted text to Anthropic and requires an
  Anthropic API key.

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

For Google AI Studio, use:

```dotenv
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Gemini sends the submitted text and rule findings to Google. For Anthropic,
Claude can also be used:

```dotenv
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_key_here
CLAUDE_MODEL=claude-3-5-haiku-latest
```

If you do not want to send message text outside your computer, use rules-only
or Ollama mode.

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
| `GEMINI_API_KEY` | Gemini explanations through Google AI Studio | Google AI Studio API key |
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

1. Open `chrome://extensions` or `edge://extensions`.
2. Turn on Developer mode.
3. Choose **Load unpacked**.
4. Select the project's `extension` folder.

The extension uses the hosted API, so no local server is required. You can paste
text in the popup or right-click selected text or a link and choose
**Check with ScamShield**.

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

## Deploy with Vercel

The project uses `app.py` as the FastAPI entry point. It also keeps dependencies
in `pyproject.toml` and `uv.lock`.

1. Push the project to GitHub.
2. Import the repository in Vercel.
3. Keep Python/FastAPI as the detected framework.
4. Add environment variables if a feature needs them.
5. Deploy the project.

For a hosted rules-only app, set:

```dotenv
LLM_PROVIDER=none
ENABLE_REPUTATION=false
ENABLE_RDAP_AGE=false
```

Ollama does not run in the Vercel serverless function unless it is provided by
a reachable external service. Gemini requires `GEMINI_API_KEY` and sends text to
Google AI Studio. Claude requires `ANTHROPIC_API_KEY` and sends text to Anthropic.

The Telegram bot must run separately. It is not started by Vercel.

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

## Optional settings

The `.env` file controls optional features:

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_TIMEOUT_SECONDS=90

ENABLE_REPUTATION=false
ENABLE_RDAP_AGE=false
GOOGLE_SAFE_BROWSING_API_KEY=
VIRUSTOTAL_API_KEY=

TELEGRAM_BOT_TOKEN=
TELEGRAM_USE_LLM=false
```

Use `LLM_PROVIDER=none` for rules only, `ollama` for a local model, `gemini`
for Google AI Studio, or `claude` for Anthropic.

Reputation checks remain off unless `ENABLE_REPUTATION=true`. Google Safe
Browsing and VirusTotal need API keys. RDAP domain-age checks need no API key.

Do not enter OTPs, passwords, PINs, CVVs, payment details, or identity numbers.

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

## Public hosting notice

The hosted API has no authentication. Do not send real OTPs, passwords, PINs,
CVVs, payment details, or identity numbers. Use sample information and treat
every result as a reason to verify independently.
