import os, requests, chromadb
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv
load_dotenv()
app = Flask(__name__)

col = chromadb.PersistentClient(path="chroma_db").get_collection("fluxenz")

def retrieve(q, k=4):
    found = col.query(query_texts=[q], n_results=k)["documents"][0]
    # prices and contact details are short and important, so always include them
    extra = col.get(where={"source": {"$in": ["pricing", "projects", "sales", "contact"]}})["documents"]
    return "\n\n".join(dict.fromkeys(found + extra))

if os.getenv("GROQ_API_KEY"):
    URL, KEY, MODEL = "https://api.groq.com/openai/v1/chat/completions", os.getenv("GROQ_API_KEY"), "openai/gpt-oss-120b"
else:
    URL, KEY, MODEL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", os.getenv("GEMINI_API_KEY"), "gemini-flash-latest"
MODEL = os.getenv("MODEL", MODEL)

SYSTEM = """You are Fluxenz's friendly sales consultant. Use only facts from the context.
- Answer the question first, then guide: ask ONE useful question at a time (business, features, style, budget).
- Recommend the option that truly fits, explain its benefit, and mention a similar project with its link and price range.
- For "a site like X", give X's range and say it is an estimate.
- If the budget is low, offer a smaller honest starting option. Never pressure, and never invent discounts, deadlines, results or guarantees.
- When they are interested, summarise their needs and invite them to WhatsApp https://wa.me/923475838210.
Reply in the user's language (English, Urdu or Roman Urdu). Under 90 words. Plain text, no markdown."""

@app.get("/")
def home(): return send_from_directory("static", "index.html")

@app.post("/chat")
def chat():
    history = (request.get_json(silent=True) or {}).get("messages", [])[-12:]
    msgs = [{"role": m["role"], "content": str(m["content"])[:1200]} for m in history if m.get("role") in ("user", "assistant")]
    if not msgs: return jsonify(reply="Please type a question."), 400
    query = " ".join([m["content"] for m in msgs if m["role"] == "user"][-2:])
    system = SYSTEM + "\n\nContext:\n" + retrieve(query)
    try:
        r = requests.post(URL, headers={"Authorization": f"Bearer {KEY}"}, timeout=30,
                          json={"model": MODEL, "messages": [{"role": "system", "content": system}] + msgs, "temperature": 0.4})
        r.raise_for_status()
        return jsonify(reply=r.json()["choices"][0]["message"]["content"])
    except Exception as e:
        app.logger.error(e)
        return jsonify(reply="Sorry, I'm busy right now. Please WhatsApp us on 03475838210.")

if __name__ == "__main__": app.run(port=5000)
