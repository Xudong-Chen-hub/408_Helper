# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

RAG-DocTalk is a RAG-based intelligent document Q&A web application. Users upload PDF/DOCX/TXT documents, which are chunked, vectorized, and stored in ChromaDB. Users then interact via a chat interface to ask questions about the documents — the system retrieves relevant passages and calls DeepSeek V4 Pro via OpenAI-compatible SDK to generate answers with inline source citations.

## Architecture

Three-panel UI layout inspired by Google NotebookLM:

- **Source** (left panel) — document/text source management. File upload (drag-drop + click), web search, manual text input.
- **Community** (center panel) — multi-turn Q&A chat with SSE streaming, Markdown rendering, inline citation popovers.
- **Studio** (right panel) — multi-modal output: podcast audio (Edge-TTS), mind map (Markmap-style tree), PPT export.

Core RAG pipeline: `Upload → Parse → Chunk → Embed → Store → Retrieve → Generate`

## Tech Stack (Finalized)

| Layer | Technology |
|-------|-----------|
| Frontend framework | Vue 3 + TypeScript (Composition API, SFC) |
| Frontend UI | Tailwind CSS 4 + shadcn-vue (reka-ui) |
| State management | Pinia |
| Routing | Vue Router 5 (history mode) |
| Markdown rendering | marked (v18) |
| Icons | Lucide Vue + inline SVG |
| Backend framework | Python FastAPI (async, uvicorn) |
| ORM | SQLAlchemy 2.0 (declarative, SQLite) |
| Vector DB | ChromaDB (persistent client, one collection per document) |
| Embedding model | Qwen/Qwen3-Embedding-4B via SiliconFlow API (OpenAI-compatible) |
| LLM | DeepSeek (model: `deepseek-chat`, via OpenAI-compatible SDK) |
| Document parsing | PyMuPDF (PDF), python-docx (Word), built-in (TXT) |
| Text chunking | Built-in recursive splitter (500 chars + 50 overlap), **no langchain dependency** |
| Auth | PBKDF2-SHA256 password hashing + JWT (7-day expiry) |
| TTS | Edge-TTS (`zh-CN-XiaoxiaoNeural`, free, no API key) |
| Mind map | LLM-generated JSON tree → recursive Vue component |
| PPT | Mock placeholder (not yet implemented) |
| Web search | Mock placeholder (not yet implemented) |

## Project Structure

