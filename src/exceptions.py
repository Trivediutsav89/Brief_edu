"""
Custom exceptions and error handling for EduBrief.
"""

from enum import Enum
from typing import Any, Dict, List, Optional


class ErrorCode(str, Enum):
    """Error codes for categorizing exceptions"""

    # Configuration errors
    CONFIG_MISSING_API_KEY = "CONFIG_MISSING_API_KEY"
    CONFIG_INVALID_PROVIDER = "CONFIG_INVALID_PROVIDER"
    CONFIG_INVALID_MODEL = "CONFIG_INVALID_MODEL"
    CONFIG_INVALID_PARAMETER = "CONFIG_INVALID_PARAMETER"

    # File system errors
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    FILE_PERMISSION_DENIED = "FILE_PERMISSION_DENIED"
    FILE_INVALID_FORMAT = "FILE_INVALID_FORMAT"
    FILE_CORRUPTED = "FILE_CORRUPTED"

    # PDF processing errors
    PDF_EXTRACTION_FAILED = "PDF_EXTRACTION_FAILED"
    PDF_NO_TEXT_FOUND = "PDF_NO_TEXT_FOUND"
    PDF_UNSUPPORTED_FORMAT = "PDF_UNSUPPORTED_FORMAT"
    PDF_ENCRYPTED = "PDF_ENCRYPTED"

    # API errors
    API_KEY_INVALID = "API_KEY_INVALID"
    API_RATE_LIMITED = "API_RATE_LIMITED"
    API_QUOTA_EXCEEDED = "API_QUOTA_EXCEEDED"
    API_REQUEST_FAILED = "API_REQUEST_FAILED"
    API_TIMEOUT = "API_TIMEOUT"
    API_NETWORK_ERROR = "API_NETWORK_ERROR"
    API_PROVIDER_UNAVAILABLE = "API_PROVIDER_UNAVAILABLE"

    # Content generation errors
    CONTENT_GENERATION_FAILED = "CONTENT_GENERATION_FAILED"
    CONTENT_EMPTY_RESPONSE = "CONTENT_EMPTY_RESPONSE"
    CONTENT_INVALID_FORMAT = "CONTENT_INVALID_FORMAT"
    CONTENT_TOO_SHORT = "CONTENT_TOO_SHORT"

    # Template and prompt errors
    TEMPLATE_NOT_FOUND = "TEMPLATE_NOT_FOUND"
    PROMPT_NOT_FOUND = "PROMPT_NOT_FOUND"
    TEMPLATE_INVALID = "TEMPLATE_INVALID"
    PROMPT_INVALID = "PROMPT_INVALID"

    # Validation errors
    VALIDATION_FAILED = "VALIDATION_FAILED"
    INPUT_INVALID = "INPUT_INVALID"
    PARAMETER_OUT_OF_RANGE = "PARAMETER_OUT_OF_RANGE"

    # System errors
    DEPENDENCY_MISSING = "DEPENDENCY_MISSING"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    INSUFFICIENT_RESOURCES = "INSUFFICIENT_RESOURCES"
    OPERATION_CANCELLED = "OPERATION_CANCELLED"


class EduBriefError(Exception):
    """Base exception class for EduBrief"""

    def __init__(
        self,
        message: str,
        error_code: Optional[ErrorCode] = None,
        details: Optional[Dict[str, Any]] = None,
        suggestions: Optional[List[str]] = None,
        recoverable: bool = False,
    ):
        """Initialize EduBrief error.

        Args:
            message: Human-readable error message
            error_code: Categorized error code
            details: Additional error details and context
            suggestions: List of suggested solutions
            recoverable: Whether the error can be recovered from
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        self.suggestions = suggestions or []
        self.recoverable = recoverable

    def __str__(self) -> str:
        """String representation of the error"""
        result = self.message
        if self.error_code:
            result = f"[{self.error_code.value}] {result}"
        return result

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging/serialization"""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "error_code": self.error_code.value if self.error_code else None,
            "details": self.details,
            "suggestions": self.suggestions,
            "recoverable": self.recoverable,
        }


