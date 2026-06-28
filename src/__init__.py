"""
EduBrief - Educational Content Generator

A comprehensive tool for generating educational content from PDF syllabi using AI.
Supports multiple AI providers (OpenAI, Google Gemini) with template-based output formatting.
"""

__version__ = "1.0.0"
__author__ = "EduBrief Team"
__email__ = "support@edubrief.dev"
__description__ = "Educational Content Generator using AI"

from .config import EduBriefConfig, AIProvider, get_config, set_config
from .exceptions import (
    EduBriefError,
    ConfigurationError,
    APIError,
    PDFError,
    TemplateError,
    ContentGenerationError,
)
from .main import EduBrief, ContentGenerator, AIClient
from .pdf_extractor import PDFExtractor
from .template_processor import TemplateProcessor

__all__ = [
    # Main classes
    "EduBrief",
    "ContentGenerator",
    "AIClient",
    "PDFExtractor",
    "TemplateProcessor",
    # Configuration
    "EduBriefConfig",
    "AIProvider",
    "get_config",
    "set_config",
    # Exceptions
    "EduBriefError",
    "ConfigurationError",
    "APIError",
    "PDFError",
    "TemplateError",
    "ContentGenerationError",
    # Metadata
    "__version__",
    "__author__",
    "__email__",
    "__description__",
]
