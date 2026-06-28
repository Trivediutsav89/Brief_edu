#!/usr/bin/env python3
"""
EduBrief - Educational Content Generator
A robust tool for generating educational content from PDF syllabi using AI.
Supports both OpenAI and Google Gemini APIs with automatic fallback.
"""

import hashlib
import json
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import PyPDF2
import requests
from dotenv import load_dotenv

from config import AIProvider as ConfigAIProvider
from config import EduBriefConfig
from exceptions import APIError, EduBriefError
from pdf_extractor import PDFExtractor
from template_processor import TemplateProcessor

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("edubrief.log")],
)
logger = logging.getLogger(__name__)

# Use AIProvider from config module
AIProvider = ConfigAIProvider


@dataclass
class GenerationConfig:
    """Configuration for content generation"""

    provider: AIProvider
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    model: str = "auto"
    temperature: float = 0.7
    max_tokens: int = 4000
    timeout: int = 60
    max_retries: int = 3
    retry_delay: float = 1.0

    # API endpoints
    openai_base_url: str = "https://api.openai.com/v1/chat/completions"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/models"


class AIClient:
    """Unified AI client supporting multiple providers"""

    def __init__(self, config: GenerationConfig):
        """Initialize the AIClient."""
        self.config = config
        self.session = requests.Session()

        # Determine which providers are available
        self.has_openai = bool(config.openai_api_key)
        self.has_gemini = bool(config.gemini_api_key)

        if not self.has_openai and not self.has_gemini:
            raise ValueError("At least one API key (OpenAI or Gemini) is required")

    def _get_available_model(self, provider: AIProvider) -> str:
        """Get the best available model for the provider"""
        if self.config.model != "auto":
            return self.config.model

        if provider == AIProvider.OPENAI:
            return "gpt-4o"  # Default to gpt-4o as it's widely available

        elif provider == AIProvider.GEMINI:
            return "gemini-2.5-flash"  # Use Gemini 2.5 Flash for best speed/quality

        return self.config.model

    def _make_openai_request(self, prompt: str) -> str:
        """Make request to OpenAI API"""
        if not self.config.openai_api_key:
            raise ValueError("OpenAI API key not configured")

        model = self._get_available_model(AIProvider.OPENAI)

        headers = {
            "Authorization": f"Bearer {self.config.openai_api_key}",
            "Content-Type": "application/json",
        }

        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
        }

        response = self.session.post(
            self.config.openai_base_url,
            json=data,
            headers=headers,
            timeout=self.config.timeout,
        )

        response.raise_for_status()
        result = response.json()

        if "choices" not in result or not result["choices"]:
            raise ValueError("Invalid OpenAI API response format")

        content = result["choices"][0]["message"]["content"]
        if not content or not content.strip():
            raise ValueError("Empty response from OpenAI API")

        return content.strip()

    def _make_gemini_request(self, prompt: str, content_type: str = None) -> str:
        """Make request to Gemini API with enhanced timeout handling"""
        if not self.config.gemini_api_key:
            raise ValueError("Gemini API key not configured")

        model = self._get_available_model(AIProvider.GEMINI)

        # Gemini API endpoint
        url = f"{self.config.gemini_base_url}/{model}:generateContent"

        # Optimize parameters based on content type
        max_tokens = self.config.max_tokens
        temperature = self.config.temperature

        if content_type == "lab_practicals":
            # Use higher tokens for complex lab generation
            max_tokens = min(12000, max(8000, self.config.max_tokens))
            temperature = 0.7
        elif content_type in ["mcq_questions", "course_timeline", "project_ideas"]:
            max_tokens = min(10000, max(6000, self.config.max_tokens))

        data = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "topK": 40,
                "topP": 0.95,
            },
        }

        headers = {
            "Content-Type": "application/json",
            "X-goog-api-key": self.config.gemini_api_key,
        }

        logger.debug(f"Gemini request URL: {url}")
        logger.debug(f"Gemini headers: {headers}")

        # Set longer timeouts for complex generation
        if content_type == "lab_practicals":
            timeout = 180  # 3 minutes for complex lab generation
        else:
            timeout = 120  # 2 minutes for other content types

        try:
            response = self.session.post(
                url, json=data, headers=headers, timeout=timeout
            )
        except requests.exceptions.Timeout:
            logger.warning(f"Gemini request timed out after {timeout} seconds")
            raise requests.exceptions.Timeout("Gemini API request timed out")

        if response.status_code != 200:
            logger.error(f"Gemini API error: {response.status_code}")
            logger.error(f"Response: {response.text}")

        response.raise_for_status()
        result = response.json()

        if "candidates" not in result or not result["candidates"]:
            raise ValueError("Invalid Gemini API response format")

        candidate = result["candidates"][0]
        if "content" not in candidate or "parts" not in candidate["content"]:
            raise ValueError("Malformed Gemini API response")

        content = candidate["content"]["parts"][0].get("text", "")
        if not content or not content.strip():
            raise ValueError("Empty response from Gemini API")

        return content.strip()

    def generate_content(
        self, prompt: str, content_type: str = None
    ) -> Tuple[str, str]:
        """Generate content using configured AI provider with fallback"""
        last_exception = None
        providers_to_try = []

        # Determine which providers to try based on configuration
        if self.config.provider == AIProvider.AUTO:
            # Try Gemini 2.5 Flash first (fastest and highest quality), then OpenAI
            if self.has_gemini:
                providers_to_try.append(AIProvider.GEMINI)
            if self.has_openai:
                providers_to_try.append(AIProvider.OPENAI)
        elif self.config.provider == AIProvider.GEMINI:
            if self.has_gemini:
                providers_to_try.append(AIProvider.GEMINI)
            else:
                raise ValueError("Gemini API key not configured")
        elif self.config.provider == AIProvider.OPENAI:
            if self.has_openai:
                providers_to_try.append(AIProvider.OPENAI)
            else:
                raise ValueError("OpenAI API key not configured")

        if not providers_to_try:
            raise ValueError("No AI providers available")

        # Try each provider with retries
        for provider in providers_to_try:
            max_attempts = self.config.max_retries

            for attempt in range(max_attempts):
                try:
                    logger.debug(f"Trying {provider.value} (attempt {attempt + 1})")

                    # Use the passed content_type parameter

                    if provider == AIProvider.OPENAI:
                        content = self._make_openai_request(prompt)
                        model_used = self._get_available_model(AIProvider.OPENAI)
                        return content, f"OpenAI/{model_used}"

                    elif provider == AIProvider.GEMINI:
                        content = self._make_gemini_request(prompt, content_type)
                        model_used = self._get_available_model(AIProvider.GEMINI)
                        return content, f"Gemini/{model_used}"

                except requests.exceptions.Timeout:
                    last_exception = f"{provider.value}: Request timed out"
                    logger.warning(f"{provider.value} timeout on attempt {attempt + 1}")
                    # Continue with retries instead of failing fast

                except requests.exceptions.ConnectionError:
                    last_exception = f"{provider.value}: Connection error"
                    logger.warning(
                        f"{provider.value} connection error on attempt {attempt + 1}"
                    )

                except requests.exceptions.HTTPError as e:
                    if e.response.status_code == 429:
                        # Rate limiting
                        retry_after = int(e.response.headers.get("retry-after", 60))
                        logger.warning(
                            f"{provider.value} rate limited. Waiting {retry_after} seconds..."
                        )
                        time.sleep(retry_after)
                        continue

                    last_exception = (
                        f"{provider.value}: HTTP error {e.response.status_code}"
                    )
                    logger.warning(
                        f"{provider.value} HTTP error on attempt {attempt + 1}: {e}"
                    )

                    # For certain HTTP errors, don't retry with the same provider
                    if e.response.status_code in [401, 403, 404]:
                        break

                except Exception as e:
                    last_exception = f"{provider.value}: {str(e)}"
                    logger.warning(
                        f"{provider.value} error on attempt {attempt + 1}: {e}"
                    )

                # Wait before retry (shorter delays for faster retries)
                if attempt < max_attempts - 1:
                    delay = min(2.0, self.config.retry_delay * (1.5**attempt))
                    logger.info(f"Retrying {provider.value} in {delay} seconds...")
                    time.sleep(delay)

            # If we've exhausted retries for this provider, try the next one
            logger.warning(
                f"All attempts failed for {provider.value}, trying next provider..."
            )

        # If we get here, all providers failed
        raise RuntimeError(f"All AI providers failed. Last error: {last_exception}")


