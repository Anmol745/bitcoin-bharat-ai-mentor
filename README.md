# Bitcoin Bharat AI Mentor

> An AI-powered educational assistant designed to help users learn about Bitcoin through a curated, structured knowledge base.

## 📌 Overview

**Bitcoin Bharat AI Mentor** is an AI chatbot built for the Bitcoin Bharat platform.

The goal of the project is to provide users with a friendly, educational Bitcoin mentor that answers questions using a **curated Bitcoin knowledge library** rather than relying entirely on general-purpose model knowledge.

The system uses **Retrieval-Augmented Generation (RAG)** to:

1. Understand the user's question.
2. Convert the question into an embedding.
3. Search the Bitcoin Bharat knowledge base using ChromaDB.
4. Retrieve the most relevant content.
5. Evaluate retrieval confidence.
6. Generate an appropriate answer using the configured LLM provider.
7. Provide source information where applicable.

---

## 🎯 Project Goals

The AI Mentor is designed to:

* Explain Bitcoin concepts in simple language.
* Help beginners learn Bitcoin step-by-step.
* Provide answers grounded in curated Bitcoin educational content.
* Reduce hallucinations by using retrieval-based context.
* Support different learning levels such as beginner and intermediate.
* Organize knowledge into categories and subcategories.
* Provide source information for retrieved content.
* Maintain a neutral and educational tone.
* Avoid presenting the AI as a human or as a financial authority.

---

# 🏗️ System Architecture

The current backend follows a modular RAG architecture:

```text
                         User
                           │
                           ▼
                    ┌─────────────┐
                    │   Frontend  │
                    │  Chat UI    │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   FastAPI   │
                    │   Backend   │
                    └──────┬──────┘
                           │
                           ▼
                    ┌──────────────────┐
                    │ Retrieval Service│
                    └────────┬─────────┘
                             │
                  ┌──────────┴──────────┐
                  ▼                     ▼
          ┌──────────────┐      ┌──────────────┐
          │   Embedding  │      │   Metadata   │
          │   Provider   │      │   Filtering  │
          └──────┬───────┘      └──────────────┘
                 │
                 ▼
          ┌──────────────┐
          │   ChromaDB   │
          │ Vector Store │
          └──────┬───────┘
                 │
                 ▼
          Relevant Documents
                 │
                 ▼
          ┌──────────────┐
          │ Prompt / RAG │
          │    Layer     │
          └──────┬───────┘
                 │
                 ▼
          ┌──────────────┐
          │ LLM Provider │
          └──────┬───────┘
                 │
                 ▼
              Response
```

---

# 🧠 RAG Pipeline

The project uses a Retrieval-Augmented Generation pipeline.

## 1. Content

Bitcoin educational articles are stored as Markdown files.

Example:

```text
content/
├── 01-foundations/
├── 01-foundations/
├── ...
└── system_knowledge.md
```

The content contains structured information such as:

* Titles
* Pillars
* Learning levels
* Topics
* Keywords
* Educational explanations

---

## 2. Chunking

Large Markdown documents are divided into smaller chunks before being stored.

Chunking allows the retrieval system to find the specific part of an article that is relevant to a user's question.

---

## 3. Embeddings

Each chunk is converted into a numerical vector using the configured embedding provider.

The current configuration supports:

```python
EMBEDDING_PROVIDER = "local"
```

This allows embeddings to be generated locally rather than requiring a paid external embedding API.

---

## 4. ChromaDB

The generated embeddings and their corresponding documents are stored in **ChromaDB**.

The project uses a persistent ChromaDB collection:

```python
COLLECTION_NAME = "bitcoin_bharat_content"
```

The database is stored locally at:

```text
backend/chroma_data/
```

---

## 5. Retrieval

When the user asks a question, the question is embedded and compared with the stored vectors.

The system retrieves the most relevant chunks.

Example:

```python
results = retrieve_context(
    "Why can't governments print more bitcoin?",
    top_k=5
)
```

The retrieval service returns structured information such as:

```python
{
    "source": "...",
    "source_path": "...",
    "category": "...",
    "subcategory": "...",
    "level": "...",
    "text": "...",
    "score": ...,
    "is_confident": ...
}
```

---

# 🔎 Metadata Filtering

The retrieval system supports metadata-based filtering.

For example, content can be filtered by learning level:

```python
level_filter=["beginner"]
```

or category:

```python
category="01-foundations"
```

Multiple filters can also be combined.

This allows the system to retrieve content appropriate for a particular learning context.

---

# 📊 Retrieval Confidence

The system uses a configurable confidence threshold:

```python
CONFIDENCE_THRESHOLD = 0.7
```

Retrieved results contain:

```python
"is_confident": True
```

or:

```python
"is_confident": False
```

