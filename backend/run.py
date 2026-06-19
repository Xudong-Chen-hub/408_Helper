#!/usr/bin/env python
"""
RAG-DocTalk — backend launcher.
Usage: python run.py
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=["app"],
        reload_includes=["*.py"],
        reload_excludes=["*.pyc", "__pycache__/*"],
        # Polling is more reliable than filesystem events on Windows
        reload_delay=0.5,
        log_level="info",
    )
