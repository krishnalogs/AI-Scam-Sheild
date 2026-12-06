# ScamShield Browser Extension

Use the ScamShield extension in Chrome or Edge to check text and links without leaving the page.

## Install

1. Open `chrome://extensions` in Chrome or `edge://extensions` in Microsoft Edge.
2. Turn on **Developer mode**.
3. Select **Load unpacked**.
4. Choose the `extension` folder inside this project.

The extension should appear as a ScamShield icon in the browser toolbar.

## How to use it

Open the popup, enter text, and select **Analyze on ScamShield**. The extension sends the text to the hosted ScamShield API and shows the returned score and findings.

You can also:

- Select text on a page, right-click it, and choose **Check with ScamShield**.
- Right-click a link and choose **Check with ScamShield**.

The extension checks links as text. It does not open them, and it does not read screenshots or files.

## Automatic link scanning

Automatic scanning is turned off by default.

In the popup, enable **Automatic page-link scanning** if you want the content script to examine suspicious-looking links on pages you visit.

When enabled, the extension:

- It checks candidate links on HTTP and HTTPS pages.
- It stops after 12 candidate links on one page.
- It marks a link as suspicious only when the ScamShield result is risky enough.
- The setting can be turned off again from the popup.

## Privacy

Manual checks send the text you enter. Automatic scanning sends candidate link URLs. Both go to:

`https://ai-scam-shield-one.vercel.app/analyze`

Do not enter real OTPs, passwords, PINs, CVVs, payment details, or identity numbers.

The extension stores the most recent result and its setting in browser local storage. Automatic page-link scanning should be enabled only if you accept that suspected links may be sent to the hosted API.

## Use a local API

The browser extension normally uses the hosted API. To use a local server instead:

1. Start ScamShield on `http://127.0.0.1:8000`.
2. Replace the API URL in `background.js` and `popup.js` with `http://127.0.0.1:8000/analyze`.
3. Replace the hosted host permission in `manifest.json` with `http://127.0.0.1:8000/*`.
4. Reload the extension from the browser extensions page.

## Files

- `manifest.json` defines permissions and extension entry points.
- `background.js` sends requests and handles context-menu checks.
- `content.js` handles optional automatic link scanning on pages.
- `popup.html`, `popup.css`, and `popup.js` provide the extension popup.
