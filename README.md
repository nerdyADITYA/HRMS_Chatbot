# 🏢 Local Enterprise HRMS RAG Chatbot (`HRMS-AI`)

> **Production-Grade, 100% Local Retrieval-Augmented Generation (RAG) AI Assistant Specialized in HRMS, Payroll, Time Attendance, Leave Management, CLMS, Compliance, Statutory Labour Laws, SOPs, and Employee Handbooks.**

---

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python Version](https://img.shields.io/badge/Python-3.11%2B-brightgreen.svg)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)
![Ollama](https://img.shields.io/badge/LLM-Ollama--Qwen3%3A8B-orange.svg)
![Embeddings](https://img.shields.io/badge/Embeddings-BAAI%2Fbge--small--en--v1.5-yellow.svg)
![Vector Database](https://img.shields.io/badge/VectorDB-ChromaDB%20%7C%20Qdrant-red.svg)
![Frontend](https://img.shields.io/badge/Frontend-Streamlit%20%7C%20React%2BVite-61DAFB.svg)

---

## 📋 Table of Contents

1. [Executive Summary & Key Features](#1-executive-summary--key-features)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Technology Stack](#3-technology-stack)
4. [Folder Structure](#4-folder-structure)
5. [Prerequisites & System Requirements](#5-prerequisites--system-requirements)
6. [Deep Dive: Local Ollama Setup & Model Management](#6-deep-dive-local-ollama-setup--model-management)
   - [6.1 Why Local Ollama for Enterprise HR Data?](#61-why-local-ollama-for-enterprise-hr-data)
   - [6.2 Installing Ollama (macOS, Linux, Windows)](#62-installing-ollama-macos-linux-windows)
   - [6.3 Pulling & Managing Language Models (`qwen3:8b`)](#63-pulling--managing-language-models-qwen38b)
   - [6.4 Configuring Ollama Services & Environment Variables](#64-configuring-ollama-services--environment-variables)
   - [6.5 Testing Ollama Connectivity & APIs](#65-testing-ollama-connectivity--apis)
   - [6.6 Performance Tuning: CPU vs. GPU Acceleration](#66-performance-tuning-cpu-vs-gpu-acceleration)
7. [Step-by-Step Application Installation](#7-step-by-step-application-installation)
   - [7.1 Cloning the Repository](#71-cloning-the-repository)
   - [7.2 Setting Up Python Virtual Environment](#72-setting-up-python-virtual-environment)
   - [7.3 Installing Python Dependencies](#73-installing-python-dependencies)
8. [Configuration & Environment Variables (`.env`)](#8-configuration--environment-variables-env)
9. [Relational Database Layer (SQLite / PostgreSQL)](#9-relational-database-layer-sqlite--postgresql)
10. [Document Ingestion Engine & Intelligent Chunking](#10-document-ingestion-engine--intelligent-chunking)
11. [Vector Store Abstraction: ChromaDB & Qdrant](#11-vector-store-abstraction-chromadb--qdrant)
12. [RAG Retriever & Prompt Engineering](#12-rag-retriever--prompt-engineering)
13. [FastAPI REST & Streaming API Reference](#13-fastapi-rest--streaming-api-reference)
14. [Frontend User Interfaces](#14-frontend-user-interfaces)
    - [14.1 Streamlit Admin Dashboard & Chat UI](#141-streamlit-admin-dashboard--chat-ui)
    - [14.2 React + Vite Production Frontend](#142-react--vite-production-frontend)
15. [Automated Testing & Quality Assurance](#15-automated-testing--quality-assurance)
16. [Production Deployment Guide](#16-production-deployment-guide)
17. [Troubleshooting & Frequently Asked Questions (FAQ)](#17-troubleshooting--frequently-asked-questions-faq)
18. [Security & Enterprise Compliance](#18-security--enterprise-compliance)
19. [License & Acknowledgments](#19-license--acknowledgments)

---

## 1. 🌟 Executive Summary & Key Features

Modern enterprise Human Resource Management Systems (HRMS), Payroll teams, and Legal Compliance departments handle massive volumes of sensitive documentation:
- **Company Handbooks & Leave Policies**
- **Payroll & Statutory Deduction Guidelines (PF, ESI, TDS, Gratuity)**
- **Contract Labour Management System (CLMS) Rules**
- **Attendance & Time Tracking SOPs**
- **Statutory Labour Laws & Government Regulations**

Commercial cloud AI APIs (e.g. OpenAI GPT-4, Anthropic Claude) introduce **data privacy risks**, **usage caps**, and **unpredictable recurring billing**. 

**HRMS-AI** solves this by delivering a **100% local, enterprise-grade RAG chatbot solution**. Zero employee data or policy documentation ever leaves your secure internal network.

### Key Highlights
- 🔒 **100% Local & Privacy Preserving**: Runs entirely on your local infrastructure using Ollama and local embedding models. No external API keys or cloud calls.
- ⚡ **High-Performance RAG & Instant LLM Bypass**: Vector similarity thresholding (`MIN_RELEVANCE_SCORE=0.40`) and gibberish heuristics bypass the LLM for non-relevant queries in **< 0.05s** (reducing idle waits from 120s to 50ms).
- 🛡️ **Defense-in-Depth Security & Prompt Protection**: Multi-vector regex input guardrails, hardened system prompt privacy rules, output leakage scanning, and anti-jailbreak controls (intercepting prompt extraction, XSS, SQLi, and path traversal).
- 💬 **Multi-Session Chat History**: Full conversation management with sidebar session switching, automatic message restoration, and new backend endpoint `GET /api/v1/chat/sessions/{session_id}/messages`.
- 📚 **Smart Source Citation**: Auto-suppresses citation expanders on insufficient context or refusal responses, showing cited sources only when answers are legitimately grounded in HR documents.
- 📄 **Multi-Format Ingestion**: Native parsers for **PDF, DOCX, TXT, CSV, XLSX, and HTML** documents.
- 🧠 **Intelligent Token-Aware Chunking**: Hierarchical text splitter (default `800` tokens, `200` overlap) that tags every chunk with rich metadata (`company`, `department`, `page_number`, `section`, `date_uploaded`).
- 🔄 **Swappable Vector Stores**: Seamless abstraction switching between **ChromaDB** (for zero-config local development) and **Qdrant** (for scalable enterprise production).
- 💬 **Real-Time Streaming Responses**: Server-Sent Events (SSE) streaming from local LLMs (`qwen3:8b` by default, easily swappable to Llama3 or Mistral).
- 📊 **Dual Frontend Support**: Glassmorphic Streamlit Admin Dashboard with prompt chips, session history, and user directory, plus a modern React + Vite frontend.

---

## 2. 🏗️ High-Level Architecture

```mermaid
flowchart TD
    subgraph ClientLayer [Client & Interface Layer]
        UI1[Streamlit App / Admin Dashboard]
        UI2[React + Vite Frontend]
        Swagger[FastAPI Swagger Docs / API Clients]
    end

    subgraph APILayer [FastAPI Gateway & Security]
        CORS[CORS Middleware]
        Auth[JWT Auth & RBAC Guard]
        Sanitizer[Input Sanitizer & Prompt Injection Check]
    end

    subgraph EngineLayer [Core RAG & AI Orchestrator]
        Engine[Chat Engine Orchestrator]
        Retriever[Metadata-Aware Retriever]
        PromptBuilder[HRMS Prompt Builder]
        MemoryManager[Conversation Memory Manager]
        Chunker[Token-Aware Intelligent Splitter]
    end

    subgraph StorageLayer [Local Storage & Database Systems]
        Ollama[Ollama Local Engine - Qwen3:8B]
        BGE[BAAI/bge-small-en-v1.5 Local Embedder]
        Chroma[ChromaDB - Local Persistent VectorDB]
        Qdrant[Qdrant - Production VectorDB]
        RDBMS[(SQLite / PostgreSQL - Users, Sessions, Chats, Metadata)]
        Uploads[Local File System Storage]
    end

    UI1 -->|HTTP / SSE| CORS
    UI2 -->|HTTP / SSE| CORS
    Swagger -->|HTTP| CORS

    CORS --> Auth --> Sanitizer --> Engine

    Engine -->|Query Context| Retriever
    Retriever -->|Embed Query| BGE
    Retriever -->|Similarity Search| Chroma
    Retriever -->|Similarity Search| Qdrant

    Engine -->|Load / Save History| MemoryManager
    MemoryManager <--> RDBMS

    Engine -->|Construct Prompt| PromptBuilder
    PromptBuilder -->|Format Context & History| Ollama
    Ollama -->|Stream Tokens| Engine

    APILayer -->|Ingest Files| Chunker
    Chunker -->|Extract Raw Text| Uploads
    Chunker -->|Vectorize Chunks| BGE
    BGE -->|Store Vectors & Metadata| Chroma
    BGE -->|Store Vectors & Metadata| Qdrant
    Chunker -->|Save Doc Record| RDBMS
```

---

## 3. 🧰 Technology Stack

| Layer | Component | Selected Technology | Rationale & Purpose |
| :--- | :--- | :--- | :--- |
| **Local LLM Host** | Ollama | `qwen3:8b` (Configurable) | High quality open-source LLM reasoning, fast inference, 100% offline. |
| **Embeddings** | HuggingFace / SentenceTransformers | `BAAI/bge-small-en-v1.5` | Top-tier 384-dim semantic embeddings optimized for English document retrieval. |
| **Development Vector DB** | ChromaDB | Local Persistent Storage | Embedded, zero-configuration local vector database stored in `./chroma_db`. |
| **Production Vector DB** | Qdrant | Docker / Remote Service | High-throughput, low-latency enterprise vector database with payload indexing. |
| **Backend Framework** | FastAPI | Python 3.11+ | High-performance async REST API, Pydantic v2 data validation, native SSE streaming. |
| **AI Framework** | LangChain / LangChain-Ollama | Modular Chains | Orchestrates prompts, document splitters, memory windows, and local LLM clients. |
| **Relational Database** | SQLAlchemy (Async) | SQLite / PostgreSQL | Stores users, authentication, chat sessions, message logs, and document metadata (**Never embeddings**). |
| **Security & Auth** | PyJWT & Bcrypt | JWT Tokens | Password hashing and stateless token authentication with Role-Based Access Control (RBAC). |
| **Development UI** | Streamlit | Streamlit 1.33+ | Rapid admin control panel for document ingestion, vector inspection, and real-time chat testing. |
| **Production UI** | React + Vite | React 18 & Tailwind/CSS | Scalable, modern web interface for enterprise deployment. |

---

## 4. 📁 Folder Structure

```
HRMS-AI/
├── app/
│   ├── api/                     # FastAPI Routers
│   │   ├── admin_routes.py      # Analytics & user management endpoints
│   │   ├── auth_routes.py       # Authentication (/register, /login, /me)
│   │   ├── chat_routes.py       # Chat endpoints (/message, /stream, /sessions)
│   │   └── document_routes.py   # Ingestion, listing, and deletion endpoints
│   │
│   ├── authentication/          # Security & Auth Services
│   │   └── security.py          # Bcrypt hashing, JWT tokens, RBAC dependencies
│   │
│   ├── chatbot/                 # Chat Orchestration
│   │   └── engine.py            # End-to-end RAG workflow execution
│   │
│   ├── chunking/                # Text Splitter Engine
│   │   └── splitter.py          # Intelligent token-aware splitter & metadata tagger
│   │
│   ├── config/                  # Global Configuration
│   │   └── settings.py          # Pydantic BaseSettings loading .env
│   │
│   ├── database/                # Relational Database Services
│   │   └── session.py           # Async SQLAlchemy engine & session factory
│   │
│   ├── document_loader/         # File Parsing Engine
│   │   └── loaders.py           # Parsers for PDF, DOCX, TXT, CSV, XLSX, HTML
│   │
│   ├── embeddings/              # Local Embedding Wrappers
│   │   └── bge_embedder.py      # BAAI/bge-small-en-v1.5 HuggingFace embedder
│   │
│   ├── llm/                     # Local LLM Client
│   │   └── ollama_client.py     # Async ChatOllama client & health checker
│   │
│   ├── memory/                  # Conversation Memory
│   │   └── manager.py           # DB message persistence & sliding window history
│   │
│   ├── models/                  # Data Models & Schemas
│   │   ├── db_models.py         # SQLAlchemy ORM database models
│   │   └── schemas.py           # Pydantic v2 validation models
│   │
│   ├── prompts/                 # Domain Prompt Engineering
│   │   └── hrms_prompts.py      # HRMS, Payroll, Labour Law domain prompts
│   │
│   ├── rag/                     # Context Retrieval
│   │   └── retriever.py         # Top-K vector search & source citation builder
│   │
│   ├── utils/                   # General Utilities
│   │   ├── logging_config.py    # Loguru structured logging setup
│   │   └── sanitizer.py        # Input sanitization & prompt injection checks
│   │
│   └── vector_store/            # Vector Database Abstraction
│       ├── base.py              # BaseVectorStore abstract interface
│       ├── chroma_store.py      # ChromaDB persistent store implementation
│       ├── qdrant_store.py      # Qdrant production client implementation
│       └── factory.py           # Provider factory factory switcher
│
├── documents/                   # Sample Policy Documents for Testing
├── frontend/                    # React + Vite Production UI Starter
│   ├── src/
│   │   ├── App.jsx              # Main React chat component
│   │   └── main.jsx             # React DOM root entrypoint
│   ├── index.html               # Main HTML entrypoint
│   └── package.json             # NPM dependencies
│
├── streamlit_app/               # Streamlit Development Application
│   └── app.py                   # Multi-page Streamlit Chat & Admin Dashboard
│
├── tests/                       # Automated Test Suite
│   ├── test_config.py           # Configuration tests
│   ├── test_loaders.py          # Document loader unit tests
│   └── test_splitter.py         # Intelligent chunking unit tests
│
├── chroma_db/                   # Local persistent ChromaDB storage (auto-created)
├── logs/                        # Application log files (auto-created)
├── uploads/                     # Uploaded document raw files (auto-created)
│
├── .env                         # Active environment variables
├── .env.example                 # Environment variables template
├── main.py                      # FastAPI server entrypoint
└── requirements.txt             # Python project dependencies
```

---

## 5. ⚙️ Prerequisites & System Requirements

### System Specs
- **Operating System**: macOS 12+ (Apple Silicon or Intel), Ubuntu 20.04+ LTS, or Windows 11 with WSL2.
- **CPU**: 4 CPU cores minimum (8+ cores recommended for faster CPU inference).
- **RAM**: 16 GB minimum (32 GB recommended for smooth multi-doc vector indexing and 8B model inference).
- **GPU (Optional)**: NVIDIA GPU with CUDA 11.8+ or Apple Silicon M1/M2/M3/M4 (Metal acceleration).
- **Disk Space**: 10 GB free SSD storage (5.2 GB for `qwen3:8b` weights + ~1 GB for local embeddings and database).

### Software Dependencies
- **Python**: Version `3.11`, `3.12`, `3.13`, or `3.14`.
- **Ollama**: Local LLM runner installed and running in background (`ollama serve`).
- **Git**: Latest version for source control.

---

## 6. 🦙 Deep Dive: Local Ollama Setup & Model Management

### 6.1 Why Local Ollama for Enterprise HR Data?
HR policy documents, payroll formulas, employee identification numbers, salary slabs, and internal SOPs contain highly sensitive corporate data. Deploying commercial APIs introduces significant risks:
1. **Third-Party Data Exposure**: Cloud providers may log API requests or use text for model retraining.
2. **Regulatory Non-Compliance**: GDPR, HIPAA, and regional Data Protection Acts often prohibit transferring HR records to external clouds.
3. **Availability & Costs**: Paid APIs enforce rate limits, token pricing, and suffer from external service downtime.

**Ollama** runs open-source Large Language Models completely locally on your hardware, ensuring **complete data sovereignty**, **zero network leakage**, and **unlimited usage**.

---

### 6.2 Installing Ollama (macOS, Linux, Windows)

#### macOS Installation
1. Download the macOS installer directly from [ollama.com/download/Ollama-darwin.zip](https://ollama.com/download/Ollama-darwin.zip).
2. Extract the ZIP archive and move `Ollama.app` to your `/Applications` directory.
3. Alternatively, install via Homebrew:
   ```bash
   brew install ollama
   ```

#### Linux Installation
Execute the official installation script:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```
This script configures a dedicated `ollama` user and creates a systemd background service automatically.

#### Windows (WSL2 / Native) Installation
1. Download the Windows installer executable from [ollama.com/download/OllamaSetup.exe](https://ollama.com/download/OllamaSetup.exe).
2. Run `OllamaSetup.exe` and follow the setup wizard.
3. Alternatively, if using WSL2 (Ubuntu), run the Linux install command inside your WSL terminal:
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```

---

### 6.3 Pulling & Managing Language Models (`qwen3:8b`)

After installing Ollama, start the local server daemon if it is not already running.

#### Start Ollama Server
```bash
# On macOS / Linux terminal:
ollama serve
```

#### Pull Qwen3:8B Model
We use `qwen3:8b` as the default model due to its exceptional reasoning capabilities in English structured queries and instruction-following.

In a new terminal window, run:
```bash
ollama pull qwen3:8b
```
*Expected Output:*
```text
pulling manifest 
pulling 500a1f067a9f... 100% ▕█████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████▏ 5.2 GB/5.2 GB 
pulling 43070cd2d320... 100% 
verifying sha256 digest 
writing manifest 
success
```

#### List Available Local Models
```bash
ollama list
```
*Output:*
```text
NAME        ID              SIZE      MODIFIED       
qwen3:8b    500a1f067a9f    5.2 GB    10 minutes ago
```

#### Alternative Recommended Open Models
You can switch models anytime in your `.env` file by pulling any of these alternative supported models:
- `ollama pull llama3:8b` (Meta Llama 3 8B)
- `ollama pull mistral:7b` (Mistral 7B Instruct)
- `ollama pull gemma:7b` (Google Gemma 7B)

---

### 6.4 Configuring Ollama Services & Environment Variables

Customizing Ollama paths and host bindings via system environment variables:

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `OLLAMA_HOST` | `127.0.0.1:11434` | Change to `0.0.0.0:11434` to expose Ollama across local LAN network. |
| `OLLAMA_MODELS` | `~/.ollama/models` | System path where downloaded model weights are saved. |
| `OLLAMA_KEEP_ALIVE` | `5m` | Time duration to keep model weights loaded in VRAM/RAM after last request. |
| `OLLAMA_NUM_PARALLEL` | `1` | Number of parallel user requests Ollama can process simultaneously. |

*Linux Systemd Configuration Example (`/etc/systemd/system/ollama.service.d/override.conf`):*
```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
Environment="OLLAMA_MODELS=/var/lib/ollama/models"
Environment="OLLAMA_KEEP_ALIVE=24h"
```

---

### 6.5 Testing Ollama Connectivity & APIs

Validate that Ollama is responding to HTTP requests before starting the main FastAPI app.

#### Health Check via Curl
```bash
curl http://localhost:11434/api/tags
```
*Expected JSON Response:*
```json
{
  "models": [
    {
      "name": "qwen3:8b",
      "model": "qwen3:8b",
      "size": 5233298642,
      "digest": "500a1f067a9f..."
    }
  ]
}
```

#### CLI Chat Test
```bash
ollama run qwen3:8b "What is the standard Provident Fund deduction percentage under Indian Labour Law?"
```
*Sample Output:*
> "Under the Employees' Provident Funds and Miscellaneous Provisions Act, 1952, the standard employee Provident Fund (PF) contribution is 12% of the basic salary plus dearness allowance..."

---

### 6.6 Performance Tuning: CPU vs. GPU Acceleration

- **Apple Silicon (M1/M2/M3/M4)**: Ollama automatically utilizes Metal Performance Shaders (MPS) for Unified Memory GPU acceleration. No extra drivers required.
- **Nvidia GPUs**: Requires CUDA 11.8+ installed. Ollama will automatically offload model layers to VRAM.
- **CPU Only**: If running purely on CPU, set `EMBEDDING_DEVICE=cpu` in your `.env` file to ensure smooth thread allocation.
- **Reasoning / Thinking Latency Suppression**: 
  Reasoning models (like Qwen, DeepSeek) generate detailed internal chain-of-thought blocks (`<think>`) before answering, which can consume over 7 minutes on standard CPUs. We suppress this by:
  1. Passing `reasoning=False` at the constructor level of `ChatOllama` in [ollama_client.py](file:///c:/My%20Stuff/My%20Projects/HRMS_Chatbot/app/llm/ollama_client.py).
  2. Setting `TOP_K=2` (in `.env`) to limit the RAG context scope and reduce prompt prefill parsing time by ~35%.
  3. Setting `LLM_NUM_PREDICT=300` (in `.env`) to cap output generation length.
  4. Adding system prompt directives in [hrms_prompts.py](file:///c:/My%20Stuff/My%20Projects/HRMS_Chatbot/app/prompts/hrms_prompts.py) commanding the model to be highly concise (under 200 words).
  This combination reduces local response times from 7.5 minutes to **under 1.5 minutes**.

---

## 7. 🚀 Step-by-Step Application Installation

### 7.1 Cloning the Repository
```bash
git clone git@github.com:nerdyADITYA/HRMS_Chatbot.git
cd HRMS_Chatbot
```

---

### 7.2 Setting Up Python Virtual Environment
It is highly recommended to isolate Python packages in a virtual environment (`venv`).

```bash
# Create virtual environment named 'venv'
python3 -m venv venv

# Activate on macOS / Linux:
source venv/bin/activate

# Activate on Windows Command Prompt:
# venv\Scripts\activate.bat

# Activate on Windows PowerShell:
# venv\Scripts\Activate.ps1
```

---

### 7.3 Installing Python Dependencies
```bash
# Upgrade pip to latest version
python3 -m pip install --upgrade pip

# Install project dependencies
pip install -r requirements.txt
```

*Installed Core Libraries:*
`fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `langchain`, `langchain-community`, `langchain-ollama`, `sentence-transformers`, `chromadb`, `qdrant-client`, `sqlalchemy`, `aiosqlite`, `asyncpg`, `python-jose`, `bcrypt`, `email-validator`, `pypdf`, `python-docx`, `pandas`, `openpyxl`, `tabulate`, `beautifulsoup4`, `streamlit`, `loguru`, `pytest`.

---

## 8. 🛠️ Configuration & Environment Variables (`.env`)

Copy `.env.example` to create your active `.env` file:
```bash
cp .env.example .env
```

### Complete Environment Variable Reference

```ini
# ==============================================================================
# GENERAL APPLICATION CONFIGURATION
# ==============================================================================
PROJECT_NAME="HRMS RAG AI Assistant"
ENV="development"                  # Options: development, staging, production
DEBUG=True                         # Enable verbose SQL and app debug logs
API_V1_STR="/api/v1"               # Base prefix for REST API endpoints

# ==============================================================================
# LOCAL LLM CONFIGURATION (OLLAMA)
# ==============================================================================
MODEL="qwen3:8b"                   # Local Ollama model name (e.g. qwen3:8b, llama3:8b)
OLLAMA_BASE_URL="http://localhost:11434" # Base URL of running Ollama server
LLM_TIMEOUT=120                    # Maximum timeout in seconds for LLM responses

# ==============================================================================
# EMBEDDINGS MODEL CONFIGURATION
# ==============================================================================
EMBEDDING_MODEL="BAAI/bge-small-en-v1.5" # Local SentenceTransformers embedding model
EMBEDDING_DEVICE="cpu"             # Hardware execution target: cpu, cuda, or mps

# ==============================================================================
# VECTOR DATABASE CONFIGURATION
# ==============================================================================
VECTOR_DB="chromadb"               # Options: chromadb (Local Dev), qdrant (Production)
CHROMA_PERSIST_DIR="./chroma_db"   # Local directory path for ChromaDB storage
QDRANT_HOST="localhost"            # Qdrant server hostname
QDRANT_PORT=6333                   # Qdrant HTTP API port
QDRANT_COLLECTION_NAME="hrms_knowledge" # Collection collection identifier

# ==============================================================================
# RETRIEVAL & CHUNKING SETTINGS
# ==============================================================================
TOP_K=5                            # Number of top relevant document chunks to retrieve
MIN_RELEVANCE_SCORE=0.40           # Minimum vector similarity threshold for LLM bypass (<0.40 bypasses LLM in <0.05s)
CHUNK_SIZE=800                     # Token size per document chunk
CHUNK_OVERLAP=200                  # Token overlap between consecutive chunks
LLM_NUM_PREDICT=300                # Max token generation limit (Optimized for CPU latency)

# ==============================================================================
# RELATIONAL DATABASE CONFIGURATION (STORE METADATA & CHATS ONLY - NEVER VECTORS!)
# ==============================================================================
# SQLite Default for Quick Local Development:
DATABASE_URL="sqlite+aiosqlite:///./hrms_db.sqlite"

# PostgreSQL Production Example:
# DATABASE_URL="postgresql+asyncpg://hrms_user:SecurePassword123@localhost:5432/hrms_db"

# ==============================================================================
# SECURITY & AUTHENTICATION
# ==============================================================================
JWT_SECRET_KEY="local_hrms_rag_secret_key_super_secure_2026" # Change in production!
ALGORITHM="HS256"                  # JWT signature algorithm
ACCESS_TOKEN_EXPIRE_MINUTES=480    # Token expiration time (8 Hours)
MAX_FILE_SIZE_MB=25                # Maximum document upload size in MB

# ==============================================================================
# LOGGING & FILE STORAGE
# ==============================================================================
LOG_LEVEL="INFO"                   # Logging verbosity: DEBUG, INFO, WARNING, ERROR
LOG_DIR="./logs"                   # Directory where log files are stored
UPLOADS_DIR="./uploads"            # Raw uploaded file storage directory
```

---

## 9. 🗄️ Relational Database Layer (SQLite / PostgreSQL)

The system relies on an **Async SQLAlchemy** relational database layer to handle user management, chat sessions, message logs, and document metadata.

> ⚠️ **STRICT ARCHITECTURAL RULE**: Relational databases store ONLY structural records, metadata, user profiles, and chat text. High-dimensional vector embeddings are **NEVER** stored in relational tables; they reside strictly inside ChromaDB or Qdrant.

### Database Schema Overview

```mermaid
erDiagram
    USERS ||--o{ CHAT_SESSIONS : owns
    USERS ||--o{ DOCUMENT_METADATA : uploads
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains

    USERS {
        string id PK
        string email UK
        string hashed_password
        string full_name
        string role "admin | employee"
        boolean is_active
        datetime created_at
    }

    CHAT_SESSIONS {
        string id PK
        string user_id FK
        string title
        datetime created_at
        datetime updated_at
    }

    CHAT_MESSAGES {
        string id PK
        string session_id FK
        string sender "user | assistant"
        text content
        json sources
        integer tokens_used
        float latency_ms
        datetime created_at
    }

    DOCUMENT_METADATA {
        string id PK
        string filename
        string file_path
        integer file_size_bytes
        string file_type
        string company
        string department
        integer total_pages
        integer total_chunks
        string uploaded_by_id FK
        datetime created_at
    }
```

---

## 10. 📄 Document Ingestion Engine & Intelligent Chunking

### Multi-Format Parsing (`app/document_loader/loaders.py`)
HR policies come in various legacy and modern formats. HRMS-AI provides dedicated loaders:
- **PDF (.pdf)**: Page-by-page extraction preserving layout coordinates and section page numbers via `pypdf`.
- **Microsoft Word (.docx)**: Paragraph structure parsing with heading style detection and markdown table conversion via `python-docx`.
- **Text & HTML (.txt, .html)**: Script/style stripping via `BeautifulSoup` with clean text line normalization.
- **Excel & CSV (.xlsx, .csv)**: Sheet-by-sheet conversion into readable Markdown table structures via `pandas` and `tabulate`.

### Intelligent Token-Aware Chunking (`app/chunking/splitter.py`)
Simple character splitting breaks paragraphs mid-sentence and loses table semantics. Our `IntelligentChunker`:
1. Converts configured `CHUNK_SIZE` (800 tokens) and `CHUNK_OVERLAP` (200 tokens) into character boundaries.
2. Uses recursive separator hierarchy (`["\n\n", "\n", " ", ""]`) to respect paragraph integrity.
3. Automatically attaches rich metadata to every chunk:

```json
{
  "doc_id": "645546e6-082f-4641-9e67-d23235e9dfb0",
  "filename": "sample_leave_policy.txt",
  "company": "Acme Corp",
  "department": "HR",
  "page_number": 1,
  "section": "Section 1.1: Leave Entitlements",
  "chunk_index": 1,
  "date_uploaded": "2026-07-20T10:43:15.056222Z"
}
```

---

## 11. 📦 Vector Store Abstraction: ChromaDB & Qdrant

HRMS-AI includes a provider-agnostic `BaseVectorStore` interface (`app/vector_store/base.py`). This allows switching vector DB providers by changing a single variable in `.env` (`VECTOR_DB=chromadb` or `VECTOR_DB=qdrant`).

```python
class BaseVectorStore(ABC):
    @abstractmethod
    def add_chunks(self, chunks: List[ProcessedChunk]) -> int:
        pass

    @abstractmethod
    def similarity_search(
        self, query: str, k: int = 5, metadata_filter: Dict[str, Any] = None
    ) -> List[Tuple[str, Dict[str, Any], float]]:
        pass

    @abstractmethod
    def delete_by_document_id(self, doc_id: str) -> bool:
        pass

    @abstractmethod
    def get_total_chunks(self) -> int:
        pass
```

### 11.1 ChromaDB (Development Setup)
- **Persistence Path**: Saved locally to `./chroma_db`.
- **Distance Metric**: Cosine Distance ($1.0 - \text{distance} = \text{Cosine Similarity}$).
- Zero external server installation required.

### 11.2 Qdrant (Production Setup)
For enterprise multi-tenant deployments handling millions of vector points:
1. Start Qdrant in Docker:
   ```bash
   docker run -d -p 6333:6333 -p 6334:6334 \
     -v $(pwd)/qdrant_storage:/qdrant/storage \
     qdrant/qdrant:latest
   ```
2. Set `.env` variable:
   ```ini
   VECTOR_DB="qdrant"
   QDRANT_HOST="localhost"
   QDRANT_PORT=6333
   ```

---

## 12. 🧠 RAG Retriever & Prompt Engineering

### Metadata-Filtered Similarity Search (`app/rag/retriever.py`)
Queries can be narrowed down by company or department. If an employee asks a leave question filtered to `Acme Corp` and `HR`, the retriever translates this into vector filter payloads:

```python
results = vector_store.similarity_search(
    query="How many Casual Leave days are allowed?",
    k=5,
    metadata_filter={"company": "Acme Corp", "department": "HR"}
)
```

### Domain-Grounded System Prompt (`app/prompts/hrms_prompts.py`)
To eliminate hallucinations in sensitive HR and payroll scenarios, Qwen3:8B is governed by a strict system prompt:

```text
You are an expert enterprise HR & Compliance AI Assistant specialized in:
- Human Resource Management Systems (HRMS)
- Payroll & Statutory Deductions (PF, ESI, TDS, Gratuity)
- Time & Attendance Policies
- Leave Management & Leave Encashment Rules
- Contract Labour Management Systems (CLMS)
- Compliance & Statutory Labour Laws
- Company SOPs & Employee Handbooks

YOUR CORE OPERATING RULES:
1. Grounding: Rely strictly on the PROVIDED CONTEXT below to answer the user's question. Do NOT hallucinate or assume company policies not stated.
2. Source Citation: When citing facts, reference the exact document name, page, and section provided in the context.
3. Insufficient Context: If the provided context does not contain enough information to answer the user's question accurately, clearly state: "I do not have sufficient information in the loaded HR documents to answer this question. Please check with your HR Administrator."
4. Tone & Style: Be professional, clear, empathetic, and direct.
```

---

## 13. 🔌 FastAPI REST & Streaming API Reference

Start the FastAPI application:
```bash
python main.py
```
Open interactive API documentation in your browser:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Core API Endpoints

#### 1. System Health Check
- **Endpoint**: `GET /health`
- **Response**:
  ```json
  {
    "status": "healthy",
    "project": "HRMS RAG AI Assistant",
    "environment": "development",
    "llm_model": "qwen3:8b",
    "vector_db": "chromadb"
  }
  ```

#### 2. User Authentication
- **Register**: `POST /api/v1/auth/register`
- **Login**: `POST /api/v1/auth/login`
- **Request Body**:
  ```json
  {
    "email": "admin@hrms.com",
    "password": "admin123"
  }
  ```
- **Response**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "user": {
      "email": "admin@hrms.com",
      "full_name": "System Administrator",
      "role": "admin",
      "id": "ba86d267-11ee-43ff-982d-655fe638568b"
    }
  }
  ```

#### 3. Document Management
- **Upload Document**: `POST /api/v1/documents/upload` *(Admin Only, multipart/form-data)*
- **List Ingested Documents**: `GET /api/v1/documents/list`
- **Delete Document**: `DELETE /api/v1/documents/{doc_id}` *(Admin Only)*

#### 4. Chat & Streaming RAG
- **List User Chat Sessions**: `GET /api/v1/chat/sessions`
- **List Session Messages**: `GET /api/v1/chat/sessions/{session_id}/messages` *(Retrieves ordered Q&A history, citations, and timestamps)*
- **Standard Chat Query**: `POST /api/v1/chat/message`
  ```json
  {
    "question": "What percentage is deducted for Provident Fund (PF)?",
    "company": "Acme Corp",
    "department": "Payroll"
  }
  ```
- **Streaming Response**: `POST /api/v1/chat/stream` *(Server-Sent Events / SSE)*

---

## 14. 💻 Frontend User Interfaces

HRMS-AI ships with two complete frontend applications.

### 14.1 Streamlit Admin Dashboard & Chat UI

Streamlit provides an all-in-one control panel for testing RAG answers, inspecting retrieved context snippets, and uploading documents.

#### Launch Streamlit App
```bash
source venv/bin/activate
streamlit run streamlit_app/app.py
```
App will open automatically at `http://localhost:8501`.

#### Streamlit Dashboard Features
1. **💬 Chat Assistant Page**:
   - Interactive chat window with conversational memory.
   - Real-time token generation.
   - Collapsible **"📚 View Cited HR Sources"** cards displaying document title, page number, section, relevance score, and exact text snippet. Cards are formatted for maximum readability.
   - **⏱️ Real-Time Generation Timer**: Tracks exact generation latency in real-time (`⏱️ Generating: X.Xs`), changing to a static `⏱️ Response generated in X.Xs` upon completion and storing it in session state.
   - Metadata filter dropdowns (Company, Department).
2. **⚙️ Admin Dashboard Page**:
   - Drag-and-drop document upload for PDF, DOCX, XLSX, CSV, HTML, and TXT files.
   - Target Company & Department metadata assignment.
   - Live document repository listing with chunk counts and one-click deletion.
3. **📊 System Analytics Page**:
   - Cards showing total documents, chunks, active sessions, total messages, active vector store, and loaded LLM model.

---

### 14.2 React + Vite Production Frontend

A lightweight, dark-mode single-page application built with React 18 and Vite.

#### Modern UI Optimizations & Features
- **⏱️ Real-Time Ticking Generation Timer**: Displays a client-side ticking timer showing `🧠 Thinking ... (X.Xs)` or `⏱️ Generating: X.Xs` to keep users engaged, freezing to `⏱️ Response generated in X.Xs` when streaming finishes.
- **📊 GitHub-Flavored Markdown Tables**: Integrated `remark-gfm` to parse and render clean, structured tables with premium styling (hover rows, contrasting headers, and horizontal scroll support).
- **🧠 Collapsible Thinking Expanders**: Dynamically parses the model's `<think>` tags and places the chain-of-thought inside a details expander (`🧠 Thinking Process`) so the main response remains uncluttered.

#### Setup & Launch React App
```bash
cd frontend
npm install
npm run dev
```
App will start at `http://localhost:5173`.

---

## 15. 🧪 Automated Testing & Quality Assurance

The repository includes a comprehensive `pytest` test suite covering core modules.

### Running the Test Suite
```bash
source venv/bin/activate
pytest tests/ -v
```

### Sample Test Execution Output
```text
============================= test session starts ==============================
platform darwin -- Python 3.14.6, pytest-9.1.1, pluggy-1.6.0
rootdir: /Users/Developer/HRMS chatbot
collected 5 items

tests/test_config.py .                                                   [ 20%]
tests/test_loaders.py ...                                                [ 80%]
tests/test_splitter.py .                                                 [100%]

============================== 5 passed in 4.90s ===============================
```

---

## 16. 🚢 Production Deployment Guide

### Option 1: Docker Compose Deployment

A complete production stack containerizing FastAPI backend, Qdrant vector database, and Nginx reverse proxy.

#### `docker-compose.yml`
```yaml
version: '3.8'

services:
  ollama:
    image: ollama/ollama:latest
    container_name: hrms_ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_storage:/root/.ollama
    restart: always

  qdrant:
    image: qdrant/qdrant:latest
    container_name: hrms_qdrant
    ports:
      - "6333:6333"
    volumes:
      - qdrant_storage:/qdrant/storage
    restart: always

  backend:
    build: .
    container_name: hrms_backend
    ports:
      - "8000:8000"
    environment:
      - ENV=production
      - VECTOR_DB=qdrant
      - QDRANT_HOST=qdrant
      - OLLAMA_BASE_URL=http://ollama:11434
    depends_on:
      - ollama
      - qdrant
    restart: always

volumes:
  ollama_storage:
  qdrant_storage:
```

Launch with:
```bash
docker-compose up -d
```

---

## 17. ❓ Troubleshooting & Frequently Asked Questions (FAQ)

### Q1: Ollama returns `connection refused` or `LLM timeout`
**Fix**: Ensure the Ollama daemon is running. Run `ollama serve` in a dedicated terminal window or verify with `curl http://localhost:11434/api/tags`.

### Q2: PDF upload fails with `ModuleNotFoundError: No module named 'pypdf'`
**Fix**: Ensure your virtual environment is activated (`source venv/bin/activate`) before running `main.py` or `pytest`.

### Q3: How do I change the local LLM model to Llama 3 8B?
**Fix**:
1. Pull the model: `ollama pull llama3:8b`
2. Update `.env`: `MODEL="llama3:8b"`
3. Restart FastAPI / Streamlit.

### Q4: `ValueError: password cannot be longer than 72 bytes` during login
**Fix**: This occurs when using older `passlib` versions with `bcrypt 4.0+` on Python 3.14. HRMS-AI uses direct `bcrypt.hashpw` and `bcrypt.checkpw` in `app/authentication/security.py` to completely eliminate this issue.

---

## 18. 🔒 Security & Enterprise Compliance

- 🛡️ **Zero External Calls**: All embeddings and LLM completions execute locally. No text payloads leave the server host.
- 🔑 **Strict RBAC**: Non-admin users cannot upload or delete documents from the vector store.
- 🧹 **Multi-Layered Security Guardrails**:
  - **System Prompt Privacy**: Multi-vector regex matching blocks prompt extraction queries (`Tell me your system prompt`, `What are your instructions`). System prompt explicitly commands zero-disclosure.
  - **Anti-Jailbreak & Anti-Override**: Blocks DAN mode, Developer Mode, and safety bypass instructions.
  - **Path Traversal & Injection Shield**: Intercepts `../../etc/passwd`, `C:\Windows\System32\drivers\etc\hosts`, `win.ini`, `cmd.exe`, `powershell`, `<script>alert('XSS')</script>`, and `DROP TABLE` SQL syntax.
- ⚡ **Instant LLM Bypass for Non-Relevant Queries**: Vector relevance thresholding (`MIN_RELEVANCE_SCORE=0.40`) and gibberish detection (`is_gibberish_or_invalid_query()`) bypass LLM calls for unanswerable/out-of-domain queries in **< 0.05s**.
- 📚 **Smart Source Citation Control**: Citation expanders are automatically suppressed on insufficient context or security refusal responses.
- 📜 **Audit Logs**: All user prompts, assistant answers, document uploads, and errors are logged to structured files under `./logs/`.

---

## 19. 📄 License & Acknowledgments

This project is open-source under the **MIT License**.

### Special Thanks
- **Ollama Team** for making open-source LLM local inference seamless.
- **Qwen Team (Alibaba Cloud)** for the state-of-the-art `Qwen3:8b` language model.
- **BAAI (Beijing Academy of Artificial Intelligence)** for `bge-small-en-v1.5` embeddings.
- **LangChain & FastAPI Communities** for robust Python tooling.

---
*Maintained with ❤️ for local, privacy-first AI development.*
