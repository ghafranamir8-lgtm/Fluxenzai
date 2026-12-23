1. pip install -r requirements.txt
2. Rename .env.example to .env and add your key (console.groq.com). For Gemini use GEMINI_API_KEY=... instead.
3. python ingest.py (first time and after editing PDFs), then python app.py  ->  open http://localhost:5000
Online: use a Python host; build: pip install -r requirements.txt && python ingest.py ; start: gunicorn app:app. Never upload .env publicly.
