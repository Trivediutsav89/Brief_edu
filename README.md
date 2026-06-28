# EduBrief - Educational Content Generator 🎓

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://github.com/pre-commit/pre-commit)

Transform PDF syllabi into comprehensive educational materials using AI. EduBrief automatically generates course timelines, MCQ questions, project ideas, lab practicals, and more from your syllabus documents.

## ✨ Features

- **Multi-Provider AI Support**: Works with OpenAI GPT and Google Gemini
- **Robust PDF Processing**: Multiple extraction methods with automatic fallback
- **Rich Content Types**: Generate timelines, questions, projects, and practicals
- **Intelligent Caching**: Cache extracted content for faster processing
- **Beautiful CLI**: Rich terminal output with progress indicators
- **Comprehensive Error Handling**: Detailed error messages with suggestions
- **Flexible Configuration**: Environment variables and CLI options
- **Production Ready**: Extensive testing and validation

## 🚀 Quick Start

### Installation

```bash
# Basic installation
pip install -r requirements.txt

# Or install with enhanced features
pip install -e ".[enhanced]"

# For development
pip install -e ".[dev,enhanced]"
```

### Setup API Keys

Create a `.env` file in the project root:

```bash
# Required: At least one API key
OPENAI_API_KEY=sk-your-openai-key-here
GEMINI_API_KEY=your-gemini-key-here

# Optional: Configuration
AI_PROVIDER=auto          # auto, openai, or gemini
MODEL=auto               # auto, gpt-4o, gemini-1.5-flash, etc.
TEMPERATURE=0.7          # 0.0-2.0
MAX_TOKENS=4000         # Maximum response length
OUTPUT_DIR=output       # Output directory
```

### Get API Keys

