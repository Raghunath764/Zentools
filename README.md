# ZenTools

Free online tools for PDFs, images, code, text and everyday calculations, built with Python and Flask.

## Tools

| Category | Tools |
|---|---|
| PDF | JPG to PDF, PDF to JPG, PDF to Word, Word to PDF, Merge, Split, Delete pages, Rotate, Protect, Unlock, Read and edit metadata |
| Image | Resize, Compress, Invert colors, Black and white, JPG to PNG, PNG to JPG, WEBP to JPG, Image to Base64, Base64 to image |
| Web | JSON formatter, JSON minify, JSON to XML, HTML beautify, CSS beautify, CSS minify, QR code generator |
| Text | Password generator, Character counter, Number to words, Uppercase, Lowercase, Remove duplicate lines |
| Social and conversion | YouTube tag finder, YouTube thumbnail grabber, Currency converter, Unit converter |
| Calculators | SIP, BMI, Gratuity (India), Loan EMI, Home loan EMI |

Calculator results are estimates, not financial or medical advice.

## Requirements

- Python 3.9
- Microsoft Word, for the Word to PDF tool
- A [YouTube Data API v3](https://developers.google.com/youtube/v3/getting-started) key, for the YouTube tools
- An [ExchangeRate-API](https://www.exchangerate-api.com/) key, for the currency converter

## Setup (Windows)

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
py -3.9 -m venv myenv
myenv\Scripts\activate
pip install -r requirements.txt
```

In `app.py`, set `app.secret_key`, `YOUTUBE_API_KEY` and `exchangerate_API_KEY` to your own values. Do not commit real keys.

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

`python app.py` starts Flask in debug mode, which is for local development only. For a live site, use a production server such as `waitress`:

```bash
waitress-serve --port=8000 app:app
```

## Project structure

```
app.py              Routes and tool logic
requirements.txt    Python packages
templates/          Page templates
static/css/         Stylesheet
static/images/      Logo and tool icons
```

The upload limit is 50 MB per request.
