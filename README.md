# Groq PDF RAG Chatbot — VS Code on Windows

## Security
The API key shared in chat must be revoked. Create a new Groq key. Never paste a key into PowerShell, app.py, screenshots, or chat.

## 1. Open the project
Extract this ZIP and open the `groq_rag_chatbot_corrected` folder in VS Code.
Choose Terminal > New Terminal.

## 2. Check Python 3.12
```powershell
py -3.12 --version
```
If unavailable, install Python 3.12 and restart VS Code.

## 3. Create and activate the virtual environment
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If activation is blocked:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 4. Install dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 5. Configure the API key
Copy `.env.example` to a file named `.env` in this same folder as `app.py`.
Edit `.env` and set:
```env
GROQ_API_KEY=YOUR_NEW_GROQ_KEY
GROQ_MODEL=openai/gpt-oss-20b
```
Save with Ctrl+S. Do not include quotes.

## 6. Run
```powershell
python -m streamlit run app.py
```
Open the URL Streamlit prints, normally http://localhost:8501.
Upload a PDF, click Process PDFs, then ask a question.

## Notes
- Stop the app with Ctrl+C in the terminal.
- Scanned/image-only PDFs need OCR before text can be extracted.
- If the API request fails, verify the new key and model availability.
- Python source syntax was checked here; package installation, model download, and live Groq access must be tested on your PC.