- **OpenAI**: Visit [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
- **Gemini**: Visit [makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)

### Basic Usage

```bash
# Generate all content types
python main.py syllabus.pdf

# Generate specific content
python main.py syllabus.pdf course_timeline mcq_questions

# Using the enhanced CLI
python -m src.cli generate syllabus.pdf --interactive

# Test API connectivity
python test_api.py
```

## 📚 Content Types

EduBrief can generate the following content types:

| Type | Description | Output |
|------|-------------|--------|
| `course_timeline` | Week-by-week course schedule | Detailed timeline with objectives and activities |
| `mcq_questions` | Multiple choice questions | Question bank with answers and explanations |
| `project_ideas` | Project suggestions | Creative project ideas with requirements |
| `lab_practicals` | Laboratory exercises | Hands-on practical sessions |

### Custom Content Types

Add your own content types by creating files in the `prompts/` directory:

1. Create `prompts/your_content_type.txt` with your prompt
2. Optionally create `templates/your_content_type.md` for formatting
3. Use: `python main.py syllabus.pdf your_content_type`

## 🛠️ Advanced Usage

### CLI Options

```bash
# Enhanced CLI with rich output
python -m src.cli generate syllabus.pdf \
    --provider openai \
    --model gpt-4o \
    --temperature 0.8 \
    --output-dir ./my-output \
    --interactive

# Check PDF information
python -m src.cli info syllabus.pdf

# Clear cache
python -m src.cli clear-cache --all

# Show configuration
python -m src.cli config
```

### Configuration Options

```bash
# AI Provider Settings
AI_PROVIDER=auto              # auto, openai, gemini
MODEL=auto                   # Specific model or auto
TEMPERATURE=0.7              # Creativity (0.0-2.0)
MAX_TOKENS=4000             # Response length
TIMEOUT=60                  # Request timeout (seconds)
MAX_RETRIES=3               # Retry attempts

# Processing Settings
MAX_CONCURRENT_GENERATIONS=3  # Parallel processing
PDF_EXTRACTION_METHOD=auto   # auto, pypdf2, pdfplumber, pymupdf
CACHE_EXTRACTED_PDFS=true   # Enable caching

# Output Settings
OUTPUT_DIR=output           # Output directory
SHOW_PROGRESS=true         # Progress bars
USE_RICH_OUTPUT=true       # Rich terminal output

# Logging Settings
LOG_LEVEL=INFO             # DEBUG, INFO, WARNING, ERROR
LOG_FILE=edubrief.log      # Log file (none to disable)
LOG_TO_CONSOLE=true        # Console logging
```

### Python API

```python
from main import EduBrief
from src.config import EduBriefConfig, AIProvider

# Create custom configuration
config = EduBriefConfig(
    ai_provider=AIProvider.OPENAI,
    model="gpt-4o",
    temperature=0.8,
    output_dir=Path("custom-output")
)

# Initialize and run
app = EduBrief(config)
results = app.run("syllabus.pdf", ["course_timeline", "mcq_questions"])

# Check results
for content_type, (content, path, model_info) in results.items():
    if content:
        print(f"✅ Generated {content_type}: {path}")
    else:
        print(f"❌ Failed to generate {content_type}")
```

## 🔧 Troubleshooting

### Common Issues

#### "No API key configured"
```bash
# Solution: Add API key to .env file
echo "OPENAI_API_KEY=sk-your-key-here" >> .env
# or
echo "GEMINI_API_KEY=your-key-here" >> .env
```

#### "PDF extraction failed"
```bash
# Install additional PDF libraries
pip install pdfplumber pymupdf

# Or try different extraction method
PDF_EXTRACTION_METHOD=pdfplumber python main.py syllabus.pdf
```

#### "Rate limit exceeded"
```bash
# Use different provider or wait
AI_PROVIDER=gemini python main.py syllabus.pdf
# or reduce concurrent generations
MAX_CONCURRENT_GENERATIONS=1 python main.py syllabus.pdf
```

#### "Empty or poor quality output"
```bash
# Increase creativity
TEMPERATURE=0.9 python main.py syllabus.pdf

# Use more powerful model
MODEL=gpt-4o python main.py syllabus.pdf

# Increase response length
MAX_TOKENS=6000 python main.py syllabus.pdf
```

### Debug Mode

```bash
# Enable detailed logging
LOG_LEVEL=DEBUG python main.py syllabus.pdf

# Test API connectivity
python test_api.py

# Validate PDF
python -m src.cli info syllabus.pdf
```

### Performance Issues

```bash
# Disable caching (uses more API calls)
CACHE_EXTRACTED_PDFS=false python main.py syllabus.pdf

# Reduce concurrent generations
MAX_CONCURRENT_GENERATIONS=1 python main.py syllabus.pdf

# Use faster model
MODEL=gpt-3.5-turbo python main.py syllabus.pdf
# or
MODEL=gemini-1.5-flash python main.py syllabus.pdf
```

## 🧪 Testing

```bash
# Run basic tests
python -m pytest

# Run with coverage
python -m pytest --cov=. --cov-report=html

# Test specific module
python -m pytest test_main.py -v

# Integration tests
python test_api.py
```

## 🔒 Security & Privacy

- **API Keys**: Stored locally in `.env` file, never transmitted
- **PDF Content**: Processed locally, only text sent to AI providers
- **Caching**: Optional local caching for efficiency
- **Logging**: Sensitive data automatically masked in logs

## 📁 Project Structure

```
EduBrief/
├── main.py                 # Main application script
├── src/                    # Enhanced modules
│   ├── config.py          # Configuration management
│   ├── cli.py             # Enhanced CLI interface
│   ├── pdf_extractor.py   # Robust PDF processing
│   └── exceptions.py      # Error handling
├── prompts/               # AI prompt templates
│   ├── course_timeline.txt
│   ├── mcq_questions.txt
│   ├── project_ideas.txt
│   └── lab_practicals.txt
├── templates/             # Output formatting templates
├── output/               # Generated content (created automatically)
├── .cache/              # PDF extraction cache (created automatically)
├── tests/               # Test files
├── .env                 # Environment configuration
├── requirements.txt     # Dependencies
└── README.md           # This file
```

## 🤝 Contributing

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/amazing-feature`
3. **Install** development dependencies: `pip install -e ".[dev]"`
4. **Setup** pre-commit hooks: `pre-commit install`
5. **Make** your changes and add tests
6. **Run** tests: `pytest`
7. **Commit** your changes: `git commit -m 'feat: add amazing feature'`
8. **Push** to the branch: `git push origin feature/amazing-feature`
9. **Open** a Pull Request

### Development Setup

```bash
# Clone repository
git clone https://github.com/your-org/edubrief.git
cd edubrief

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install development dependencies
pip install -e ".[dev,enhanced]"

# Setup pre-commit hooks
pre-commit install

# Run tests
pytest

# Format code
black .
isort .

# Type checking
mypy .
```

## 📊 Performance

- **PDF Processing**: ~2-5 seconds per PDF (cached after first run)
- **Content Generation**: ~10-30 seconds per content type
- **Memory Usage**: ~50-200MB depending on PDF size
- **API Costs**: ~$0.01-0.10 per content type (varies by provider/model)

## 🗺️ Roadmap

- [ ] **Web Interface**: Browser-based GUI
- [ ] **Batch Processing**: Process multiple PDFs
- [ ] **Custom Templates**: User-defined output formats
- [ ] **OCR Support**: Extract text from image-based PDFs
- [ ] **Multi-language**: Support for non-English syllabi
- [ ] **Integration**: LMS plugins (Moodle, Canvas, etc.)
- [ ] **Analytics**: Content quality metrics
- [ ] **Collaboration**: Team sharing and review features

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **OpenAI** for GPT models and API
- **Google** for Gemini AI models
- **PyPDF2**, **pdfplumber**, **PyMuPDF** for PDF processing
- **Rich** for beautiful terminal output
- **Pydantic** for robust configuration management

## 💬 Support

- **Documentation**: [edubrief.readthedocs.io](https://edubrief.readthedocs.io)
- **Issues**: [GitHub Issues](https://github.com/your-org/edubrief/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/edubrief/discussions)
- **Email**: support@edubrief.dev

---

**EduBrief** - Making educational content creation effortless through AI 🚀