based on the configured distance threshold.

This helps the application decide whether retrieved content is sufficiently relevant before using it as grounding context.

> Note: ChromaDB's `distance` is a retrieval-distance metric, so the exact interpretation of "higher/lower is better" depends on the configured collection's distance space. The threshold should therefore be validated against actual retrieval behavior rather than treated as a universal confidence percentage.

---

# 🤖 AI Response System

The project is designed around a layered response architecture.

### Level 1 — Verified Content

When relevant curated content is successfully retrieved, the AI uses that content as its primary knowledge source.

### Level 2 — LLM Fallback

When retrieval does not provide sufficiently relevant information, the configured LLM provider can be used according to the application's response policy.

### Level 3 — High-Risk / Restricted Questions

Questions that require special handling should follow the project's safety and response rules rather than producing unsupported claims.

---

# 🧩 Technology Stack

## Backend

* Python
* FastAPI
* ChromaDB
* Sentence Transformers / local embedding models
* Modular embedding providers
* LLM provider abstraction

## Frontend

* React
* JavaScript
* Chat-based UI components

## AI / ML

* Retrieval-Augmented Generation (RAG)
* Vector embeddings
* Semantic search
* ChromaDB vector database
* Local LLM support

## Development

* Git
* GitHub
* Python virtual environment
* VS Code

---

# 📁 Project Structure

The project is organized approximately as follows:

```text
bitcoin-bharat-mentor/
│
├── backend/
│   ├── chroma_data/
│   ├── config.py
│   ├── retrieval_service.py
│   ├── vector_store.py
│   ├── ...
│   │
│   └── ingestion/
│
├── content/
│   ├── Bitcoin educational articles
│   └── system_knowledge.md
│
├── ingestion/
│   ├── ingestion scripts
│   ├── chunking logic
│   ├── embedding providers
│   ├── test_retrieval.py
│   └── ...
│
├── frontend/
│   ├── ChatWindow.js
│   ├── MessageBubble.js
│   ├── ChatInput.js
│   ├── LoadingIndicator.js
│   └── ...
│
├── logs/
│
├── .gitignore
├── README.md
└── ...
```

> The exact structure may change as the project develops.

---

# ⚙️ Configuration

The backend configuration contains settings such as:

```python
EMBEDDING_PROVIDER = "local"

CONTENT_FOLDER = "../content"

CHROMA_PATH = "../backend/chroma_data"

COLLECTION_NAME = "bitcoin_bharat_content"

CONFIDENCE_THRESHOLD = 0.7
```

Keep environment-specific settings and secrets out of source control.

---

# 🐍 Python Environment

The project uses a Python virtual environment.

On Windows:

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

You should then see:

```text
(venv)
```

at the beginning of your terminal prompt.

Check Python:

```powershell
python --version
```

Example:

```text
Python 3.12.3
```

---

# 📦 Installing Dependencies

After activating the virtual environment:

```powershell
pip install -r requirements.txt
```

If dependencies are added or changed:

```powershell
pip freeze > requirements.txt
```

---

# 🗄️ Building / Rebuilding the Vector Database

The ingestion pipeline reads the Markdown content, chunks it, creates embeddings, and stores the results in ChromaDB.

A typical workflow is:

```text
Markdown Content
       ↓
Frontmatter / Metadata
       ↓
Chunking
       ↓
Embedding
       ↓
ChromaDB
```

If the content structure or chunking logic changes significantly, the ChromaDB collection should be rebuilt so that the stored vectors match the new content.

Do not commit local generated vector databases unless the project specifically requires it.

---

# 🔍 Testing Retrieval

Retrieval can be tested using:

```powershell
cd ingestion
python test_retrieval.py
```

Example query:

```text
Query: who are you bitcoin bharat ai mentor
```

The test displays:

```text
--- Result 1 ---
Source: ...
Distance score: ...
Chunk text:
...
```

This helps verify:

* Semantic retrieval
* Correct source selection
* Chunk quality
* Metadata
* Distance scores
* Retrieval confidence

---

# 🧪 Example Retrieval Test

A retrieval call can be made from Python:

```python
from retrieval_service import retrieve_context

results = retrieve_context(
    "Who are you?",
    top_k=5
)

for result in results:
    print("\n---")
    print("SOURCE:", result["source"])
    print("CATEGORY:", result["category"])
    print("DISTANCE:", result["score"])
    print("CONFIDENT:", result["is_confident"])
    print("TEXT:", result["text"][:300])
```

Run Python code inside the Python interpreter or execute it from a `.py` file, not directly as PowerShell commands.

---

# 💬 Example Questions

The AI Mentor is designed to answer questions such as:

