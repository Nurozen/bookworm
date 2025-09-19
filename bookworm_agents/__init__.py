"""Bookworm Agents - Multi-agent book writing system using AutoGen and Google Gemini"""

__version__ = "0.1.0"

from .orchestrator import BookWritingOrchestrator
from .outliner import OutlinerAgent
from .writer import WriterAgent
from .discriminator import DiscriminatorAgent
from .editor import EditorAgent

__all__ = [
    "BookWritingOrchestrator",
    "OutlinerAgent",
    "WriterAgent",
    "DiscriminatorAgent",
    "EditorAgent"
]
