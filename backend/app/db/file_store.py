"""
File storage helpers — save / delete uploaded files and generated outputs.
"""
import os
import shutil
import uuid
from pathlib import Path
from app.config import settings


def ensure_dir(path: str) -> Path:
    """Ensure a directory exists and return its Path."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_upload(file_bytes: bytes, original_filename: str) -> tuple[str, str]:
    """
    Save an uploaded file to UPLOAD_DIR with a UUID-prefixed name.
    Returns (stored_path, file_id).
    """
    ensure_dir(settings.UPLOAD_DIR)
    ext = Path(original_filename).suffix
    file_id = uuid.uuid4().hex
    stored_name = f"{file_id}{ext}"
    stored_path = os.path.join(settings.UPLOAD_DIR, stored_name)

    with open(stored_path, "wb") as f:
        f.write(file_bytes)

    return stored_path, file_id


def delete_upload(file_path: str) -> bool:
    """Delete an uploaded file from disk."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
        return True
    except OSError:
        return False


def save_studio_file(file_bytes: bytes, filename: str, task_type: str) -> str:
    """
    Save a generated Studio file (audio/mindmap/ppt).
    Returns the stored path.
    """
    sub_dir = os.path.join(settings.STUDIO_OUTPUT_DIR, task_type)
    ensure_dir(sub_dir)
    stored_path = os.path.join(sub_dir, f"{uuid.uuid4().hex}_{filename}")

    with open(stored_path, "wb") as f:
        f.write(file_bytes)

    return stored_path
