# main.py
import fitz  # PyMuPDF
import docx
import tempfile
import requests
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain.docstore.document import Document
from langchain_mistralai import MistralAIEmbeddings
from langchain_mistralai.chat_models import ChatMistralAI

# --------------------
# Config
# --------------------
MISTRAL_API_KEY = "MEo5qeq34xziFnYgqpKhxtIW50tbCzQa"
API_URL = "https://api.mistral.ai/v1/chat/completions"

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vector_store = None
llm = ChatMistralAI(
    model="mistral-small-latest",  # switched from large to small
    temperature=0,
    mistral_api_key=MISTRAL_API_KEY
)

# --------------------
# Utils
# --------------------
def extract_text(path, filename):
    if filename.endswith(".pdf"):
        text, doc = "", fitz.open(path)
        for page in doc:
            text += page.get_text()
        return text
    elif filename.endswith(".docx"):
        return "\n".join(p.text for p in docx.Document(path).paragraphs)
    elif filename.endswith(".txt"):
        return open(path, encoding="utf-8").read()
    else:
        return ""

# --------------------
# Routes
# --------------------
@app.post("/upload/")
async def upload(file: UploadFile = File(...)):
    """Upload and process document"""
    global vector_store
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(await file.read())
        filepath = tmp.name

    text = extract_text(filepath, file.filename)
    if not text:
        return {"error": "Unsupported file format"}

    # Split into chunks
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    docs = [Document(page_content=chunk) for chunk in splitter.split_text(text)]

    # Create embeddings + store in FAISS
    embeddings = MistralAIEmbeddings(mistral_api_key=MISTRAL_API_KEY)
    vector_store = FAISS.from_documents(docs, embeddings)

    return {"message": "Document uploaded & processed", "chunks": len(docs)}

class Query(BaseModel):
    question: str

@app.post("/ask/")
async def ask(q: Query):
    """Ask a question about the uploaded doc"""
    global vector_store
    if not vector_store:
        return {"error": "No document uploaded"}

    retriever = vector_store.as_retriever(search_kwargs={"k": 4})
    qa = RetrievalQA.from_chain_type(
        llm=llm,
        retriever=retriever,
        return_source_documents=False
    )
    result = qa.run(q.question)

    return {"answer": result}