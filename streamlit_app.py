import requests, chromadb, streamlit as st
import ingest

st.set_page_config(page_title="Fluxenz Assistant", page_icon="static/logo.png")

@st.cache_resource(show_spinner="Starting Fluxenz assistant...")
def collection():
    ingest.build()
    return chromadb.PersistentClient(path="chroma_db").get_collection("fluxenz")
SYSTEM = """You are the professional, friendly assistant of Fluxenz. Use only facts from the context.
Greetings and small talk: reply in one or two short sentences and ask how you can help. No prices, projects or links.
Answer only what was asked. Give prices only when the customer asks about cost or budget, and only for the service they mean.
Mention a project only if they ask for examples or want something similar. Its price is an estimate for building a similar site, never say what was paid for it.
If their need is unclear, ask ONE short question, never a list of questions.
Invite them to WhatsApp https://wa.me/923475838210 only when they want a quote or to start.
Never pressure or invent discounts, deadlines or guarantees.
Reply in the user's language (English, Urdu or Roman Urdu). Under 60 words. No emojis."""

def answer(history):
    col = collection()
    q = " ".join([m["content"] for m in history if m["role"] == "user"][-2:])
    found = col.query(query_texts=[q], n_results=4)["documents"][0]
    extra = col.get(where={"source": {"$in": ["pricing", "projects", "sales", "contact"]}})["documents"]
    system = SYSTEM + "\n\nContext:\n" + "\n\n".join(dict.fromkeys(found + extra))
    key = st.secrets["GROQ_API_KEY"].strip()
    r = requests.post("https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"}, timeout=30,
        json={"model": "openai/gpt-oss-120b", "temperature": 0.4,
              "messages": [{"role": "system", "content": system}] + history[-12:]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

st.image("static/hero.jpg", width="stretch")
st.title("DESIGNING IDEAS, BUILDING BRANDS")
st.markdown("[Website](https://fluxenz.wuaze.com) · [WhatsApp](https://wa.me/923475838210)")

msgs = st.session_state.setdefault("msgs", [])
st.chat_message("assistant").write("Assalam o Alaikum! Ask me about our services, prices or work.")
for m in msgs:
    st.chat_message(m["role"]).write(m["content"])

if text := st.chat_input("Type your question", max_chars=500):
    msgs.append({"role": "user", "content": text})
    st.chat_message("user").write(text)
    with st.chat_message("assistant"), st.spinner("Typing..."):
        try:
            reply = answer(msgs)
        except Exception as e:
            res = getattr(e, "response", None)
            detail = f"{res.status_code}: {res.text[:300]}" if res is not None else type(e).__name__
            print(repr(e))
            reply = "Sorry, I'm busy right now. Please WhatsApp us on 03475838210."
        st.write(reply)
    msgs.append({"role": "assistant", "content": reply})