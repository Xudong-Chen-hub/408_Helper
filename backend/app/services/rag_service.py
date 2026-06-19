"""
RAG Pipeline orchestration:
  chunk → embed → store in ChromaDB → retrieve → generate with LLM
"""
import json
import re
from app.core.chunker import chunk_text, Chunk
from app.core.embedder import embed_texts, embed_query
from app.core.llm import chat_complete, chat_stream
from app.db.chroma import get_or_create_collection, delete_collection


def collection_name_for_doc(doc_id: str) -> str:
    return f"doc_{doc_id}"


# ── Indexing ──

def index_document(doc_id: str, text: str) -> int:
    """
    Chunk a document's full text, embed each chunk, and store in ChromaDB.
    Returns the number of chunks created.
    Deletes any existing collection for this document first (re-index).
    """
    print(f"[RAG] index_document doc_id={doc_id} text_len={len(text)} text_preview={text[:100]!r}")
    # Delete old index if re-indexing
    delete_collection(collection_name_for_doc(doc_id))

    chunks = chunk_text(text)
    print(f"[RAG] chunk_text produced {len(chunks)} chunks")
    if not chunks:
        return 0

    # Embed all chunks in one batch
    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)

    # Build metadata for each chunk
    metadatas = [
        {
            "chunk_index": c.index,
            "char_start": c.char_start,
            "char_end": c.char_end,
            "text_preview": c.text[:120],
        }
        for c in chunks
    ]
    ids = [f"{doc_id}_chunk_{c.index}" for c in chunks]

    # Store in ChromaDB
    coll = get_or_create_collection(collection_name_for_doc(doc_id))
    coll.add(embeddings=embeddings, documents=texts, metadatas=metadatas, ids=ids)

    return len(chunks)


# ── Append to existing index (for manual text / new sources) ──

def append_to_index(doc_id: str, text: str, label: str = "") -> int:
    """
    Append text chunks to an existing document's ChromaDB collection.
    Does NOT delete existing chunks — safe for incremental additions.
    Returns the number of new chunks added.
    """
    chunks = chunk_text(text)
    if not chunks:
        return 0

    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)

    coll = get_or_create_collection(collection_name_for_doc(doc_id))
    existing_count = coll.count()

    metadatas = [
        {
            "chunk_index": existing_count + c.index,
            "char_start": c.char_start,
            "char_end": c.char_end,
            "source_label": label,
            "text_preview": c.text[:120],
        }
        for c in chunks
    ]
    ids = [f"{doc_id}_chunk_{existing_count + c.index}" for c in chunks]

    coll.add(embeddings=embeddings, documents=texts, metadatas=metadatas, ids=ids)
    print(f"[RAG] append_to_index doc_id={doc_id} added {len(chunks)} chunks (total now: {existing_count + len(chunks)})")
    return len(chunks)


# ── Retrieval ──

def retrieve_chunks(doc_id: str, query: str, top_k: int = 5) -> list[dict]:
    """
    Query ChromaDB for the most relevant chunks for a given question.
    Returns a list of {text, metadata} dicts sorted by relevance.
    """
    coll = get_or_create_collection(collection_name_for_doc(doc_id))
    print(f"[RAG] collection '{collection_name_for_doc(doc_id)}' count: {coll.count()}")

    if coll.count() == 0:
        print("[RAG] collection is EMPTY — no chunks indexed")
        return []

    query_embedding = embed_query(query)
    print(f"[RAG] query embedding dim: {len(query_embedding)}")

    results = coll.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, coll.count()),
        include=["documents", "metadatas", "distances"],
    )

    chunks_out: list[dict] = []
    if results["ids"] and results["ids"][0]:
        for i in range(len(results["ids"][0])):
            chunks_out.append({
                "chunk_id": results["ids"][0][i],
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i] if results["distances"] else None,
            })

    # Filter by relevance: drop chunks whose distance is an outlier
    # (more than 2× the best-match distance, or above absolute ceiling)
    ABSOLUTE_CEILING = 10.0   # very lenient — mainly catches broken embeddings
    RELATIVE_FACTOR = 2.0     # drop chunks 2× worse than the best match
    before = len(chunks_out)
    if chunks_out:
        best_distance = chunks_out[0]["distance"]
        if best_distance is not None:
            cutoff = min(best_distance * RELATIVE_FACTOR, ABSOLUTE_CEILING)
            chunks_out = [c for c in chunks_out if c["distance"] is not None and c["distance"] <= cutoff]
    print(f"[RAG] retrieved {before} chunks, after threshold filter: {len(chunks_out)}")
    if len(chunks_out) > 0:
        print(f"[RAG] best distance: {chunks_out[0]['distance']}")

    return chunks_out


