"""
Audio (podcast) generation:
  1. DeepSeek generates a podcast script from document content
  2. Edge TTS synthesizes the script to .mp3 (free, no API key)
"""
import os
import asyncio
import uuid
from app.core.llm import chat_complete

AUDIO_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "static", "audio")

PODCAST_SYSTEM_PROMPT = """你是一个专业的播客内容创作者。根据提供的文档内容，撰写一段自然流畅的播客单人口播稿。

规则：
- 以"大家好，欢迎收听今天的文档解读"开场，以"感谢收听，我们下期再见"收尾
- 用口语化的方式概述文档的核心内容、关键信息和重要观点
- 语气自然亲切，像在跟听众聊天，避免书面化的"根据文档记载"等表述
- 内容要充实但不啰嗦，长度控制在 600-1200 字（约 3-5 分钟口播量）
- 直接输出完整的播客文稿，不要加任何前缀说明或标记"""


def generate_podcast_script(text: str, max_input_chars: int = 8000) -> str:
    """
    Generate a natural-sounding podcast script from document text using DeepSeek.

    Args:
        text: The document/conversation content
        max_input_chars: Truncate input to this length to avoid token overflow

    Returns:
        A podcast script string
    """
    if len(text) > max_input_chars:
        text = text[:max_input_chars] + "\n\n[... 内容过长，已截断 ...]"

    messages = [
        {"role": "system", "content": PODCAST_SYSTEM_PROMPT},
        {"role": "user", "content": f"请根据以下文档内容撰写播客概述：\n\n{text}"},
    ]

    script = chat_complete(messages, temperature=0.7, max_tokens=2048)
    return script.strip() or "播客脚本生成失败，请重试。"


async def _synthesize_async(script: str, output_path: str, voice: str) -> None:
    """Async TTS synthesis using edge-tts."""
    import edge_tts
    communicate = edge_tts.Communicate(script, voice)
    await communicate.save(output_path)


def synthesize_audio(script: str, voice: str = "zh-CN-XiaoxiaoNeural") -> str:
    """
    Synthesize podcast script to an .mp3 file using Edge TTS.

    Args:
        script: The podcast script text
        voice: Edge TTS voice name (default: zh-CN-XiaoxiaoNeural — female, natural)

    Returns:
        Relative URL path to the generated .mp3 file, e.g. "/static/audio/abc123.mp3"
    """
    os.makedirs(AUDIO_OUTPUT_DIR, exist_ok=True)

    filename = f"{uuid.uuid4().hex[:12]}.mp3"
    output_path = os.path.join(AUDIO_OUTPUT_DIR, filename)

    asyncio.run(_synthesize_async(script, output_path, voice))

    return f"/static/audio/{filename}"
