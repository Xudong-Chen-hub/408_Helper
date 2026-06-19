"""
Mindmap generation: extract hierarchical structure from document/conversation content
and return a JSON tree suitable for frontend rendering.
"""
import json
import re
from app.core.llm import chat_complete


MINDMAP_SYSTEM_PROMPT = """你是一个文档结构分析专家。根据提供的文档内容，提取其核心主题和层次结构。

规则：
- 输出必须是一个合法的 JSON，格式为: {"topic": "根主题", "children": [...]}
- 每个节点包含 "topic"（主题文字，简洁，不超过15字）和可选的 "children"（子节点数组）
- 层次深度控制在 2-3 层，子节点数量控制在 3-7 个
- 只输出 JSON，不要有任何其他文字、注释或 markdown 标记
- 主题名称使用中文"""


def generate_mindmap(text: str, max_length: int = 8000) -> dict:
    """
    Generate a mind map JSON structure from the given text.

    Args:
        text: The document or conversation content to analyze
        max_length: Maximum characters to send to LLM (truncate if longer)

    Returns:
        A dict with {topic, children} structure suitable for frontend rendering
    """
    # Truncate text to avoid token overflow
    if len(text) > max_length:
        text = text[:max_length] + "\n\n[... 内容过长，已截断 ...]"

    messages = [
        {"role": "system", "content": MINDMAP_SYSTEM_PROMPT},
        {"role": "user", "content": f"请分析以下文档内容，提取层次结构生成思维导图 JSON：\n\n{text}"},
    ]

    response = chat_complete(messages, temperature=0.3, max_tokens=2048)
    return _parse_mindmap_json(response)


def _parse_mindmap_json(raw: str) -> dict:
    """Extract and parse the JSON from LLM response, with fallback."""
    # Try direct parse first
    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        pass

    # Try to extract JSON block from markdown code fences
    m = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try to find outermost { ... }
    m = re.search(r'\{[\s\S]*\}', raw)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass

    # Fallback: return a simple structure with the raw text as topic
    return {
        "topic": "思维导图",
        "children": [
            {"topic": "未能解析结构"},
            {"topic": "原始内容", "children": [
                {"topic": line[:30]}
                for line in raw.strip().split("\n")[:5] if line.strip()
            ]},
        ],
    }


def validate_mindmap(tree: dict) -> dict:
    """Ensure the mindmap tree has the expected structure."""
    if not isinstance(tree, dict):
        tree = {"topic": "思维导图", "children": []}

    if "topic" not in tree:
        tree["topic"] = "思维导图"

    if "children" not in tree:
        tree["children"] = []

    if not isinstance(tree["children"], list):
        tree["children"] = []

    # Recursively validate children
    tree["children"] = [
        validate_mindmap(c) if isinstance(c, dict) else {"topic": str(c)}
        for c in tree["children"]
    ]

    return tree