# ── Prompt Building ──

SYSTEM_PROMPT = """你是 RAG-DocTalk，一个基于文档内容的智能问答助手。你必须严格遵循以下流程：

1. 先扫描每个上下文分块，提取与问题直接相关的关键事实
2. 确认每个事实确实来自你引用的那个分块——严禁张冠李戴
3. 用中文给出简洁专业的回答

引用规则（极其重要）：
- 仅在做出事实性断言时标注 [N]，直接跟在被引用句子末尾
- 正确示例："项目启动于2024年3月[1]，由张三担任负责人[3]"
- 错误示例："根据文档[1]记载，项目启动于2024年3月"（冗余）
- 错误示例："项目启动于2024年3月[2]" 但分块[2]根本没提日期（错引）
- 如果找不到某信息的确切来源分块，宁可放弃引用也不要标错
- 如果所有分块都没有相关信息，明确说"文档中未提及此内容" """


def build_messages(
    question: str,
    chunks: list[dict],
    history: list[dict] | None = None,
) -> list[dict]:
    """Build the message list for the LLM call."""
    # Build context string from retrieved chunks
    context_parts = []
    for i, c in enumerate(chunks):
        context_parts.append(f"[{i + 1}] {c['text']}")
    context = "\n\n".join(context_parts)

    user_prompt = f"""文档上下文（共 {len(chunks)} 个分块）：

{context}

---
问题：{question}

请先逐块提取相关事实，确认来源后再回答。引用时注意：标注的 [N] 必须对应到确实包含该信息的分块。"""

    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    # Insert history before the current question (if any)
    if history:
        messages = [messages[0]] + history + [messages[1]]

    return messages


# ── Answer + Citation parsing ──

def parse_answer(answer: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    """
    Extract citation references from the answer and match them to chunks.
    Returns (cleaned_answer, citations_list).
    """
    # Find all [N] patterns
    refs = re.findall(r'\[(\d+)\]', answer)
    seen = set()
    citations = []

    for ref in refs:
        idx = int(ref) - 1
        if idx in seen or idx < 0 or idx >= len(chunks):
            continue
        seen.add(idx)
        meta = chunks[idx].get("metadata", {})
        citations.append({
            "chunk_id": chunks[idx].get("chunk_id", ""),
            "text": chunks[idx]["text"][:200],
            "source": f"文档 · 分块 {idx + 1}",
        })

    return answer, citations


# ── Full RAG Pipeline ──

def rag_ask(doc_id: str, question: str, history: list[dict] | None = None) -> tuple[str, list[dict]]:
    """Complete non-streaming RAG pipeline: retrieve → generate → cite."""
    chunks = retrieve_chunks(doc_id, question)

    if not chunks:
        return "文档中未找到与问题相关的信息。请尝试换个问法，或确认文档内容是否包含相关主题。", []

    messages = build_messages(question, chunks, history)
    answer = chat_complete(messages)
    return parse_answer(answer, chunks)


def rag_ask_stream(doc_id: str, question: str, history: list[dict] | None = None):
    """
    Streaming RAG pipeline.
    Yields: {"type": "chunk", "content": "..."} for text chunks,
            {"type": "citations", "data": [...]} at the end.
    """
    chunks = retrieve_chunks(doc_id, question)

    if not chunks:
        yield {"type": "chunk", "content": "文档中未找到与问题相关的信息。"}
        yield {"type": "citations", "data": []}
        return

    messages = build_messages(question, chunks, history)
    full_answer = ""

    for token in chat_stream(messages):
        full_answer += token
        yield {"type": "chunk", "content": token}

    # Parse citations after full answer is received
    _, citations = parse_answer(full_answer, chunks)
    yield {"type": "citations", "data": citations}