```text
What is Bitcoin?

Why does Bitcoin have a 21 million supply limit?

Why can't governments simply print more Bitcoin?

Who controls Bitcoin?

How does Bitcoin mining work?

What makes Bitcoin decentralized?

What is a Bitcoin node?

Is Bitcoin a currency?

What is the difference between Bitcoin and traditional money?
```

---

# 📚 Knowledge Organization

The content library is organized around educational pillars and learning levels.

Example metadata:

```text
Pillar: Foundations
Level: Beginner
Topic: Money
Category: 01-foundations
```

This structure makes it possible to:

* Improve retrieval accuracy.
* Support beginner/intermediate learning.
* Filter content.
* Expand the knowledge base systematically.
* Maintain consistent educational content.

---

# 🧠 System Knowledge

The file:

```text
content/system_knowledge.md
```

contains information about the AI Mentor itself.

It can contain information such as:

* Who the AI Mentor is
* What it is designed to do
* What it knows
* How it should respond
* Its limitations
* Personality guidelines
* Frequently asked questions about the assistant

This separates **assistant identity/platform information** from general Bitcoin educational articles.

---

# 🔐 Security

Never commit sensitive information such as:

```text
API keys
Passwords
Access tokens
HF tokens
Private credentials
.env files
```

Use environment variables where appropriate.

Example:

```text
.env
```

should generally be excluded from Git.

The repository's `.gitignore` should also exclude generated/local files such as:

```text
venv/
__pycache__/
*.pyc
.env
logs/
backend/chroma_data/
```

---

# 🚀 Running the Project

The exact startup commands may evolve as the project develops.

A typical development workflow is:

### 1. Open the project

```powershell
cd D:\bitcoin-bharat-mentor
```

### 2. Activate the environment

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Start the backend

Run the project's configured FastAPI entry point.

For example:

```powershell
uvicorn main:app --reload
```

### 4. Start the frontend

From the frontend directory:

```powershell
npm install
npm start
```

Use the commands defined by the current project configuration if they differ.

---

# 🔄 Development Workflow

Recommended workflow:

```text
1. Modify content/code
        ↓
2. Test locally
        ↓
3. Test retrieval
        ↓
4. Verify chatbot response
        ↓
5. Check git diff
        ↓
6. Commit changes
        ↓
7. Push to GitHub
```

Before committing:

```powershell
git status
```

Review changes:

```powershell
git diff
```

Then:

```powershell
git add .
git commit -m "Describe your change"
git push
```

---

# 📌 Current Project Status

The project currently includes the core components required for a RAG-based Bitcoin education assistant:

* [x] Bitcoin educational content library
* [x] Structured Markdown content
* [x] System knowledge content
* [x] Document chunking
* [x] Local embedding provider
* [x] ChromaDB vector storage
* [x] Semantic retrieval
* [x] Metadata filtering
* [x] Retrieval confidence handling
* [x] Retrieval testing
* [x] AI Mentor identity/content
* [x] Frontend chat components
* [x] Backend retrieval architecture
* [ ] Further response-quality improvements
* [ ] Production deployment
* [ ] Expanded evaluation suite

---

# 🛠️ Future Improvements

Possible future improvements include:

* Better retrieval ranking
* Hybrid keyword + semantic search
* Reranking retrieved chunks
* Automated retrieval evaluation
* Improved citation handling
* Conversation memory
* Hindi language support
* Streaming responses
* User learning progress
* Beginner/intermediate/advanced learning paths
* Automated content validation
* Production monitoring
* Automated tests
* Deployment infrastructure

---

# 🤝 Contributing

Contributions should follow the project's development workflow.

Before making significant changes:

1. Understand the existing architecture.
2. Avoid modifying unrelated components.
3. Test changes locally.
4. Verify that existing retrieval functionality still works.
5. Review the Git diff before committing.

For larger changes, create a separate branch:

```powershell
git checkout -b feature/your-feature-name
```

Make and test your changes, then commit:

```powershell
git add .
git commit -m "Add your feature"
```

Push the branch:

```powershell
git push -u origin feature/your-feature-name
```

---

# ⚠️ Disclaimer

Bitcoin Bharat AI Mentor is an **educational assistant**.

It is not:

* A financial advisor
* An investment advisor
* A bank
* A trading platform
* A guarantee of investment returns

Users should independently verify information before making financial decisions.

---

# 👨‍💻 Project

**Bitcoin Bharat AI Mentor**

Built as an AI-powered educational assistant for the Bitcoin Bharat platform.

### Core Technologies

```text
Python
FastAPI
ChromaDB
Embeddings
RAG
LLM Providers
React
JavaScript
Git
GitHub
```

---

## ⭐ Project Vision

The long-term goal is to build a reliable, structured and beginner-friendly **Bitcoin learning companion** that makes Bitcoin education easier to understand while keeping answers grounded in a carefully maintained knowledge base.
