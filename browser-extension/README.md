# TruthLens for Chrome

Checks the page you're reading, or text you select, with your own TruthLens server. It never checks a page by itself.

1. Start the server (see the [main README](../README.md)).
2. Open `chrome://extensions`, turn on **Developer mode**, choose **Load unpacked** and pick this folder.
3. Open a story and press the TruthLens button, then **Check this page**. Or select some text, right-click it, and choose **Check this text with TruthLens**.

The server address is `http://localhost:8000`. If yours is on the internet, change it under **Server**, for example to `https://example.com/api`. It has to use `https`.
