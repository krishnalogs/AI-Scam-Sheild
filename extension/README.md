# ScamShield browser extension

## Install for local testing

1. Start the ScamShield API on `127.0.0.1:8000`.
2. In Chrome or Edge, open the extensions page and enable Developer mode.
3. Choose **Load unpacked** and select this `extension` folder.
4. Use the toolbar popup to analyze text, or right-click selected text/a link and choose **Check with ScamShield**.

The extension sends submitted text and selected link URLs to the local API. It does not open checked links. Its content script runs on HTTP and HTTPS pages to badge links with suspicious URL traits; a maximum of 12 candidate links per page are checked through the local API. Browser extension permissions allow the content script to inspect page links. No analysis history is sent to a remote service by the extension itself.

The API uses Ollama by default when configured. Set `LLM_PROVIDER=none` to keep model analysis off.
