# ScamShield

ScamShield checks messages, links, job offers, call scripts, and screenshots for common scam warning signs. It shows a risk score and explains which parts of the message raised concern.

You can try the online app at [ai-scam-shield-one.vercel.app](https://ai-scam-shield-one.vercel.app), or run it on your own computer.

ScamShield is a guide, not a guarantee. A low score does not prove that a message is safe.

## How a check works

For text, ScamShield checks the words and any links against local rules. It does not open links. An optional AI model can give a second opinion.

For screenshots, the web page reads text in your browser and puts it in the message box. You can correct it before checking. Choosing an image does not create a report; click **Analyze** when the text is ready. **Analyze screenshot** reads and checks the image in one step.

The score bands are:

| Score | Meaning |
| --- | --- |
| 0-17 | Low risk |
| 18-41 | Be cautious |
| 42-69 | Likely scam |
| 70-99 | Almost certainly a scam |

ScamShield does not open links or visit websites.

## Project folders

- `frontend/` contains the web page shown in the browser.
- `backend/` contains the API, scam rules, OCR, LLM, and reputation checks.
- `api/` contains the entry point used when deploying to Vercel.
- `extension/` contains the Chrome and Edge browser extension.
- `bot/` contains the Telegram bot.
- `tests/` contains automated tests and test files.
- `tests/test_samples/` contains text examples and sample screenshots.
- `data/` contains data used by the application.

## What you need

For the normal web app:

- Python 3.11 or newer
- `uv`

Optional tools:

- Ollama for a local AI explanation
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

### Screenshot OCR

The web page uses Tesseract.js in your browser. You do not need to install the Tesseract program to use screenshot checks in the web page. The first time you choose a screenshot, the browser downloads the OCR code and language data from public CDNs. The image stays in your browser; only its extracted text is sent to the ScamShield API when you click **Analyze**.

The direct `/extract-image` and `/analyze-image` API routes still use the Tesseract program on the server. They need Tesseract and the selected language data installed wherever the API runs. The Docker image includes these components.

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

See [bot/README.md](bot/README.md) for BotFather setup, token configuration, Ollama options, testing, and troubleshooting.

The root `.env` file may contain safe Telegram placeholders:

```dotenv
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_USE_LLM=false
```

These placeholders do not affect the web app or API. Replace `your_token_here` with a real BotFather token only when you are ready to use the Telegram bot.

If needed, add or update a bot token in `.env`:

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

On the web page, paste your own message or URL, choose where it came from and
select **Analyze**. The category buttons are prompts only. They highlight a type
of issue and leave the text box empty for you to describe.

To check a screenshot, choose a test image or upload a PNG, JPEG, or WEBP file. ScamShield reads the text into the message box. Check or correct it, then select **Analyze**. You can instead select **Analyze screenshot** to get a report directly. OCR can mistake small or blurry text, so check the extracted text before relying on the result.

If Ollama is not running, the rule check still works. To turn off model calls
entirely, set `LLM_PROVIDER=none` in `.env`. The API listens only on your own
machine by default; do not expose it publicly without adding appropriate
security controls.

## Deploy with Vercel

The project uses `app.py` as the FastAPI entry point. Dependencies are listed in
`pyproject.toml` and locked in `uv.lock`.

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

The web page performs screenshot OCR in the browser, so it does not need a
Tesseract program installed on Vercel. The browser needs internet access to
download the OCR code and language data. Direct calls to `/extract-image` or
`/analyze-image` still need Tesseract installed on the server.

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

## Screenshot checks

The app accepts PNG, JPEG, and WEBP images up to 5 MB. The web page reads the image in your browser; it does not send the image to the API. When you select **Analyze**, the extracted text is sent to the API for checking. The OCR engine and language data are downloaded from public CDNs the first time you use the feature.

For quick tests, use the built-in screenshot selector. The files are stored in [tests/test_samples](tests/test_samples):

- `bank_phish.jpg`
- `sms_sample.png`
- `whatsapp_sample.jpg`
- `parcel_free.jpg`
- `fake job.jpg`

You can also choose an image from your computer. The extracted text appears in the message box, where you can edit it. Selecting or replacing an image does not create a report; click **Analyze** when you are ready.

## API

The API provides `/analyze` for text, `/extract-image` to read screenshot text
without checking it, `/analyze-image` to read and check a screenshot in one
request, and `/health` to check that the server is running. The two image API
routes run Tesseract on the server and require it to be installed there. The web
page instead uses browser OCR and sends only the extracted text to `/analyze`.
For example, from PowerShell:

```powershell
curl.exe -X POST http://127.0.0.1:8000/analyze `
  -H "Content-Type: application/json" `
  -d '{"text":"Urgent: verify your account at https://example.com/login","source":"sms","lang":"en","use_llm":false}'
```

`source` can be `sms`, `email`, `whatsapp`, `web`, `call`, `telegram`, or
`screenshot`. `lang` can be `en`, `hi`, `kn`, or `hinglish`. Text is limited to
15,000 characters. The response includes the score, verdict, findings,
evidence, URL flags, highlighted text ranges, advice, and optional model result.

## Run the tests

Install the development tools:

```powershell
uv sync --group dev
```

Run every automated test:

```powershell
uv run --group dev python -m pytest
```

Run the simple text evaluation:

```powershell
uv run --group dev python -m tests.evaluate
```

The evaluation uses 24 example messages in [tests/test_samples/examples.json](tests/test_samples/examples.json): 12 scam examples and 12 legitimate examples. It prints precision and recall so you can see whether a code change caused the result to improve or worsen.

These examples are made for testing. They are not enough to prove that the app works accurately in every real situation.

## Important limits

- Scam messages change often, so the app may miss a new type of scam or mark a real message as suspicious.
- A risky-looking link is not proof that the link is harmful.
- AI explanations and reputation checks can make mistakes.
- Use the result as a reason to verify the request yourself through an official phone number or website.

In India, report financial cyber fraud to **1930** or [cybercrime.gov.in](https://cybercrime.gov.in/). You can report SMS spam to **1909** where the service is available.

## Privacy warning

The hosted API is public and does not require authentication. Do not enter real OTPs, passwords, PINs, CVVs, bank details, payment information, or identity numbers.

Gemini and Claude send the submitted text to their providers. Rules-only mode and Ollama keep the normal text check on your own computer. Ollama still requires the app and model to be running locally.