class ConfigurationError(EduBriefError):
    """Configuration-related errors"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            error_code=kwargs.get("error_code", ErrorCode.CONFIG_INVALID_PARAMETER),
            **kwargs,
        )


class MissingAPIKeyError(ConfigurationError):
    """Missing API key error"""

    def __init__(self, provider: Optional[str] = None):
        message = "API key is required"
        suggestions = [
            "Set OPENAI_API_KEY in your .env file if using OpenAI",
            "Set GEMINI_API_KEY in your .env file if using Gemini",
            "Get OpenAI API key from: https://platform.openai.com/api-keys",
            "Get Gemini API key from: https://makersuite.google.com/app/apikey",
        ]

        if provider:
            message = f"{provider} API key is required"
            if provider.lower() == "openai":
                suggestions = [
                    "Set OPENAI_API_KEY in your .env file",
                    "Get OpenAI API key from: https://platform.openai.com/api-keys",
                ]
            elif provider.lower() == "gemini":
                suggestions = [
                    "Set GEMINI_API_KEY in your .env file",
                    "Get Gemini API key from: https://makersuite.google.com/app/apikey",
                ]

        super().__init__(
            message,
            error_code=ErrorCode.CONFIG_MISSING_API_KEY,
            details={"provider": provider},
            suggestions=suggestions,
            recoverable=True,
        )


class InvalidProviderError(ConfigurationError):
    """Invalid AI provider error"""

    def __init__(self, provider: str, available_providers: List[str]):
        super().__init__(
            f"Invalid AI provider: {provider}",
            error_code=ErrorCode.CONFIG_INVALID_PROVIDER,
            details={"invalid_provider": provider, "available_providers": available_providers},
            suggestions=[
                f"Use one of: {', '.join(available_providers)}",
                "Set AI_PROVIDER in your .env file",
            ],
            recoverable=True,
        )


class FileError(EduBriefError):
    """File-related errors"""

    def __init__(self, message: str, file_path: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        if file_path:
            self.details["file_path"] = file_path


class FileNotFoundError(FileError):
    """File not found error"""

    def __init__(self, file_path: str, file_type: str = "file"):
        super().__init__(
            f"{file_type.title()} not found: {file_path}",
            file_path=file_path,
            error_code=ErrorCode.FILE_NOT_FOUND,
            suggestions=[
                f"Check if the {file_type} path is correct",
                f"Ensure the {file_type} exists and is readable",
                "Use absolute or relative path from current directory",
            ],
            recoverable=True,
        )


class InvalidFileFormatError(FileError):
    """Invalid file format error"""

    def __init__(self, file_path: str, expected_format: str, actual_format: Optional[str] = None):
        message = f"Invalid file format: {file_path}"
        if actual_format:
            message += f" (expected {expected_format}, got {actual_format})"
        else:
            message += f" (expected {expected_format})"

        super().__init__(
            message,
            file_path=file_path,
            error_code=ErrorCode.FILE_INVALID_FORMAT,
            details={"expected_format": expected_format, "actual_format": actual_format},
            suggestions=[
                f"Ensure the file is a valid {expected_format} file",
                "Check file extension and content",
                "Try converting the file to the correct format",
            ],
            recoverable=True,
        )


class PDFError(EduBriefError):
    """PDF processing errors"""

    def __init__(self, message: str, pdf_path: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        if pdf_path:
            self.details["pdf_path"] = pdf_path


class PDFExtractionError(PDFError):
    """PDF text extraction error"""

    def __init__(
        self,
        pdf_path: str,
        extraction_method: Optional[str] = None,
        cause: Optional[Exception] = None,
    ):
        message = f"Failed to extract text from PDF: {pdf_path}"
        if extraction_method:
            message += f" using {extraction_method}"

        details = {}
        if cause:
            details["cause"] = str(cause)

        super().__init__(
            message,
            pdf_path=pdf_path,
            error_code=ErrorCode.PDF_EXTRACTION_FAILED,
            details=details,
            suggestions=[
                "Try installing additional PDF processing libraries (pdfplumber, PyMuPDF)",
                "Check if the PDF is corrupted or encrypted",
                "Try with a different PDF extraction method",
                "Ensure the PDF contains readable text (not just images)",
            ],
            recoverable=True,
        )


class PDFNoTextError(PDFError):
    """PDF contains no extractable text"""

    def __init__(self, pdf_path: str, page_count: int = 0):
        super().__init__(
            f"No readable text found in PDF: {pdf_path}",
            pdf_path=pdf_path,
            error_code=ErrorCode.PDF_NO_TEXT_FOUND,
            details={"page_count": page_count},
            suggestions=[
                "Check if the PDF contains text (not just images)",
                "Try OCR software to extract text from image-based PDFs",
                "Ensure the PDF is not corrupted",
                "Use a different PDF file with readable text",
            ],
            recoverable=True,
        )


class PDFEncryptedError(PDFError):
    """PDF is encrypted and cannot be processed"""

    def __init__(self, pdf_path: str):
        super().__init__(
            f"PDF is encrypted and cannot be processed: {pdf_path}",
            pdf_path=pdf_path,
            error_code=ErrorCode.PDF_ENCRYPTED,
            suggestions=[
                "Remove password protection from the PDF",
                "Use a PDF tool to decrypt the file",
                "Get an unencrypted version of the PDF",
            ],
            recoverable=True,
        )


class APIError(EduBriefError):
    """API-related errors"""

    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        status_code: Optional[int] = None,
        **kwargs,
    ):
        super().__init__(message, **kwargs)
        if provider:
            self.details["provider"] = provider
        if status_code:
            self.details["status_code"] = status_code


class InvalidAPIKeyError(APIError):
    """Invalid API key error"""

    def __init__(self, provider: str):
        super().__init__(
            f"Invalid {provider} API key",
            provider=provider,
            error_code=ErrorCode.API_KEY_INVALID,
            suggestions=[
                f"Check your {provider} API key in .env file",
                f"Ensure the API key is correctly formatted",
                f"Verify the API key is active and has permissions",
                "Generate a new API key if needed",
            ],
            recoverable=True,
        )


class RateLimitError(APIError):
    """API rate limit exceeded"""

    def __init__(self, provider: str, retry_after: Optional[int] = None):
        message = f"{provider} API rate limit exceeded"
        if retry_after:
            message += f" (retry after {retry_after} seconds)"

        suggestions = [
            "Wait before making more requests",
            "Consider upgrading your API plan",
            "Implement exponential backoff in retries",
        ]

        if retry_after:
            suggestions.insert(0, f"Wait {retry_after} seconds before retrying")

        super().__init__(
            message,
            provider=provider,
            error_code=ErrorCode.API_RATE_LIMITED,
            details={"retry_after": retry_after},
            suggestions=suggestions,
            recoverable=True,
        )


class QuotaExceededError(APIError):
    """API quota exceeded"""

    def __init__(self, provider: str):
        super().__init__(
            f"{provider} API quota exceeded",
            provider=provider,
            error_code=ErrorCode.API_QUOTA_EXCEEDED,
            suggestions=[
                "Check your API usage and billing",
                "Upgrade your API plan",
                "Wait for quota reset",
                "Use a different provider",
            ],
            recoverable=True,
        )


class NetworkError(APIError):
    """Network connectivity error"""

    def __init__(self, provider: Optional[str] = None, cause: Optional[Exception] = None):
        message = "Network error"
        if provider:
            message = f"{provider} network error"

        details = {}
        if cause:
            details["cause"] = str(cause)

        super().__init__(
            message,
            provider=provider,
            error_code=ErrorCode.API_NETWORK_ERROR,
            details=details,
            suggestions=[
                "Check your internet connection",
                "Verify firewall settings",
                "Try again later",
                "Check if the API service is available",
            ],
            recoverable=True,
        )


class ContentGenerationError(EduBriefError):
    """Content generation errors"""

    def __init__(self, message: str, content_type: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        if content_type:
            self.details["content_type"] = content_type


class EmptyContentError(ContentGenerationError):
    """Generated content is empty"""

    def __init__(self, content_type: str, provider: Optional[str] = None):
        message = f"Empty content generated for {content_type}"
        if provider:
            message += f" using {provider}"

        super().__init__(
            message,
            content_type=content_type,
            error_code=ErrorCode.CONTENT_EMPTY_RESPONSE,
            details={"provider": provider},
            suggestions=[
                "Try with a different AI model",
                "Adjust generation parameters (temperature, max_tokens)",
                "Check if the prompt is appropriate",
                "Try with a different provider",
            ],
            recoverable=True,
        )


class ContentTooShortError(ContentGenerationError):
    """Generated content is too short"""

    def __init__(self, content_type: str, length: int, min_length: int = 100):
        super().__init__(
            f"Generated content for {content_type} is too short ({length} characters, minimum {min_length})",
            content_type=content_type,
            error_code=ErrorCode.CONTENT_TOO_SHORT,
            details={"actual_length": length, "minimum_length": min_length},
            suggestions=[
                "Increase max_tokens parameter",
                "Try with a different AI model",
                "Adjust the prompt to request more detailed content",
                "Lower the temperature for more focused output",
            ],
            recoverable=True,
        )


class TemplateError(EduBriefError):
    """Template and prompt errors"""

    def __init__(self, message: str, template_type: Optional[str] = None, **kwargs):
        super().__init__(message, **kwargs)
        if template_type:
            self.details["template_type"] = template_type


class TemplateNotFoundError(TemplateError):
    """Template or prompt file not found"""

    def __init__(self, template_path: str, template_type: str):
        super().__init__(
            f"{template_type.title()} not found: {template_path}",
            template_type=template_type,
            error_code=ErrorCode.TEMPLATE_NOT_FOUND,
            details={"template_path": template_path},
            suggestions=[
                f"Create the {template_type} file",
                f"Check if the {template_type} path is correct",
                f"Ensure the {template_type} file is readable",
                "Use an existing template as reference",
            ],
            recoverable=True,
        )


class ValidationError(EduBriefError):
    """Input validation errors"""

    def __init__(
        self, message: str, field: Optional[str] = None, value: Optional[Any] = None, **kwargs
    ):
        super().__init__(message, **kwargs)
        if field:
            self.details["field"] = field
        if value is not None:
            self.details["value"] = value


class ParameterOutOfRangeError(ValidationError):
    """Parameter value out of valid range"""

    def __init__(self, parameter: str, value: Any, min_value: Any, max_value: Any):
        super().__init__(
            f"Parameter {parameter} value {value} is out of range [{min_value}, {max_value}]",
            field=parameter,
            value=value,
            error_code=ErrorCode.PARAMETER_OUT_OF_RANGE,
            details={"min_value": min_value, "max_value": max_value},
            suggestions=[
                f"Use a value between {min_value} and {max_value}",
                "Check the parameter documentation for valid ranges",
            ],
            recoverable=True,
        )


class DependencyError(EduBriefError):
    """Missing dependency errors"""

    def __init__(self, dependency: str, install_command: Optional[str] = None):
        message = f"Required dependency not found: {dependency}"

        suggestions = ["Install the missing dependency"]
        if install_command:
            suggestions.append(f"Run: {install_command}")

        super().__init__(
            message,
            error_code=ErrorCode.DEPENDENCY_MISSING,
            details={"dependency": dependency},
            suggestions=suggestions,
            recoverable=True,
        )


class OperationCancelledError(EduBriefError):
    """Operation was cancelled by user"""

    def __init__(self, operation: Optional[str] = None):
        message = "Operation cancelled by user"
        if operation:
            message = f"{operation} cancelled by user"

        super().__init__(
            message,
            error_code=ErrorCode.OPERATION_CANCELLED,
            details={"operation": operation},
            recoverable=False,
        )


def format_error_for_user(error: Exception) -> str:
    """Format error message for user-friendly display"""
    if isinstance(error, EduBriefError):
        message = str(error)
        if error.suggestions:
            message += "\n\nSuggestions:"
            for suggestion in error.suggestions:
                message += f"\n  • {suggestion}"
        return message
    else:
        return f"Unexpected error: {str(error)}"


def is_recoverable_error(error: Exception) -> bool:
    """Check if an error is recoverable"""
    if isinstance(error, EduBriefError):
        return error.recoverable
    return False


def get_error_code(error: Exception) -> Optional[ErrorCode]:
    """Get error code from exception"""
    if isinstance(error, EduBriefError):
        return error.error_code
    return None
