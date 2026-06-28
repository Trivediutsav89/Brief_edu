"""
Enhanced PDF extraction module with multiple fallback methods and robust error handling.
"""

import hashlib
import logging
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# PDF processing libraries
try:
    import PyPDF2

    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

try:
    import pdfplumber

    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    import fitz  # PyMuPDF

    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

logger = logging.getLogger(__name__)


class ExtractionMethod(str, Enum):
    """PDF extraction methods"""

    AUTO = "auto"
    PYPDF2 = "pypdf2"
    PDFPLUMBER = "pdfplumber"
    PYMUPDF = "pymupdf"


@dataclass
class ExtractionResult:
    """Result of PDF text extraction"""

    text: str
    method_used: str
    page_count: int
    character_count: int
    extraction_time: float
    metadata: Dict[str, Any]
    warnings: List[str]
    errors: List[str]


class PDFExtractor:
    """Robust PDF text extractor with multiple fallback methods"""

    def __init__(self, cache_dir: Optional[Path] = None, enable_caching: bool = True):
        """Initialize the PDF extractor.

        Args:
            cache_dir: Directory for caching extracted content
            enable_caching: Whether to use caching
        """
        self.cache_dir = cache_dir or Path(".cache")
        self.enable_caching = enable_caching

        if self.enable_caching:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Check available extraction methods
        self.available_methods = self._get_available_methods()
        logger.info(f"Available PDF extraction methods: {list(self.available_methods.keys())}")

    def _get_available_methods(self) -> Dict[ExtractionMethod, bool]:
        """Get available extraction methods"""
        return {
            ExtractionMethod.PYPDF2: HAS_PYPDF2,
            ExtractionMethod.PDFPLUMBER: HAS_PDFPLUMBER,
            ExtractionMethod.PYMUPDF: HAS_PYMUPDF,
        }

    def _get_cache_path(self, pdf_path: Path) -> Path:
        """Generate cache path for PDF content"""
        # Create a hash of the file path and modification time
        stat = pdf_path.stat()
        content_hash = hashlib.md5(
            f"{pdf_path.absolute()}:{stat.st_mtime}:{stat.st_size}".encode()
        ).hexdigest()
        return self.cache_dir / f"{content_hash}.json"

    def _load_from_cache(self, pdf_path: Path) -> Optional[ExtractionResult]:
        """Load extraction result from cache"""
        if not self.enable_caching:
            return None

        cache_path = self._get_cache_path(pdf_path)
        if not cache_path.exists():
            return None

        try:
            import json

            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            logger.info(f"Loaded PDF content from cache: {cache_path}")
            return ExtractionResult(**data)

        except Exception as e:
            logger.warning(f"Failed to load from cache: {e}")
            return None

    def _save_to_cache(self, pdf_path: Path, result: ExtractionResult) -> None:
        """Save extraction result to cache"""
        if not self.enable_caching:
            return

        cache_path = self._get_cache_path(pdf_path)

        try:
            import json

            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(result.__dict__, f, ensure_ascii=False, indent=2)

            logger.info(f"Cached PDF content to: {cache_path}")

        except Exception as e:
            logger.warning(f"Failed to save to cache: {e}")

    def _extract_with_pypdf2(self, pdf_path: Path) -> ExtractionResult:
        """Extract text using PyPDF2"""
        if not HAS_PYPDF2:
            raise ImportError("PyPDF2 not available")

        logger.debug("Extracting PDF text using PyPDF2")
        start_time = time.time()

        text_content = ""
        page_count = 0
        metadata = {}
        warnings = []
        errors = []

        try:
            with open(pdf_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page_count = len(pdf_reader.pages)

                if page_count == 0:
                    raise ValueError("PDF contains no pages")

                # Extract metadata
                if pdf_reader.metadata:
                    metadata.update(
                        {
                            "title": pdf_reader.metadata.get("/Title", ""),
                            "author": pdf_reader.metadata.get("/Author", ""),
                            "subject": pdf_reader.metadata.get("/Subject", ""),
                            "creator": pdf_reader.metadata.get("/Creator", ""),
                        }
                    )

                # Extract text from each page
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            text_content += f"\n--- Page {page_num} ---\n{page_text}\n"
                        else:
                            warnings.append(f"Page {page_num} appears to be empty or unreadable")
                    except Exception as e:
                        error_msg = f"Failed to extract text from page {page_num}: {e}"
                        errors.append(error_msg)
                        logger.warning(error_msg)
                        continue

                if not text_content.strip():
                    raise ValueError("No readable text found in PDF")

        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {e}")
            raise

        extraction_time = time.time() - start_time

        return ExtractionResult(
            text=text_content,
            method_used="PyPDF2",
            page_count=page_count,
            character_count=len(text_content),
            extraction_time=extraction_time,
            metadata=metadata,
            warnings=warnings,
            errors=errors,
        )

    def _extract_with_pdfplumber(self, pdf_path: Path) -> ExtractionResult:
        """Extract text using pdfplumber"""
        if not HAS_PDFPLUMBER:
            raise ImportError("pdfplumber not available")

        logger.debug("Extracting PDF text using pdfplumber")
        start_time = time.time()

        text_content = ""
        page_count = 0
        metadata = {}
        warnings = []
        errors = []

        try:
            with pdfplumber.open(pdf_path) as pdf:
                page_count = len(pdf.pages)

                if page_count == 0:
                    raise ValueError("PDF contains no pages")

                # Extract metadata
                if pdf.metadata:
                    metadata.update(
                        {
                            "title": pdf.metadata.get("Title", ""),
                            "author": pdf.metadata.get("Author", ""),
                            "subject": pdf.metadata.get("Subject", ""),
                            "creator": pdf.metadata.get("Creator", ""),
                        }
                    )

                # Extract text from each page
                for page_num, page in enumerate(pdf.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text and page_text.strip():
                            text_content += f"\n--- Page {page_num} ---\n{page_text}\n"
                        else:
                            warnings.append(f"Page {page_num} appears to be empty or unreadable")
                    except Exception as e:
                        error_msg = f"Failed to extract text from page {page_num}: {e}"
                        errors.append(error_msg)
                        logger.warning(error_msg)
                        continue

                if not text_content.strip():
                    raise ValueError("No readable text found in PDF")

        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            raise

        extraction_time = time.time() - start_time

        return ExtractionResult(
            text=text_content,
            method_used="pdfplumber",
            page_count=page_count,
            character_count=len(text_content),
            extraction_time=extraction_time,
            metadata=metadata,
            warnings=warnings,
            errors=errors,
        )

    def _extract_with_pymupdf(self, pdf_path: Path) -> ExtractionResult:
        """Extract text using PyMuPDF"""
        if not HAS_PYMUPDF:
            raise ImportError("PyMuPDF not available")

        logger.debug("Extracting PDF text using PyMuPDF")
        start_time = time.time()

        text_content = ""
        page_count = 0
        metadata = {}
        warnings = []
        errors = []

        try:
            pdf_doc = fitz.open(pdf_path)
            page_count = len(pdf_doc)

            if page_count == 0:
                raise ValueError("PDF contains no pages")

            # Extract metadata
            pdf_metadata = pdf_doc.metadata
            if pdf_metadata:
                metadata.update(
                    {
                        "title": pdf_metadata.get("title", ""),
                        "author": pdf_metadata.get("author", ""),
                        "subject": pdf_metadata.get("subject", ""),
                        "creator": pdf_metadata.get("creator", ""),
                    }
                )

            # Extract text from each page
            for page_num in range(page_count):
                try:
                    page = pdf_doc[page_num]
                    page_text = page.get_text()
                    if page_text.strip():
                        text_content += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                    else:
                        warnings.append(f"Page {page_num + 1} appears to be empty or unreadable")
                except Exception as e:
                    error_msg = f"Failed to extract text from page {page_num + 1}: {e}"
                    errors.append(error_msg)
                    logger.warning(error_msg)
                    continue

            pdf_doc.close()

            if not text_content.strip():
                raise ValueError("No readable text found in PDF")

        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            raise

        extraction_time = time.time() - start_time

        return ExtractionResult(
            text=text_content,
            method_used="PyMuPDF",
            page_count=page_count,
            character_count=len(text_content),
            extraction_time=extraction_time,
            metadata=metadata,
            warnings=warnings,
            errors=errors,
        )

    def _get_extraction_methods_order(
        self, preferred_method: ExtractionMethod
    ) -> List[ExtractionMethod]:
        """Get extraction methods in order of preference"""
        if preferred_method == ExtractionMethod.AUTO:
            # Default order: pdfplumber (most reliable), PyMuPDF (fast), PyPDF2 (fallback)
            order = [ExtractionMethod.PDFPLUMBER, ExtractionMethod.PYMUPDF, ExtractionMethod.PYPDF2]
        else:
            # Try preferred method first, then fallbacks
            order = [preferred_method]
            fallbacks = [
                ExtractionMethod.PDFPLUMBER,
                ExtractionMethod.PYMUPDF,
                ExtractionMethod.PYPDF2,
            ]
            for method in fallbacks:
                if method != preferred_method and method not in order:
                    order.append(method)

        # Filter to only available methods
        return [method for method in order if self.available_methods.get(method, False)]

    def extract_text(
        self, pdf_path: str | Path, method: ExtractionMethod = ExtractionMethod.AUTO
    ) -> ExtractionResult:
        """Extract text from PDF with automatic fallback.

        Args:
            pdf_path: Path to PDF file
            method: Extraction method to use

        Returns:
            ExtractionResult with extracted text and metadata

        Raises:
            FileNotFoundError: If PDF file doesn't exist
            ValueError: If PDF is invalid or unreadable
            RuntimeError: If all extraction methods fail
        """
        pdf_path = Path(pdf_path)

        # Validate input
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        if not pdf_path.suffix.lower() == ".pdf":
            raise ValueError(f"File is not a PDF: {pdf_path}")

        # Check cache first
        cached_result = self._load_from_cache(pdf_path)
        if cached_result:
            return cached_result

        # Get extraction methods to try
        methods_to_try = self._get_extraction_methods_order(method)

        if not methods_to_try:
            raise RuntimeError(
                "No PDF extraction libraries available. Install PyPDF2, pdfplumber, or PyMuPDF."
            )

        logger.info(f"Extracting text from PDF: {pdf_path}")
        logger.debug(f"Will try methods in order: {[m.value for m in methods_to_try]}")

        last_exception = None

        # Try each extraction method
        for extraction_method in methods_to_try:
            try:
                if extraction_method == ExtractionMethod.PYPDF2:
                    result = self._extract_with_pypdf2(pdf_path)
                elif extraction_method == ExtractionMethod.PDFPLUMBER:
                    result = self._extract_with_pdfplumber(pdf_path)
                elif extraction_method == ExtractionMethod.PYMUPDF:
                    result = self._extract_with_pymupdf(pdf_path)
                else:
                    continue

                # Validate result
                if not result.text.strip():
                    raise ValueError("No text extracted from PDF")

                logger.info(
                    f"Successfully extracted {result.character_count} characters "
                    f"from {result.page_count} pages using {result.method_used} "
                    f"in {result.extraction_time:.2f}s"
                )

                # Report warnings and errors
                if result.warnings:
                    logger.warning(f"Extraction warnings: {'; '.join(result.warnings)}")
                if result.errors:
                    logger.error(f"Extraction errors: {'; '.join(result.errors)}")

                # Save to cache
                self._save_to_cache(pdf_path, result)

                return result

            except Exception as e:
                last_exception = e
                logger.warning(f"{extraction_method.value} extraction failed: {e}")
                continue

        # All methods failed
        error_msg = (
            f"All PDF extraction methods failed for {pdf_path}. Last error: {last_exception}"
        )
        logger.error(error_msg)
        raise RuntimeError(error_msg)

    def get_pdf_info(self, pdf_path: str | Path) -> Dict[str, Any]:
        """Get basic PDF information without full text extraction.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Dictionary with PDF information
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        info = {
            "file_path": str(pdf_path),
            "file_size": pdf_path.stat().st_size,
            "file_modified": pdf_path.stat().st_mtime,
        }

        # Try to get page count and metadata with available libraries
        for method in [
            ExtractionMethod.PDFPLUMBER,
            ExtractionMethod.PYMUPDF,
            ExtractionMethod.PYPDF2,
        ]:
            if not self.available_methods.get(method, False):
                continue

            try:
                if method == ExtractionMethod.PYPDF2 and HAS_PYPDF2:
                    with open(pdf_path, "rb") as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        info["page_count"] = len(pdf_reader.pages)
                        if pdf_reader.metadata:
                            info["metadata"] = {
                                k.lstrip("/"): v for k, v in pdf_reader.metadata.items()
                            }
                        break

                elif method == ExtractionMethod.PDFPLUMBER and HAS_PDFPLUMBER:
                    with pdfplumber.open(pdf_path) as pdf:
                        info["page_count"] = len(pdf.pages)
                        if pdf.metadata:
                            info["metadata"] = pdf.metadata
                        break

                elif method == ExtractionMethod.PYMUPDF and HAS_PYMUPDF:
                    pdf_doc = fitz.open(pdf_path)
                    info["page_count"] = len(pdf_doc)
                    info["metadata"] = pdf_doc.metadata
                    pdf_doc.close()
                    break

            except Exception as e:
                logger.debug(f"Failed to get PDF info with {method.value}: {e}")
                continue

        return info

    def clear_cache(self, pdf_path: Optional[str | Path] = None) -> int:
        """Clear extraction cache.

        Args:
            pdf_path: Specific PDF to clear from cache, or None to clear all

        Returns:
            Number of cache files removed
        """
        if not self.enable_caching or not self.cache_dir.exists():
            return 0

        removed_count = 0

        if pdf_path:
            # Clear cache for specific PDF
            cache_path = self._get_cache_path(Path(pdf_path))
            if cache_path.exists():
                cache_path.unlink()
                removed_count = 1
                logger.info(f"Cleared cache for {pdf_path}")
        else:
            # Clear all cache files
            for cache_file in self.cache_dir.glob("*.json"):
                try:
                    cache_file.unlink()
                    removed_count += 1
                except Exception as e:
                    logger.warning(f"Failed to remove cache file {cache_file}: {e}")

            logger.info(f"Cleared {removed_count} cache files")

        return removed_count
