"""
Text chunking using a built-in recursive splitter (no external deps needed).
Chunk size: 500 chars, overlap: 50 chars.
"""
from dataclasses import dataclass
import re

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

# Separators in priority order — try larger splits first
SEPARATORS = ["\n\n", "\n", "。", ".", "！", "？", "；", "，", " ", ""]


@dataclass
class Chunk:
    index: int
    text: str
    char_start: int
    char_end: int


def _split_recursive(text: str, separators: list[str], chunk_size: int) -> list[str]:
    """Recursively split text by trying each separator in order."""
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    for sep in separators:
        if sep == "":
            # Last resort: hard split by character
            result: list[str] = []
            for i in range(0, len(text), chunk_size):
                result.append(text[i:i + chunk_size])
            return result

        if sep in text:
            parts = text.split(sep)
            result = []
            for part in parts:
                result.extend(_split_recursive(part, separators[separators.index(sep) + 1:], chunk_size))
            return result

    return [text] if text.strip() else []


def _merge_with_overlap(splits: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Merge short splits into chunks of ~chunk_size with overlap."""
    chunks: list[str] = []
    buffer = ""
    for s in splits:
        if len(buffer) + len(s) <= chunk_size:
            buffer += s
        else:
            if buffer.strip():
                chunks.append(buffer)
            # Start new buffer with overlap from previous
            if len(buffer) > overlap:
                buffer = buffer[-overlap:] + s
            else:
                buffer = s
    if buffer.strip():
        chunks.append(buffer)
    return chunks


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[Chunk]:
    """
    Split text into overlapping chunks, tracking character offsets
    for later citation mapping. Uses built-in recursive splitting
    (no langchain dependency needed).
    """
    splits = _split_recursive(text, SEPARATORS.copy(), chunk_size)
    merged = _merge_with_overlap(splits, chunk_size, overlap)

    chunks: list[Chunk] = []
    offset = 0

    for i, chunk_text_val in enumerate(merged):
        pos = text.find(chunk_text_val, offset)
        if pos == -1:
            start = offset
            end = offset + len(chunk_text_val)
        else:
            start = pos
            end = pos + len(chunk_text_val)

        chunks.append(Chunk(
            index=i,
            text=chunk_text_val,
            char_start=start,
            char_end=end,
        ))
        offset = end

    return chunks