class ContentGenerator:
    """Robust content generator with multiple AI provider support and template rendering"""

    def __init__(self, config: GenerationConfig):
        """Initialize the ContentGenerator."""
        self.config = config
        self.ai_client = AIClient(config)

        # Setup directories
        self.templates_dir = Path("templates")
        self.prompts_dir = Path("prompts")
        self.output_dir = Path("output")
        self.cache_dir = Path(".cache")

        # Create directories if they don't exist
        for directory in [
            self.templates_dir,
            self.prompts_dir,
            self.output_dir,
            self.cache_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

        # Initialize template processor
        self.template_processor = TemplateProcessor(self.templates_dir)

    def _get_cache_path(self, pdf_path: str) -> Path:
        """Generate cache path for PDF content"""
        pdf_hash = hashlib.md5(Path(pdf_path).read_bytes()).hexdigest()
        return self.cache_dir / f"{pdf_hash}.txt"

    def extract_pdf_text(self, pdf_path: str) -> str:
        """Extract text from PDF with caching and error handling"""
        cache_path = self._get_cache_path(pdf_path)

        # Check cache first
        if cache_path.exists():
            logger.info(f"Using cached PDF content from {cache_path}")
            return cache_path.read_text(encoding="utf-8")

        logger.info(f"Extracting text from PDF: {pdf_path}")
        text_content = ""

        try:
            with open(pdf_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)

                if len(pdf_reader.pages) == 0:
                    raise ValueError("PDF contains no pages")

                for page_num, page in enumerate(pdf_reader.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            text_content += f"\n--- Page {page_num} ---\n{page_text}\n"
                    except Exception as e:
                        logger.warning(
                            f"Failed to extract text from page {page_num}: {e}"
                        )
                        continue

                if not text_content.strip():
                    raise ValueError("No readable text found in PDF")

                # Cache the extracted text
                cache_path.write_text(text_content, encoding="utf-8")
                logger.info(f"Cached PDF content to {cache_path}")

        except Exception as e:
            logger.error(f"Failed to extract PDF text: {e}")
            raise ValueError(f"PDF extraction failed: {e}")

        logger.info(f"Successfully extracted {len(text_content)} characters from PDF")
        return text_content

    def load_prompt(self, content_type: str) -> str:
        """Load prompt template with validation"""
        prompt_file = self.prompts_dir / f"{content_type}.txt"

        if not prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_file}")

        try:
            prompt = prompt_file.read_text(encoding="utf-8").strip()
            if not prompt:
                raise ValueError(f"Prompt file is empty: {prompt_file}")
            return prompt
        except Exception as e:
            logger.error(f"Failed to load prompt {content_type}: {e}")
            raise

    def generate_content(
        self, syllabus_text: str, content_type: str
    ) -> Tuple[str, str]:
        """Generate content for a specific type"""
        logger.info(f"Generating {content_type}...")

        try:
            prompt = self.load_prompt(content_type)
            full_prompt = f"{prompt}\n\nSyllabus Content:\n{syllabus_text}"

            # Log prompt length for debugging
            logger.debug(f"Prompt length: {len(full_prompt)} characters")

            content, model_info = self.ai_client.generate_content(
                full_prompt, content_type
            )

            # Validate generated content
            if len(content) < 100:
                logger.warning(
                    f"Generated content for {content_type} seems too short: {len(content)} characters"
                )

            logger.info(
                f"Successfully generated {content_type} using {model_info} ({len(content)} characters)"
            )
            return content, model_info

        except Exception as e:
            logger.error(f"Failed to generate {content_type}: {e}")
            raise

    def save_content(
        self, content: str, content_type: str, model_info: str, timestamp: str
    ) -> Path:
        """Save generated content using templates with structured data extraction"""
        filename = f"{content_type}.md"
        output_file = self.output_dir / filename

        try:
            # Extract structured data from AI-generated content
            logger.info(f"Extracting structured data for {content_type}")
            structured_data = self.template_processor.extract_structured_data(
                content, content_type
            )

            # Add metadata to structured data
            structured_data.update(
                {
                    "generation_date": timestamp,
                    "model_info": model_info,
                    "provider": self.config.provider.value,
                    "content_type": content_type,
                }
            )

            # Render using template
            logger.info(f"Rendering {content_type} using template")
            if self.template_processor.has_template(content_type):
                rendered_content = self.template_processor.render_template(
                    content_type, structured_data, model_info
                )
            else:
                logger.warning(f"No template found for {content_type}, using fallback")
                # Fallback: add metadata header to raw content
                metadata = f"""<!-- Generated by EduBrief -->
<!-- Content Type: {content_type} -->
<!-- Generated: {timestamp} -->
<!-- Model: {model_info} -->
<!-- Provider: {self.config.provider.value} -->

"""
                rendered_content = metadata + content

            # Save the rendered content
            output_file.write_text(rendered_content, encoding="utf-8")
            logger.info(f"Saved {content_type} to {output_file}")
            return output_file

        except Exception as e:
            logger.error(f"Failed to save {content_type}: {e}")
            # Fallback: save raw content with basic metadata
            try:
                metadata = f"""<!-- Generated by EduBrief -->
<!-- Content Type: {content_type} -->
<!-- Generated: {timestamp} -->
<!-- Model: {model_info} -->
<!-- Provider: {self.config.provider.value} -->
<!-- Note: Template processing failed, showing raw content -->

"""
                fallback_content = metadata + content
                output_file.write_text(fallback_content, encoding="utf-8")
                logger.warning(f"Saved {content_type} with fallback formatting")
                return output_file
            except Exception as fallback_error:
                logger.error(
                    f"Even fallback save failed for {content_type}: {fallback_error}"
                )
                raise

    def generate_all_content(
        self, syllabus_text: str, content_types: List[str]
    ) -> Dict[str, Tuple[str, Path, str]]:
        """Generate all content types with progress tracking"""
        timestamp = datetime.now().isoformat()
        results = {}

        logger.info(f"Starting content generation for {len(content_types)} types")
        start_time = time.time()

        # Use full parallel processing for all content types
        max_workers = min(len(content_types), 4)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_content_type = {
                executor.submit(self.generate_content, syllabus_text, ct): ct
                for ct in content_types
            }

            for i, future in enumerate(
                as_completed(future_to_content_type, timeout=600), 1
            ):
                content_type = future_to_content_type[future]
                try:
                    content, model_info = future.result(
                        timeout=30
                    )  # Longer timeout for completed futures
                    output_path = self.save_content(
                        content, content_type, model_info, timestamp
                    )
                    results[content_type] = (content, output_path, model_info)
                except TimeoutError:
                    logger.error(f"Timeout generating {content_type}")
                    results[content_type] = (None, None, None)
                except Exception as e:
                    logger.error(f"Failed to generate {content_type}: {e}")
                    results[content_type] = (None, None, None)
                finally:
                    progress = (i / len(content_types)) * 100
                    logger.info(f"Progress: {progress:.1f}% complete")

        total_time = time.time() - start_time
        successful = sum(1 for result in results.values() if result[0] is not None)

        logger.info(f"Content generation completed in {total_time:.1f}s")
        logger.info(
            f"Successfully generated {successful}/{len(content_types)} content types"
        )

        return results


class EduBrief:
    """Main application class"""

    def __init__(self):
        """Initialize the EduBrief application."""
        self.config = self._load_config()
        self.generator = ContentGenerator(self.config)
        self.AVAILABLE_CONTENT_TYPES = self._get_available_content_types()

    def _get_available_content_types(self) -> List[str]:
        """Scan prompts directory to find available content types."""
        if not self.generator.prompts_dir.exists():
            return []
        return sorted([p.stem for p in self.generator.prompts_dir.glob("*.txt")])

    def _load_config(self) -> GenerationConfig:
        """Load configuration from environment"""
        # Get API keys
        openai_key = os.getenv("OPENAI_API_KEY")
        gemini_key = os.getenv("GEMINI_API_KEY")

        # Determine provider
        provider_str = os.getenv("AI_PROVIDER", "auto").lower()
        if provider_str == "openai":
            provider = AIProvider.OPENAI
        elif provider_str in ["gemini", "google"]:
            provider = AIProvider.GEMINI
        else:
            provider = AIProvider.AUTO

        # Validate that we have at least one API key
        if not openai_key and not gemini_key:
            raise ValueError(
                "At least one API key is required. Please set OPENAI_API_KEY or GEMINI_API_KEY in your .env file.\n"
                "You can get:\n"
                "- OpenAI API key from: https://platform.openai.com/api-keys\n"
                "- Gemini API key from: https://makersuite.google.com/app/apikey"
            )

        # Warn if specific provider is requested but key is missing
        if provider == AIProvider.OPENAI and not openai_key:
            raise ValueError("OpenAI provider requested but OPENAI_API_KEY not found")
        elif provider == AIProvider.GEMINI and not gemini_key:
            raise ValueError("Gemini provider requested but GEMINI_API_KEY not found")

        return GenerationConfig(
            provider=provider,
            openai_api_key=openai_key,
            gemini_api_key=gemini_key,
            model=os.getenv("MODEL", "auto"),
            temperature=float(os.getenv("TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("MAX_TOKENS", "4000")),
            timeout=int(os.getenv("TIMEOUT", "60")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
        )

    def validate_inputs(self, pdf_path: str, content_types: List[str]) -> None:
        """Validate input parameters"""
        # Check PDF file
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        if not pdf_path.lower().endswith(".pdf"):
            raise ValueError("Input file must be a PDF")

        # Check content types
        invalid_types = [
            ct for ct in content_types if ct not in self.AVAILABLE_CONTENT_TYPES
        ]
        if invalid_types:
            raise ValueError(
                f"Invalid content types: {invalid_types}. "
                f"Available types: {self.AVAILABLE_CONTENT_TYPES}"
            )

        # Check if prompt files exist
        missing_prompts = []
        for content_type in content_types:
            prompt_file = self.generator.prompts_dir / f"{content_type}.txt"
            if not prompt_file.exists():
                missing_prompts.append(content_type)

        if missing_prompts:
            raise FileNotFoundError(f"Missing prompt files for: {missing_prompts}")

    def run(
        self, pdf_path: str, content_types: Optional[List[str]] = None
    ) -> Dict[str, Tuple[str, Path, str]]:
        """Main execution method"""
        if content_types is None:
            content_types = self.AVAILABLE_CONTENT_TYPES

        # Log provider information
        provider_info = f"{self.config.provider.value}"
        if self.config.provider == AIProvider.AUTO:
            available = []
            if self.config.gemini_api_key:
                available.append("Gemini")
            if self.config.openai_api_key:
                available.append("OpenAI")
            provider_info += f" ({' -> '.join(available)})"

        logger.info("=" * 60)
        logger.info("EduBrief - Educational Content Generator")
        logger.info("=" * 60)
        logger.info(f"PDF: {pdf_path}")
        logger.info(f"Content types: {content_types}")
        logger.info(f"AI Provider: {provider_info}")
        logger.info(f"Model: {self.config.model}")
        logger.info(f"Output directory: {self.generator.output_dir}")

        try:
            # Validate inputs
            self.validate_inputs(pdf_path, content_types)

            # Extract PDF text
            syllabus_text = self.generator.extract_pdf_text(pdf_path)

            # Generate content
            results = self.generator.generate_all_content(syllabus_text, content_types)

            # Summary
            self._print_summary(results)

            return results

        except Exception as e:
            logger.error(f"Application error: {e}")
            raise

    def _print_summary(self, results: Dict[str, Tuple[str, Path, str]]) -> None:
        """Print generation summary"""
        logger.info("=" * 60)
        logger.info("GENERATION SUMMARY")
        logger.info("=" * 60)

        for content_type, (content, path, model_info) in results.items():
            if content:
                logger.info(f"✅ {content_type}: {path} (via {model_info})")
            else:
                logger.info(f"❌ {content_type}: Failed")

        successful = sum(1 for result in results.values() if result[0] is not None)
        logger.info(f"\nTotal: {successful}/{len(results)} successful")


def print_usage():
    """Print a brief usage message."""
    print("Usage: python main.py <pdf_path> [content_types...]")
    print("For more details, see the README.md file.")


def main():
    """Parse command-line arguments and run the application."""
    try:
        # Parse command line arguments
        if len(sys.argv) < 2 or sys.argv[1] in ["-h", "--help", "help"]:
            print_usage()
            sys.exit(0)

        pdf_path = sys.argv[1]
        content_types = sys.argv[2:] if len(sys.argv) > 2 else None

        # Initialize and run
        app = EduBrief()
        results = app.run(pdf_path, content_types)

        # Exit with appropriate code
        successful = sum(1 for result in results.values() if result[0] is not None)
        if successful == 0:
            logger.error("All content generation failed")
            sys.exit(1)
        elif successful < len(results):
            logger.warning("Some content generation failed")
            sys.exit(2)
        else:
            logger.info("All content generated successfully!")
            sys.exit(0)

    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        sys.exit(130)

    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
