# AI Document Assistant

A Flask + Groq AI web application that generates structured documents from prompts, previews them in the browser, and exports them as formatted A4 Word (`.docx`) files. Designed for deployment on **Google App Engine (Python 3.12)**.

## Project Structure

```text
ai-doc-assistant/
├── app.yaml           # Google App Engine configuration
├── requirements.txt   # Python dependencies
├── main.py            # Flask application (routes + Groq + DOCX)
├── .gcloudignore      # Files excluded from GAE deployment
├── README.md          # Project instructions
├── templates/
│   └── index.html     # Frontend HTML
└── static/
    ├── style.css      # Styles
    └── app.js         # Frontend logic
```

## Local Setup

1. Navigate to the project folder:
   ```bash
   cd ai-doc-assistant
   ```
2. Create and activate a virtual environment:
   - Windows (PowerShell):
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - Mac/Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
3. Install dependencies:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. Run the development server:
   ```bash
   python main.py
   ```
5. Open `http://localhost:8080` in your browser, paste your Groq API key (`gsk_...`), enter a prompt, and generate/download your document.

## Deploy to Google App Engine

```bash
gcloud init
gcloud app deploy
gcloud app browse
```
