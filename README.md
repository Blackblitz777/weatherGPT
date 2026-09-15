# Title: WeatherGPT — Multilingual Agricultural Weather Assistant

A FastAPI-backed, Streamlit-fronted Retrieval-Augmented Generation (RAG) system for weather and crop-risk advisory. Built with Python, Groq's GPT-OSS models, ChromaDB retrieval, a deterministic risk engine, and multilingual (Indic-language) translation. The system takes a weather query in any supported language, understands intent via an LLM-based parser (with a rule-based fallback), retrieves live weather and agricultural knowledge, assesses hazard risk deterministically, and generates a grounded, translated response.

---

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red?logo=streamlit)
![Groq](https://img.shields.io/badge/Groq-GPT--OSS-orange)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-blue)
![IndicTrans2](https://img.shields.io/badge/IndicTrans2-Multilingual-purple)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Abstract

This project implements a weather and agricultural-advisory question-answering system using the Retrieval-Augmented Generation (RAG) architecture, purpose-built for multilingual users. It is powered by Groq's hosted GPT-OSS models (20B for generation, 120B for query understanding).

The system accepts a natural-language query in any supported Indic language, detects the language, and translates it to English. An LLM-based parser (`groq_parser.py`) extracts structured intent — location, date, weather parameter, crop, and hazard — falling back to a deterministic rule-based `WeatherQueryParser` if the LLM call fails. Live weather data is fetched and passed through a deterministic risk engine that classifies hazard severity without relying on the LLM. Relevant agricultural and climatological knowledge is retrieved from three separate ChromaDB collections (general knowledge, historical Hyderabad weather, and forecast data) using semantic embeddings. The weather data, risk assessment, and retrieved context are combined into a grounded prompt for Groq, which generates a response constrained to never invent measurements or contradict the deterministic risk output. If a requested crop/hazard pair isn't in the curated advisory database, the system falls back to LLM-generated advisory instead of failing. The final response, along with all structured fields, is translated back into the user's original language and returned.

This project demonstrates core RAG concepts including semantic retrieval, deterministic-plus-generative hybrid reasoning, multilingual translation pipelines, structured query parsing with LLM fallback, and grounded prompt construction to prevent hallucinated weather claims.

---

## Key Concepts Demonstrated

- Retrieval-Augmented Generation (RAG) over multiple domain-specific collections
- Semantic Vector Retrieval (ChromaDB, default ONNX MiniLM embeddings)
- Deterministic Risk Assessment decoupled from the LLM
- LLM-based Query Understanding with Rule-Based Fallback
- Grounded Prompting to Prevent Hallucinated Weather Data
- Multilingual Translation (Indic ↔ English) via IndicTrans2
- Language Detection
- Curated-Database-First, LLM-Fallback Advisory Generation
- Batched Output Translation for Latency Reduction
- Environment Variable Management
- Modular Python Pipeline Design (backend/app + nlp + translation + weather packages)

---

## System Workflow

```text
┌──────────────────────┐
│   User Query (any    │
│   supported language) │
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  Language Detection   │
│  (detect_language)    │
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│ Translate to English  │
│ (IndicTrans2)         │
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  Query Understanding  │
│ Groq 120B parser  ──┐ │
│ (fallback: rule-      │
│  based WeatherQuery   │
│  Parser)              │
└──────────┬───────────┘
           ↓
┌──────────────────────┐        ┌───────────────────────┐
│   Weather Data Fetch  │        │  RAG Retrieval (Chroma)│
│   (weather_service)   │        │  knowledge / historical/│
└──────────┬───────────┘        │  forecast collections  │
           ↓                    └───────────┬─────────────┘
┌──────────────────────┐                    │
│ Deterministic Risk    │                    │
│ Engine (risk_engine)  │                    │
└──────────┬───────────┘                    │
           ↓                                ↓
┌────────────────────────────────────────────────┐
│     Crop Advisory (DB match, else LLM-gen)      │
└──────────────────────┬───────────────────────────┘
                        ↓
┌──────────────────────────────────┐
│  Groq 20B — Grounded Generation  │
│  (weather + risk + advisory +    │
│   RAG context → response)        │
└──────────────────┬───────────────┘
                    ↓
┌──────────────────────────────────┐
│ Batched Translation back to      │
│ user's original language         │
└──────────────────┬───────────────┘
                    ↓
┌──────────────────────────────────┐
│   Final Response + Structured    │
│   Fields returned to frontend    │
└──────────────────────────────────┘
```

---

## Project Structure

```text
WeatherGPT77/
│
├── backend/
│   ├── app/
│   │   ├── main.py                 ← FastAPI app, endpoints, orchestration
│   │   ├── config.py                ← Env-driven configuration
│   │   ├── database.py              ← Query logging (SQLite)
│   │   ├── models.py                ← Pydantic request/response schemas
│   │   ├── weather_service.py       ← Live weather data fetching
│   │   ├── risk_engine.py           ← Deterministic hazard risk assessment
│   │   ├── rag_engine.py            ← ChromaDB retrieval (3 collections)
│   │   ├── llm_service.py           ← Groq generation + crop advisory
│   │   ├── groq_parser.py           ← LLM-based query understanding
│   │   └── translation_service.py   ← Translation orchestration
│   ├── scripts/
│   │   ├── load_historical_data.py  ← Loads historical temperature dataset
│   │   └── load_forecast_data.py    ← Refreshes forecast Chroma collection
│   ├── data/                        ← Chroma store, SQLite DB, historical CSV
│   └── .env.example
│
├── nlp/
│   ├── query_parser.py              ← Rule-based fallback parser
│   └── language_detector.py         ← Language detection
│
├── translation/
│   ├── indic_to_english.py
│   ├── english_to_indic.py
│   └── languages.py
│
├── weather/
│   ├── weather_api.py
│   └── response_generator.py
│
├── Frontend_UI_patched_multilingual.py  ← Primary Streamlit UI
├── weathergpt_app_backend_connected.py  ← Alternate Streamlit UI
├── weathergpt_cli.py                    ← Standalone CLI test harness
├── requirements.txt
├── .gitignore
├── .python-version
└── README.md
```

### File Description

- **backend/app/main.py** — Core FastAPI orchestration: startup model loading, endpoints, request pipeline (detect → translate → parse → fetch → assess → retrieve → generate → translate).
- **backend/app/groq_parser.py** — LLM-based (Groq 120B) structured query parser; primary path for intent extraction.
- **backend/app/rag_engine.py** — Manages three ChromaDB collections (knowledge, historical, forecast) using semantic embeddings and a tuned relevance threshold.
- **backend/app/risk_engine.py** — Deterministic, non-LLM hazard risk classification so the model can't contradict ground truth.
- **backend/app/llm_service.py** — Groq client, grounded response generation, and LLM-fallback crop advisory generation.
- **backend/app/translation_service.py** — Batches and orchestrates Indic ↔ English translation of all response fields.
- **backend/scripts/** — Data-loading utilities for historical and forecast Chroma collections.
- **nlp/query_parser.py** — Deterministic fallback parser used if the Groq parser call fails.
- **Frontend_UI_patched_multilingual.py** — Primary Streamlit chat interface, multilingual.
- **weathergpt_cli.py** — Standalone CLI for exercising the pipeline without the API/UI layer.
- **.env.example** — Template for `GROQ_MODEL`, `GROQ_API_KEY`, `TRANSLATION_PROVIDER`.

---

## Technologies Used

### Frontend
- Streamlit

### Backend
- Python
- FastAPI + Uvicorn
- Groq API (GPT-OSS 20B generation, GPT-OSS 120B query parsing)
- ChromaDB (semantic vector retrieval, default ONNX MiniLM embeddings)
- IndicTrans2 (`indictranstoolkit`, `transformers`) — Indic ↔ English translation
- Pandas — historical weather dataset handling
- SQLite — query logging
- Pydantic — request/response validation
- python-dotenv — environment variable management

### AI Models
- GPT-OSS 20B (via Groq) — grounded response generation
- GPT-OSS 120B (via Groq) — structured query understanding
- IndicTrans2 — multilingual translation

---

## Features

- Multilingual query support with automatic language detection
- LLM-based query understanding with deterministic rule-based fallback
- Deterministic hazard risk engine, decoupled from LLM output
- Semantic RAG retrieval across three domain-specific collections
- Grounded generation — the LLM is constrained to never invent weather measurements, probabilities, or warnings
- Curated crop-advisory database with LLM-generated fallback for unlisted crop/hazard pairs
- Batched output translation for reduced latency
- Query logging via SQLite
- Performance timing instrumentation (`⏱` logs) across weather fetch, RAG retrieval, and generation
- Standalone CLI for pipeline testing outside the API/UI
- Historical (1951–2024) and forecast data loaders for Chroma

---

## Installation

### Clone the Repository

```bash
git clone https://github.com/<your-org>/WeatherGPT77.git
cd WeatherGPT77
```

### Create a Virtual Environment

```bash
python -m venv venv
```

### Activate the Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

Linux / WSL:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` and set:

```env
GROQ_MODEL="openai/gpt-oss-20b"
GROQ_API_KEY=your_api_key_here
TRANSLATION_PROVIDER="indictrans2"
```

### Run the Backend

```bash
uvicorn backend.app.main:app --reload
```

### Run the Frontend

In a second terminal:

```bash
streamlit run Frontend_UI_patched_multilingual.py
```

For a non-default backend address:

```bash
WEATHERGPT_BACKEND_URL=http://localhost:8000 \
streamlit run Frontend_UI_patched_multilingual.py
```

---

## Usage

### Web UI (Streamlit)
1. Run the backend (`uvicorn backend.app.main:app --reload`).
2. Run `streamlit run Frontend_UI_patched_multilingual.py`.
3. Ask a weather or crop-risk question in any supported language.
4. The system detects language, understands intent, fetches weather, assesses risk, retrieves relevant knowledge, and generates a grounded, translated response.

### CLI
```bash
python weathergpt_cli.py
```
Runs the pipeline standalone for quick testing without the API/UI layer.

### Data Utilities
Refresh the forecast Chroma collection:
```bash
python -m backend.scripts.load_forecast_data
```
Load the historical temperature dataset:
```bash
python -m backend.scripts.load_historical_data
```

---

## Learning Outcomes

This project helped demonstrate:

- RAG Pipeline Architecture across multiple domain-specific vector collections
- Semantic Embedding Retrieval with ChromaDB
- Hybrid Deterministic + Generative Reasoning (risk engine vs. LLM)
- LLM API Integration with Groq, including primary/fallback parsing strategies
- Multilingual NLP Pipeline Design (detection, translation, batched re-translation)
- Grounded Prompt Engineering to prevent hallucinated factual claims
- Curated-database-first, generative-fallback advisory design
- Python Modular Pipeline Design across backend/app + nlp + translation + weather packages
- Performance Profiling and Latency Instrumentation

---

## Design Decisions

### Why a Deterministic Risk Engine Instead of LLM-Only Reasoning?

Weather hazard classification is intentionally handled by a separate, non-LLM `risk_engine.py` rather than left to the language model.

**Advantages:**
- Risk levels are reproducible and auditable, not subject to LLM variance
- The LLM is explicitly instructed never to contradict this deterministic output
- Keeps safety-critical classification out of a probabilistic component

**Known Limitation:**
- The risk engine only reasons over the parameters it's explicitly coded for; genuinely novel hazard patterns require code changes, not just prompt updates

### Why LLM Parsing With a Rule-Based Fallback, Rather Than One or the Other?

Query understanding uses Groq 120B first (`groq_parser.py`) for flexibility across varied phrasing, but falls back to the original deterministic `WeatherQueryParser` if the API call fails.

**Advantages:**
- Handles a much wider range of natural phrasing than rules alone
- Remains available (degraded but functional) if Groq is unreachable

**Known Limitation:**
- Two parsers means two code paths to maintain and keep behaviorally consistent

---

## Planned Improvements

- Migrate the RAG layer to LangChain for cleaner retriever abstraction and easier component swapping
- Replace SQLite with PostgreSQL for query logging
- Containerize backend, frontend, and Postgres with Docker / docker-compose
- Deploy to Railway, with persistent volume handling for the Chroma store
- Async database access (SQLAlchemy async / asyncpg) to match FastAPI's async model
- Redis caching for repeated weather/RAG queries
- Structured logging in place of ad-hoc print-based timing
- Revisit frontend framework choice once concrete UI/UX requirements exceed what Streamlit offers

---

## Third-Party Licenses

- [IndicTrans2](https://github.com/AI4Bharat/IndicTrans2) by AI4Bharat — used via `indictranstoolkit` for Indic ↔ English translation.
- [ChromaDB](https://github.com/chroma-core/chroma) — MIT License.

---

## Author

Developed by Team Syntax Syndicate(Karthikeya and Co.) as part of self-directed AI Engineering learning and hackathon project work.