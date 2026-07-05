# Phase 1 and Phase 2 Explanation

This file explains the current implementation of the trading analyst project in simple terms.
It will be updated in the future as the project grows.

---

## Overview

The project is being built in steps:

- Phase 1 = setup the foundation
- Phase 2 = build a local research and retrieval system

The goal is to make the agent able to:
1. look at a stock ticker,
2. collect relevant information,
3. search that information,
4. use it to make a decision.

---

## Phase 1: Foundation Setup

Phase 1 is about creating the base structure of the project.

### 1. config.py
This file loads environment variables from the .env file.

It is responsible for reading values such as:
- Alpaca API keys
- Anthropic API key
- News API key

In simple terms:
- it gives the app the credentials it needs later.

### 2. watchlist.py
This file contains the list of stock tickers the system will monitor.

Example:
- AAPL
- MSFT
- GOOGL
- AMZN
- NVDA

In simple terms:
- this is the watchlist of companies the agent will research.

### 3. main.py
This file creates the first simple FastAPI app.

It currently has a basic health endpoint:
- /health

In simple terms:
- this is the starting web API for the project.

---

## Phase 2: RAG Layer

Phase 2 is the most important part so far because it gives the agent a way to remember and search information.

This is the research memory of the system.

### 1. rag/ingest.py
This file is responsible for collecting information and storing it.

It does three main jobs:

1. Set up a local document storage system
   - it creates a folder for stored data
   - it prepares a text embedding setup

2. Split long text into smaller chunks
   - the code breaks large text into smaller pieces so retrieval becomes easier

3. Ingest information for each ticker
   - it tries to pull recent news using NewsAPI
   - it tries to pull filing-related context from SEC data
   - if the APIs fail, it uses offline sample text instead

In simple terms:
- this file gathers research content and saves it into a searchable memory.

### 2. rag/retriever.py
This file is responsible for searching the stored information.

When the system asks a question like:
- "What recent information do we have about AAPL?"

it will:
- load the stored documents,
- filter them by the ticker,
- find the most relevant chunks,
- return the results.

In simple terms:
- this is the part that retrieves the right context for a ticker.

### 3. rag/store.py
This file acts as a fallback local storage system.

It lets the project save documents even if the full Chroma setup is not available.

It supports:
- saving new documents
- searching stored documents
- counting how many documents exist

In simple terms:
- this is a simple backup database for the research data.

---

## Simple Flow Diagram

```mermaid
flowchart TD
    A[Start with a ticker] --> B[Load watchlist]
    B --> C[Ingest news and filing context]
    C --> D[Split text into chunks]
    D --> E[Store chunks in local vector / document store]
    E --> F[Retrieve relevant chunks for that ticker]
    F --> G[Send context to the agent]
    G --> H[Agent makes a trading decision]
```

---

## What the flow means

1. A ticker such as AAPL is chosen.
2. The system collects news and filing-related information for that ticker.
3. That information is broken into smaller pieces.
4. These pieces are stored in memory.
5. Later, the retriever searches that memory for the most relevant content.
6. The agent uses that context to reason and decide.

---

## Very simple mental model

Think of the project like this:

- Phase 1 = setting up the workspace and defining the stocks to watch
- Phase 2 = building a research notebook that the agent can search later

So the agent does not just guess.
It first gathers information and then uses that information to make decisions.

---

## Current status

So far, the project has:
- a basic app skeleton,
- a stock watchlist,
- a local information ingestion pipeline,
- a retrieval layer for finding relevant text.

This is the foundation for the later trading decision logic.

---

## File-by-file glossary

### [config.py](config.py)
Purpose: loads environment variables and configuration values.

Why it matters:
- it connects the app to required API credentials.
- it keeps secrets out of the main code.

### [watchlist.py](watchlist.py)
Purpose: stores the list of stocks to monitor.

Why it matters:
- this defines the universe of companies the agent will analyze.

### [main.py](main.py)
Purpose: starts the FastAPI application and exposes a health endpoint.

Why it matters:
- it gives the project a basic web interface and entry point.

### [rag/ingest.py](rag/ingest.py)
Purpose: collects, chunks, and stores research content for each ticker.

Why it matters:
- this is the data collection step of the RAG pipeline.
- it turns raw information into searchable knowledge.

### [rag/retriever.py](rag/retriever.py)
Purpose: searches the stored knowledge for the most relevant chunks for a given ticker and query.

Why it matters:
- this is the retrieval step of the RAG pipeline.
- it helps the agent use relevant context instead of working blindly.

### [rag/store.py](rag/store.py)
Purpose: provides a simple local fallback storage system for documents.

Why it matters:
- it ensures the project can still function even if the full vector store setup is unavailable.

---

## Interview-ready version

Here is a short version that can be used in a project presentation or interview:

This project currently implements the first two stages of an LLM-powered trading analyst. In Phase 1, I set up the foundation of the application by configuring environment variables, defining a watchlist of stocks, and creating a basic FastAPI health endpoint. In Phase 2, I built a simple RAG pipeline that gathers information about each ticker, splits it into smaller chunks, stores it in a local knowledge base, and retrieves the most relevant context when needed. The system is designed so that future trading decisions can be made using both market data and retrieved research context rather than relying on the model alone.

### Project summary in one line
A ticker is selected, relevant news and filing context are ingested and stored, the system retrieves the best matching information, and that context becomes the basis for later agent reasoning and trading decisions.