```
RAG-DocTalk/
├── backend/
│   ├── run.py                      # uvicorn launcher (port 8000, reload)
│   ├── requirements.txt            # Python dependencies
│   ├── .env                        # API keys & config (git-ignored)
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, router registration
│   │   ├── config.py               # Settings from env vars (Settings dataclass)
│   │   ├── api/
│   │   │   ├── auth.py             # POST /api/auth/register, /api/auth/login
│   │   │   ├── documents.py        # CRUD /api/documents/*, /api/sources/text, /api/sources/search
│   │   │   ├── conversations.py    # CRUD /api/conversations/*, /api/chat/{id}/messages
│   │   │   ├── chat.py             # POST /api/chat/ask (SSE stream), /api/chat/ask-sync
│   │   │   └── studio.py           # POST /api/studio/generate (audio/mindmap/ppt)
│   │   ├── core/
│   │   │   ├── parser.py           # PDF (PyMuPDF), DOCX (python-docx), TXT extraction
│   │   │   ├── chunker.py          # Recursive text splitter: 500-char chunks, 50-char overlap
│   │   │   ├── embedder.py         # OpenAI-compatible embedding API wrapper
│   │   │   ├── llm.py              # DeepSeek chat client (stream + non-stream)
│   │   │   ├── audio.py            # LLM podcast script → Edge-TTS → MP3
│   │   │   └── mindmap.py          # LLM → JSON tree → validation
│   │   ├── services/
│   │   │   └── rag_service.py      # RAG pipeline: index, retrieve, build prompt, parse citations
│   │   ├── models/
│   │   │   ├── document.py         # Document + Source ORM models
│   │   │   ├── user.py             # User ORM model
│   │   │   ├── conversation.py     # Conversation + Message ORM models
│   │   │   ├── studio_task.py      # StudioTask ORM model
│   │   │   └── schemas.py          # Pydantic request/response schemas
│   │   └── db/
│   │       ├── sqlite.py           # SQLAlchemy engine, session, init_db()
│   │       ├── chroma.py           # ChromaDB persistent client singleton
│   │       └── file_store.py       # Upload/generated file I/O helpers
│   ├── static/audio/               # Generated MP3 files (served via StaticFiles)
│   ├── uploads/                    # Uploaded documents (git-ignored)
│   └── chroma_data/                # ChromaDB vectors (git-ignored)
├── frontend/
│   ├── index.html                  # App shell
│   ├── vite.config.ts              # Vite config, proxy /api → localhost:8000
│   ├── package.json                # Vue 3, Pinia, Tailwind 4, shadcn-vue, marked, etc.
│   └── src/
│       ├── main.ts                 # createApp + Pinia + Router
│       ├── App.vue                 # Router view with page transition
│       ├── style.css               # Brand design tokens (light/dark), fonts, animations
│       ├── router/index.ts         # Routes: / (landing) → /notes → /work/:noteId
│       ├── views/
│       │   ├── Landing.vue         # Hero page with rain physics canvas, feature sections
│       │   ├── Notes.vue           # Note card grid, sidebar nav, login/register modals
│       │   └── Work.vue            # Three-panel workbench with drag-to-resize dividers
│       ├── components/
│       │   ├── work/
│       │   │   ├── SourcePanel.vue     # Source management (upload, search, processing)
│       │   │   ├── CommunityPanel.vue  # Chat (SSE stream, markdown, citations)
│       │   │   ├── StudioPanel.vue     # Multi-modal tools (audio, mindmap, PPT)
│       │   │   ├── AddSourceModal.vue  # "Add source" modal (search/upload/paste)
│       │   │   └── MindmapTree.vue     # Recursive mind map renderer
│       │   ├── LoginModal.vue          # Login modal (canvas particle animation)
│       │   ├── RegisterModal.vue       # Register modal (same particle engine)
│       │   ├── SunriseOverlay.vue      # Page transition green glow overlay
│       │   ├── Toast.vue               # Global toast notification component
│       │   └── ui/                     # shadcn-vue components (Button, Card, Dialog, Input)
│       ├── stores/
│       │   ├── auth.ts             # JWT auth (login/register/logout, localStorage)
│       │   ├── prefs.ts            # Language (zh-CN/en/ja/ko), font size
│       │   └── transition.ts       # Page transition glow animation state
│       ├── api/
│       │   ├── client.ts           # Fetch wrapper + SSE streaming parser + file upload
│       │   ├── documents.ts        # Document API types & methods
│       │   ├── conversations.ts    # Conversation + Chat API types & methods
│       │   └── studio.ts           # Studio API types & methods
│       ├── composables/
│       │   └── useToast.ts         # Global toast state management
│       └── lib/
│           └── utils.ts            # cn() utility (clsx + tailwind-merge)
├── .vscode/
│   ├── launch.json                 # Debug config: Python FastAPI debugger
│   └── tasks.json                  # Tasks: start frontend, backend, or both in parallel
├── .env.example                    # Template for required env vars
├── CLAUDE.md                       # This file
├── README.md                       # Project documentation (Chinese)
├── PRODUCT.md                      # Product scene description
├── Landing_Page.md                 # Landing page design spec
├── core_work.md                    # Core work page design spec (detailed)
├── note_manage.md                  # Note management page design spec
└── work.md                         # UI element breakdown notes
```

## Key Architectural Decisions

1. **No LangChain** — the chunker is a pure Python recursive splitter. Avoids heavy dependency footprint.
2. **ChromaDB** — Python-native, zero-config persistent client. One collection per document (`doc_{id}`).
3. **Chunking**: 500 chars + 50 overlap, priority-based separators: `\n\n` → `\n` → `。` → `.` → `！` → `？` → `；` → `，` → ` ` → `""` (hard split).
4. **Embedding API**: OpenAI-compatible (SiliconFlow hosting Qwen3-Embedding-4B). No local model, zero torch dependencies.
5. **DeepSeek SDK path**: Uses OpenAI-compatible `openai` Python package pointed at `https://api.deepseek.com`.
6. **Citation mechanism**: Each chunk records `char_start`/`char_end`. LLM asked to tag assertions with `[N]`. Backend parses `[N]` back to chunk metadata. Frontend renders inline clickable citation badges that pop up source text.
7. **Conversation context**: Per-document isolation, 10-message sliding window history.
8. **Hallucination defense**: (a) System prompt mandates source tagging; (b) Low temperature (0.2); (c) Backend verifies citation indices exist.
9. **Text chunking overlap**: 50-char overlap prevents information from falling on chunk boundaries.
10. **Password hashing**: PBKDF2-SHA256, 32-byte random salt, 100,000 iterations. (bcrypt listed in requirements.txt but not used.)
11. **Frontend panels**: rAF-throttled drag-to-resize dividers, localStorage width persistence, collapsible (Ctrl+[/] shortcuts).

