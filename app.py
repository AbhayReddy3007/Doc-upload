# app.py
import streamlit as st
import requests

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Document Chatbot", layout="centered")

st.title("📄 Document Chatbot (Mistral Powered)")
st.write("Upload a document and ask questions based on its content.")

# --------------------
# Upload Section
# --------------------
uploaded_file = st.file_uploader("Upload a document", type=["pdf", "docx", "txt"])

if uploaded_file is not None:
    with st.spinner("Uploading and processing..."):
        files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
        res = requests.post(f"{BACKEND_URL}/upload/", files=files)
    if res.status_code == 200:
        st.success("✅ Document uploaded & processed")
    else:
        st.error("❌ Failed to process document")

# --------------------
# Q&A Section
# --------------------
if st.session_state.get("history") is None:
    st.session_state["history"] = []

question = st.text_input("Ask a question about the document:")

if st.button("Ask"):
    if not question:
        st.warning("Please enter a question")
    else:
        with st.spinner("Thinking..."):
            res = requests.post(f"{BACKEND_URL}/ask/", json={"question": question})
        if res.status_code == 200:
            answer = res.json().get("answer", "No answer found.")
            st.session_state["history"].append(("You", question))
            st.session_state["history"].append(("Bot", answer))
        else:
            st.error("❌ Error while querying the document")

# --------------------
# Chat History
# --------------------
if st.session_state["history"]:
    st.subheader("Chat History")
    for sender, msg in st.session_state["history"]:
        if sender == "You":
            st.markdown(f"**🧑 {sender}:** {msg}")
        else:
            st.markdown(f"**🤖 {sender}:** {msg}")
