"""
Configuration module for EduBrief with robust validation and type safety.
"""

import os
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr, field_validator

# Load environment variables
load_dotenv()


class AIProvider(str, Enum):
    """Supported AI providers"""

    OPENAI = "openai"
    GEMINI = "gemini"
    AUTO = "auto"


class LogLevel(str, Enum):
    """Logging levels"""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EduBriefConfig(BaseModel):
    """Main configuration class with validation"""

    # AI Provider Configuration
    ai_provider: AIProvider = Field(
        default=AIProvider.AUTO, description="AI provider to use"
    )
    openai_api_key: Optional[SecretStr] = Field(
        default=None, description="OpenAI API key"
    )
    gemini_api_key: Optional[SecretStr] = Field(
        default=None, description="Google Gemini API key"
    )

    # Model Configuration
    model: str = Field(default="auto", description="AI model to use")
    temperature: float = Field(
        default=0.8, ge=0.0, le=2.0, description="Generation temperature"
    )
    max_tokens: int = Field(
        default=8000, ge=1, le=100000, description="Maximum tokens to generate"
    )

    # Request Configuration
    timeout: int = Field(
        default=180, ge=1, le=600, description="Request timeout in seconds"
    )
    max_retries: int = Field(
        default=2, ge=0, le=10, description="Maximum retry attempts"
    )
    retry_delay: float = Field(
        default=0.5, ge=0.1, le=10.0, description="Base retry delay in seconds"
    )

    # API Endpoints
    openai_base_url: str = Field(
        default="https://api.openai.com/v1/chat/completions",
        description="OpenAI API base URL",
    )
    gemini_base_url: str = Field(
        default="https://generativelanguage.googleapis.com/v1beta/models",
        description="Gemini API base URL",
    )

    # Directory Configuration
    prompts_dir: Path = Field(
        default=Path("prompts"), description="Directory containing prompt templates"
    )
    templates_dir: Path = Field(
        default=Path("templates"), description="Directory containing output templates"
    )
    output_dir: Path = Field(
        default=Path("output"), description="Directory for generated content"
    )
    cache_dir: Path = Field(
        default=Path(".cache"),
        description="Directory for caching extracted PDF content",
    )

    # Logging Configuration
    log_level: LogLevel = Field(default=LogLevel.INFO, description="Logging level")
    log_file: Optional[Path] = Field(
        default=Path("edubrief.log"), description="Log file path"
    )
    log_to_console: bool = Field(default=True, description="Whether to log to console")

    # Processing Configuration
    max_concurrent_generations: int = Field(
        default=4, ge=1, le=10, description="Maximum concurrent content generations"
    )
    pdf_extraction_method: str = Field(
        default="auto",
        description="PDF extraction method: auto, pypdf2, pdfplumber, pymupdf",
    )
    cache_extracted_pdfs: bool = Field(
        default=True, description="Whether to cache extracted PDF content"
    )

    # Content Generation Configuration
    default_content_types: List[str] = Field(
        default=["course_timeline", "mcq_questions", "project_ideas", "lab_practicals"],
        description="Default content types to generate if none specified",
    )

    # Progress and UI Configuration
    show_progress: bool = Field(
        default=True, description="Whether to show progress bars"
    )
    use_rich_output: bool = Field(
        default=True, description="Whether to use rich formatted output"
    )

    class Config:
        """Pydantic configuration"""

        env_prefix = "EDUBRIEF_"
        case_sensitive = False
        validate_assignment = True
        extra = "forbid"

    @field_validator("ai_provider", mode="before")
    @classmethod
    def validate_ai_provider(cls, v):
        """Validate and normalize AI provider"""
        if isinstance(v, str):
            v = v.lower()
            if v in ["google", "google-gemini"]:
                return AIProvider.GEMINI
            elif v in ["gpt", "chatgpt"]:
                return AIProvider.OPENAI
        return v

    @field_validator("openai_api_key", mode="before")
    @classmethod
    def validate_openai_key(cls, v):
        """Validate OpenAI API key format"""
        if v and not str(v).startswith("sk-"):
            raise ValueError("OpenAI API key must start with 'sk-'")
        return v

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def validate_gemini_key(cls, v):
        """Validate Gemini API key format"""
        if v and len(str(v)) < 20:
            raise ValueError("Gemini API key appears to be too short")
        return v

    def model_post_init(self, __context) -> None:
        """Post-initialization validation"""
        # Ensure at least one API key is provided
        has_openai = self.openai_api_key is not None
        has_gemini = self.gemini_api_key is not None

        if not has_openai and not has_gemini:
            raise ValueError(
                "At least one API key is required. Please set OPENAI_API_KEY or GEMINI_API_KEY"
            )

        # Validate provider selection against available keys
        if self.ai_provider == AIProvider.OPENAI and not has_openai:
            raise ValueError("OpenAI provider selected but OPENAI_API_KEY not provided")
        elif self.ai_provider == AIProvider.GEMINI and not has_gemini:
            raise ValueError("Gemini provider selected but GEMINI_API_KEY not provided")

        # Create directories if they don't exist
        for directory in [self.output_dir, self.cache_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "EduBriefConfig":
        """Create configuration from environment variables"""
        config_data = {}

        # AI Provider Configuration
        if provider := os.getenv("AI_PROVIDER"):
            config_data["ai_provider"] = provider

        if openai_key := os.getenv("OPENAI_API_KEY"):
            config_data["openai_api_key"] = openai_key

        if gemini_key := os.getenv("GEMINI_API_KEY"):
            config_data["gemini_api_key"] = gemini_key

        # Model Configuration
        if model := os.getenv("MODEL"):
            config_data["model"] = model

        if temperature := os.getenv("TEMPERATURE"):
            config_data["temperature"] = float(temperature)

        if max_tokens := os.getenv("MAX_TOKENS"):
            config_data["max_tokens"] = int(max_tokens)

        # Request Configuration
        if timeout := os.getenv("TIMEOUT"):
            config_data["timeout"] = int(timeout)

        if max_retries := os.getenv("MAX_RETRIES"):
            config_data["max_retries"] = int(max_retries)

        if retry_delay := os.getenv("RETRY_DELAY"):
            config_data["retry_delay"] = float(retry_delay)

        # Directory Configuration
        if prompts_dir := os.getenv("PROMPTS_DIR"):
            config_data["prompts_dir"] = Path(prompts_dir)

        if templates_dir := os.getenv("TEMPLATES_DIR"):
            config_data["templates_dir"] = Path(templates_dir)

        if output_dir := os.getenv("OUTPUT_DIR"):
            config_data["output_dir"] = Path(output_dir)

        if cache_dir := os.getenv("CACHE_DIR"):
            config_data["cache_dir"] = Path(cache_dir)

        # Logging Configuration
        if log_level := os.getenv("LOG_LEVEL"):
            config_data["log_level"] = log_level

        if log_file := os.getenv("LOG_FILE"):
            config_data["log_file"] = (
                Path(log_file) if log_file.lower() != "none" else None
            )

        if log_to_console := os.getenv("LOG_TO_CONSOLE"):
            config_data["log_to_console"] = log_to_console.lower() in (
                "true",
                "1",
                "yes",
            )

        # Processing Configuration
        if max_concurrent := os.getenv("MAX_CONCURRENT_GENERATIONS"):
            config_data["max_concurrent_generations"] = int(max_concurrent)

        if pdf_method := os.getenv("PDF_EXTRACTION_METHOD"):
            config_data["pdf_extraction_method"] = pdf_method

        if cache_pdfs := os.getenv("CACHE_EXTRACTED_PDFS"):
            config_data["cache_extracted_pdfs"] = cache_pdfs.lower() in (
                "true",
                "1",
                "yes",
            )

        # UI Configuration
        if show_progress := os.getenv("SHOW_PROGRESS"):
            config_data["show_progress"] = show_progress.lower() in ("true", "1", "yes")

        if use_rich := os.getenv("USE_RICH_OUTPUT"):
            config_data["use_rich_output"] = use_rich.lower() in ("true", "1", "yes")

        return cls(**config_data)

    def get_available_providers(self) -> List[AIProvider]:
        """Get list of available AI providers based on configured keys"""
        providers = []
        # Prioritize Gemini 2.5 Flash for best speed/quality, then OpenAI
        if self.gemini_api_key:
            providers.append(AIProvider.GEMINI)
        if self.openai_api_key:
            providers.append(AIProvider.OPENAI)
        return providers

    def get_provider_info(self) -> str:
        """Get human-readable provider information"""
        if self.ai_provider == AIProvider.AUTO:
            available = []
            for p in self.get_available_providers():
                model = self.get_model_for_provider(p)
                available.append(f"{p.value.title()}({model})")
            return f"Auto ({' → '.join(available)})"
        else:
            model = self.get_model_for_provider(self.ai_provider)
            return f"{self.ai_provider.value.title()}({model})"

    def get_model_for_provider(self, provider: AIProvider) -> str:
        """Get the best model for a specific provider"""
        if self.model != "auto":
            return self.model

        if provider == AIProvider.OPENAI:
            # Use the most capable model: gpt-4o for best quality
            return "gpt-4o"
        elif provider == AIProvider.GEMINI:
            # Use Gemini 2.5 Flash for best speed and quality balance
            return "gemini-2.5-flash"

        return self.model

    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary (excluding sensitive data)"""
        data = self.model_dump()

        # Mask sensitive fields
        if data.get("openai_api_key"):
            data["openai_api_key"] = (
                f"{str(data['openai_api_key'])[:8]}...{str(data['openai_api_key'])[-4:]}"
            )
        if data.get("gemini_api_key"):
            data["gemini_api_key"] = (
                f"{str(data['gemini_api_key'])[:8]}...{str(data['gemini_api_key'])[-4:]}"
            )

        # Convert Path objects to strings
        for key, value in data.items():
            if isinstance(value, Path):
                data[key] = str(value)

        return data


# Global configuration instance
_config: Optional[EduBriefConfig] = None


def get_config() -> EduBriefConfig:
    """Get the global configuration instance"""
    global _config
    if _config is None:
        _config = EduBriefConfig.from_env()
    return _config


def set_config(config: EduBriefConfig) -> None:
    """Set the global configuration instance"""
    global _config
    _config = config


def reload_config() -> EduBriefConfig:
    """Reload configuration from environment"""
    global _config
    _config = EduBriefConfig.from_env()
    return _config
