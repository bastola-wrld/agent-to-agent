# A2A E-Commerce Platform

A multi-agent AI platform where specialized agents talk to each other autonomously to solve e-commerce problems in real time. Powered by RAG (LlamaIndex + ChromaDB) and Llama3 via Ollama.

## Monorepo Structure

* **backend/**: FastAPI, SQLAlchemy, WebSockets, LlamaIndex, ChromaDB.
* **frontend/**: React, TailwindCSS, Zustand, Vite.
* **infra/**: Infrastructure and deployment configs.
* **tests/**: Global test suite.
* **docs/**: Documentation.

## Prerequisites

1. Install [Ollama](https://ollama.ai/) and start it.
2. Pull the required models:
   ```bash
   ollama pull llama3
   ollama pull nomic-embed-text
   ```
3. Install [uv](https://github.com/astral-sh/uv) for Python dependency management.

## Running Locally

### Backend
Dependencies are managed via `uv`. Ensure you have Python 3.12 installed.
```bash
uv run python backend/seed.py
uv run uvicorn backend.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Running with Docker
```bash
docker compose up -d --build
```
*Note: Make sure Ollama is running on your host machine before starting the containers.*

## Test Scenarios
1. "Customer Alice's order has not arrived and tracking shows in transit for 5 days"
2. "Payment failed twice for order 42, customer is frustrated"
3. "Wireless Headphones stock is running out, what should we do"
4. "Customer wants to return a Laptop Pro X they bought 10 days ago"
5. "Smartphone Ultra is out of stock but 3 orders just came in"
