# ScamShield browser extension

## Install

1. In Chrome or Edge, open the extensions page and enable Developer mode.
2. Choose **Load unpacked** and select this `extension` folder.
3. Use the toolbar popup to analyze text, or right-click selected text or a link and choose **Check with ScamShield**.

The extension sends submitted text and selected link URLs to the hosted ScamShield API:

`https://ai-scam-shield-one.vercel.app/analyze`

It does not open checked links. The content script runs on HTTP and HTTPS pages and badges links with suspicious URL traits. A maximum of 12 candidate links per page are checked.

The extension stores the latest result locally in the browser. Submitted text is processed by the hosted API, so use the hosted service's privacy notice before entering sensitive information.

## Use with a local API instead

To run checks through a local ScamShield server, change the API URL in `background.js` and `popup.js` to `http://127.0.0.1:8000/analyze`, change the host permission in `manifest.json`, and start the local API first.