## API Routes Summary

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/auth/register` | Register new user |
| `POST` | `/api/auth/login` | Login, get JWT token |
| `POST` | `/api/documents/upload` | Upload PDF/DOCX/TXT |
| `GET` | `/api/documents` | List user's documents |
| `GET` | `/api/documents/{id}` | Get single document |
| `PATCH` | `/api/documents/{id}` | Rename document |
| `DELETE` | `/api/documents/{id}` | Delete document + vectors |
| `POST` | `/api/sources/text` | Add manual text source |
| `POST` | `/api/sources/search` | Web search (MOCK) |
| `POST` | `/api/conversations` | Create new conversation |
| `GET` | `/api/conversations?doc_id=` | List conversations |
| `GET` | `/api/conversations/{id}` | Get conversation detail |
| `POST` | `/api/conversations/{id}/rename` | Rename conversation |
| `DELETE` | `/api/conversations/{id}` | Delete conversation + messages |
| `POST` | `/api/chat/ask` | RAG Q&A with SSE streaming |
| `POST` | `/api/chat/ask-sync` | Non-streaming RAG Q&A |
| `GET` | `/api/chat/{conv_id}/messages` | Get conversation messages |
| `POST` | `/api/studio/generate` | Generate audio/mindmap/PPT |
| `GET` | `/api/studio/tasks?conv_id=` | List studio tasks |
| `GET` | `/api/studio/files` | List completed studio files |
| `GET` | `/api/health` | Health check |

## Database Schema

**SQLite tables** (vectors stored in ChromaDB):

- `documents` — id, user_id, filename, file_type, file_path, chunk_count, status, created_at
- `sources` — id, document_id, source_type (manual/web_search), title, content, chunk_count, created_at
- `users` — id, username, email, password_hash, created_at
- `conversations` — id, document_id (FK→documents), title, created_at
- `messages` — id, conversation_id (FK→conversations), role (user/assistant), content, citations (JSON string), created_at
- `studio_tasks` — id, conversation_id (FK→conversations), task_type (audio/mindmap/ppt), status (pending/processing/done/error), output_path, created_at

**ChromaDB**: `doc_{document_id}` collections with embeddings, documents, and metadata (chunk_index, char_start, char_end, text_preview).

## Development Commands

```bash
# Backend (from project root)
cd backend
python run.py                      # Starts on http://localhost:8000

# Frontend (from project root)
cd frontend
npm run dev                        # Starts on http://localhost:5173

# Or use VSCode tasks:
# "开发模式 (前后端)" — starts both in parallel
```

The Vite dev server proxies `/api` requests to `http://localhost:8000`.

## Brand Design System

- **Primary background**: `#FAFBF8` (light), `#1A1C19` (dark)
- **Accent color**: `#6B9B5E` sage green (light), `#7DA86F` (dark)
- **Display font**: Noto Serif SC (headings)
- **Body font**: Noto Sans SC (content)
- **Mono font**: JetBrains Mono (code)
- **Dark mode**: `.dark` class on `document.documentElement`, toggled via localStorage key `darkMode`
- **Design tokens**: CSS custom properties prefixed `--brand-*`, mapped to shadcn-vue semantic tokens

## i18n

Frontend supports 4 languages via `usePrefsStore`: `zh-CN`, `en`, `ja`, `ko`. Translation map in [stores/prefs.ts](frontend/src/stores/prefs.ts). Language persisted to localStorage key `lang`.

## Known Gaps / TODO

1. **Web search** (`/api/sources/search`) — currently returns mock data. Needs Tavily/DuckDuckGo integration.
2. **PPT generation** (`/api/studio/generate` with `task_type=ppt`) — sets status to "done" but produces no actual file. Needs python-pptx implementation.
3. **MarkdownRenderer.vue** — deleted from frontend; CommunityPanel uses `marked` inline via `renderContent()` instead.
4. **Router auth guard** — `requiresAuth: true` meta declared on `/notes` and `/work/:noteId` routes but no `beforeEach` guard enforces it.
5. **No tests** — `backend/tests/__init__.py` is empty.
6. **No Docker** — mentioned in README Phase 8 but not implemented.
7. **bcrypt in requirements.txt** — listed but auth uses custom PBKDF2-SHA256 instead.
