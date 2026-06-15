# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

RAG-DocTalk is a RAG-based intelligent document Q&A web application. Users upload PDF/TXT documents, which are chunked, vectorized, and stored. Users then interact via a chat interface to ask questions about the documents — the system retrieves relevant passages and calls an LLM to generate answers with source citations.

## Architecture (Planned)

Three-panel UI layout inspired by Google NotebookLM / Open Notebook:

- **Source** — document/text source management panel. Handles file upload (PDF/TXT), manual text input, and web search as knowledge sources.
- **Community** — chat/conversation panel. Multi-turn Q&A with context scoped to a single document; supports creating new conversations.
- **Studio** — multi-modal output panel. Houses options for generating audio, video, mind maps, PPT files, and the generated file library.

Core RAG pipeline: `Upload → Parse → Chunk → Embed → Store → Retrieve → Generate`

- Document parsing: PDF (via PyMuPDF/pdfplumber) and TXT extraction
- Text chunking: Fixed-size (≈500 chars) with overlap
- Embedding model: OpenAI `text-embedding-3-small` or local `BAAI/bge-small-zh`
- Vector store: Chroma / FAISS / Milvus Lite
- LLM generation: context-augmented prompt with Top-K retrieved chunks, returning answers + cited source snippets with highlighting
- Conversation history: scoped per-document (no cross-document context), user can create new conversations
- Multi-modal generation: audio, video, mind map, PPT outputs

## Tech Stack (to be decided)

Backend: Python (FastAPI or Flask) as the primary RAG/LLM orchestration layer.
Frontend: Modern web framework (React/Vue/Next.js).
Vector DB: Chroma (lightweight, Python-native) recommended for development; FAISS or Milvus Lite for production.
Embeddings: OpenAI `text-embedding-3-small` or local `BAAI/bge-small-zh` via sentence-transformers.
LLM: OpenAI-compatible API or local model.

## Project Status

**Pre-development.** Only the README exists. No code, no dependencies, no directory structure yet. The first task should be project scaffolding and tech stack finalization.
