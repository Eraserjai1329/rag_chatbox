import hashlib
import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from groq import APIError

from rag_engine import build_vector_store, retrieve_chunks

load_dotenv()

st.set_page_config(page_title="PDF Question Answering", page_icon="📚", layout="wide")
st.title("📚 AI PDF RAG Chatbot")
st.caption("Upload PDF documents and ask questions using their contents.")

api_key = os.getenv("GROQ_API_KEY", "").strip()
model_name = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()

if not api_key or api_key == "PASTE_YOUR_NEW_GROQ_API_KEY_HERE":
    st.error("Groq API key is missing. Add your NEW key to the .env file beside app.py.")
    st.stop()
if not model_name:
    st.error("GROQ_MODEL is empty. Set it in your .env file.")
    st.stop()

client = Groq(api_key=api_key)


def get_upload_id(files):
    digest = hashlib.sha256()
    for uploaded_file in files:
        digest.update(uploaded_file.name.encode("utf-8"))
        digest.update(uploaded_file.getvalue())
    return digest.hexdigest()


for key, default in {
    "messages": [],
    "upload_id": None,
    "vector_store": None,
    "chunks": [],
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("📂 Documents")
    uploaded_files = st.file_uploader(
        "Upload PDF files", type=["pdf"], accept_multiple_files=True
    )

    if st.button("Process PDFs", use_container_width=True):
        if not uploaded_files:
            st.warning("Upload at least one PDF first.")
        else:
            with st.spinner("Extracting PDF text and building search index..."):
                try:
                    index, chunks = build_vector_store(uploaded_files)
                    st.session_state.vector_store = index
                    st.session_state.chunks = chunks
                    st.session_state.upload_id = get_upload_id(uploaded_files)
                    st.session_state.messages = []
                    st.success(f"Processed {len(chunks)} text chunks.")
                except Exception as exc:
                    st.error(f"PDF processing failed: {exc}")

    st.divider()
    top_k = st.slider("Relevant passages", min_value=1, max_value=8, value=4)
    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    if st.session_state.vector_store is not None:
        st.success("Knowledge base is ready.")
    else:
        st.info("Upload and process PDFs to begin.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("Sources"):
                for source in message["sources"]:
                    st.caption(source)

question = st.chat_input("Ask a question about your PDF...")
if question:
    if st.session_state.vector_store is None:
        st.warning("Please upload and process PDFs first.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching PDFs and asking Groq..."):
            try:
                matches = retrieve_chunks(
                    question, st.session_state.vector_store,
                    st.session_state.chunks, top_k=top_k
                )
                sources = list(dict.fromkeys(
                    f"{item['source']} - Page {item['page']}" for item in matches
                ))

                if not matches:
                    answer = "I could not find relevant text in the processed PDFs."
                else:
                    context = "\n\n---\n\n".join(
                        f"[Source: {item['source']} | Page: {item['page']}]\n{item['text']}"
                        for item in matches
                    )
                    response = client.chat.completions.create(
                        model=model_name,
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "Answer using only the supplied PDF context. "
                                    "If the answer is absent, say you could not find it. "
                                    "Do not invent facts. Mention file and page when useful."
                                ),
                            },
                            {
                                "role": "user",
                                "content": f"DOCUMENT CONTEXT:\n{context}\n\nQUESTION:\n{question}",
                            },
                        ],
                        temperature=0.2,
                        max_completion_tokens=1200,
                    )
                    answer = response.choices[0].message.content or "No answer was returned."

                st.markdown(answer)
                if sources:
                    with st.expander("Sources used"):
                        for source in sources:
                            st.caption(source)

                st.session_state.messages.append({
                    "role": "assistant", "content": answer, "sources": sources
                })
            except APIError as exc:
                st.error(
                    "Groq API request failed. Check your NEW key, model availability, "
                    f"and internet connection. Details: {exc}"
                )
            except Exception as exc:
                st.error(f"Unexpected error: {exc}")
