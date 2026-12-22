import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

st.title("College FAQ Bot")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
faqs = pd.read_csv("faqs.csv")

college = st.sidebar.text_input("College name and city", "Sample College").strip()
if not college:
    st.info("Type a college name in the sidebar to start.")
    st.stop()
data = faqs[faqs["college"].str.lower() == college.lower()]
context = "\n".join(f"Q: {r.question}\nA: {r.answer}" for r in data.itertuples())
st.caption(f"Answering for {college}. Confirm fees and dates on the official website.")

# keep a separate chat for each college
messages = st.session_state.setdefault(f"chat_{college}", [])
for m in messages:
    st.chat_message(m["role"]).write(m["text"])

if question := st.chat_input("Ask about admissions, fees, hostel..."):
    st.chat_message("user").write(question)
    history = "\n".join(f'{m["role"]}: {m["text"]}' for m in messages[-6:])
    prompt = f"""You are the FAQ assistant for {college}.
Use the FAQ data first. If it has no answer, search Google for
this college. If you still can't confirm it, say you don't know.

FAQ data:
{context}

Earlier chat:
{history}

Student question: {question}"""
    def ask(text, config=None):
        return client.models.generate_content(
            model="gemini-3.8-flash", contents=text, config=config
        ).text

    search = types.GenerateContentConfig(
        tools=[types.Tool(google_search=types.GoogleSearch())]
    )
    try:
        try:
            reply = ask(prompt, search)
        except Exception as e:
            if "429" not in str(e):
                raise
            # search not allowed or limit reached: answer without it
            reply = ask(prompt + "\n\nGoogle Search is unavailable. Use the FAQ data or "
                        "well-known facts, say it is not verified, and do not guess "
                        "fees or dates.")
            reply += "\n\n_Answered without Google Search._"
    except Exception as e:
        st.error(f"Could not get an answer. Check your API key or limit. ({e})")
    else:
        st.chat_message("assistant").write(reply)
        messages += [{"role": "user", "text": question},
                     {"role": "assistant", "text": reply}]
