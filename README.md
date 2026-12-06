# ScamShield

ScamShield helps you review suspicious messages, links, job offers, call scripts, and screenshots. It points out warning signs and shows why they matter. It cannot prove that something is a scam or that it is safe.

You can use the [hosted app](https://ai-scam-shield-one.vercel.app) or run ScamShield on your own computer.

## What the app does

- Checks text and links for patterns commonly found in scams.
- Reads text from screenshots in your browser.
- Shows a score, the warning signs it found, the matching text, and suggested next steps.
- Can add an optional AI explanation. The AI explanation does not change the score.

ScamShield checks links as text. It never opens them or visits the websites.

## How to use it

1. Paste a message, link, email, offer, or call script into the message box.
2. To check a screenshot, upload an image or choose one of the sample images. The recognized text appears in the message box. Read it and correct any OCR mistakes.
3. Choose where the message came from and its language, then click **Analyze**. **Analyze screenshot** reads and checks the selected image in one step.
4. Review the score and the evidence. Verify important claims using an official phone number or website.

The app accepts PNG, JPEG, and WEBP images up to 5 MB. A screenshot does not produce a report just by being selected. You must click an Analyze button.

## How the risk score is calculated

The score is based on warning signs, not on a guess that a message is a certain percent likely to be a scam.

1. Each matching message rule adds its configured weight once. Rules look for things such as urgency, threats, requests for passwords or OTPs, KYC claims, fees, and secrecy.
2. Suspicious URL features add more weight. Examples include shortened links, numeric IP addresses, lookalike domains, many nested subdomains, and links without HTTPS.
3. Some combinations add a bonus. For example, urgency together with a link is treated as more concerning than either sign alone.
4. Optional reputation checks can add findings when enabled. They are off by default.

The total weight is converted to a score from 0 to 99. The conversion makes the score rise as warning signs add up, while keeping it within that range. In code, the conversion is `min(99, round(100 * (1 - exp(-weight / 55))))`. The score is not a probability, and it is not proof of fraud.

| Score | App result |
| --- | --- |
| 0-17 | Low risk |
| 18-41 | Be cautious |
| 42-69 | Likely scam |
| 70-99 | Almost certainly a scam |

A low score does not prove that a message is safe. A legitimate message can contain warning words, and a new scam may not match any known rule.

## Technologies

- **Web page:** HTML, CSS, and JavaScript.
- **API and rule engine:** Python 3.11+, FastAPI, and Pydantic.
- **Scam rules:** JSON files in `data/`; the engine applies them to text and URLs.
- **Screenshot OCR in the web page:** Tesseract.js runs in the browser. The browser downloads the OCR code and language data from public CDNs the first time you use it.
- **Direct image API routes:** Pillow and `pytesseract`, which calls the separate Tesseract program on the server.
- **Optional AI:** Ollama, Gemini, or Claude.
- **Other parts:** a Chrome/Edge extension, a Telegram bot, Docker, and Vercel deployment.

## Prerequisites

To run the web app locally, you need:

- Windows, macOS, or Linux.
- Python 3.11 or newer and `uv`.
- A modern browser. Screenshot OCR needs an internet connection the first time so it can download the OCR code and language data.

You do not need an API key or an AI model for rule-based checks. Ollama, cloud AI keys, reputation-service keys, Docker, and a Telegram bot token are optional. The Docker image includes Tesseract for the direct image API routes.

## Project folders

- `frontend/` contains the web page.
- `backend/` contains the API, rules engine, OCR, AI, and reputation checks.
- `api/` contains the Vercel entry point.
- `data/` contains the rule and trusted-brand data.
- `extension/` contains the Chrome and Edge extension.
- `bot/` contains the Telegram bot.
- `tests/` contains automated tests and sample messages and screenshots.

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

### Optional services

Rule checks need no API keys. Reputation checks are off by default; enabling them can send detected URLs to the selected reputation providers. Keep real API keys in `.env` or your hosting provider's environment settings. Do not put real keys in `.env.example` or commit them to Git.

### Optional: load the browser extension

1. Open `chrome://extensions` or `edge://extensions`.
2. Turn on Developer mode.
3. Choose **Load unpacked**.
4. Select the project's `extension` folder.

The extension uses the hosted API, so no local server is required. You can paste
text in the popup or right-click selected text or a link and choose
**Check with ScamShield**.

### Optional: Telegram bot

The Telegram bot runs separately and accepts text messages, not images. See [bot/README.md](bot/README.md) for setup and testing. Do not send sensitive information to a bot.

For a local rules-only setup, set `LLM_PROVIDER=none` in `.env`. The local API listens on your computer by default. Do not expose it publicly without adding appropriate security controls.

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

## Privacy and limits

- Screenshot OCR runs in your browser. The image is not sent to the API; the extracted text is sent when you click **Analyze**. The browser downloads the OCR code and language data from public CDNs.
- When you use the hosted app, the text is sent to the hosted ScamShield API, even in rules-only mode. Rules-only means no AI model is used; it does not mean the hosted check runs on your computer.
- When you run ScamShield locally with `LLM_PROVIDER=none`, text is checked on your computer. Ollama also runs locally when configured and running.
- Gemini and Claude send the submitted text and findings to their providers. Optional reputation checks send detected URLs to the selected services.
- The hosted API is public and does not require authentication. Do not enter real OTPs, passwords, PINs, CVVs, bank details, payment information, or identity numbers.
- Scam messages change over time. Rules can miss a scam or flag a legitimate message. Treat the result as a reason to verify, not a final decision.
