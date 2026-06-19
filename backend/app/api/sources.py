"""
Source management API routes — manual text, web search, URL imports.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.sqlite import get_db
from app.models.document import Source
from app.models.schemas import TextSourceIn, WebSearchIn, SourceOut

router = APIRouter(prefix="/api", tags=["sources"])


@router.post("/sources/text", response_model=SourceOut)
def add_text_source(body: TextSourceIn, db: Session = Depends(get_db)):
    """Add a manually typed text source."""
    chunk_count = max(1, len(body.content) // 500)
    src = Source(
        source_type="manual",
        title=body.title,
        content=body.content,
        chunk_count=chunk_count,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return src


@router.post("/sources/search", response_model=SourceOut)
def add_web_source(body: WebSearchIn, db: Session = Depends(get_db)):
    """Mock: simulate a web search and add result as a source."""
    # TODO Phase 5: integrate real web search (Tavily / DuckDuckGo)
    mock_content = (
        f"Web search results for: {body.query}\n\n"
        f"Mode: {body.mode} | Speed: {body.speed}\n\n"
        f"[Mock] This is simulated search result content. "
        f"Phase 5 will integrate real search APIs."
    )
    chunk_count = max(1, len(mock_content) // 500)
    src = Source(
        source_type="web_search",
        title=f"网页: {body.query[:50]}",
        content=mock_content,
        chunk_count=chunk_count,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return src
