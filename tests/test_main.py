import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from main import AIClient, AIProvider, ContentGenerator, EduBrief, GenerationConfig


class TestEduBrief(unittest.TestCase):

    def setUp(self):
        """Set up for tests."""
        # Create temporary directory for test files
        self.test_dir = tempfile.mkdtemp()
        self.prompts_dir = Path(self.test_dir) / "prompts"
        self.output_dir = Path(self.test_dir) / "output"
        self.cache_dir = Path(self.test_dir) / ".cache"

        # Create directories
        self.prompts_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)
        self.cache_dir.mkdir(exist_ok=True)

        # Create test prompt file
        (self.prompts_dir / "test_content.txt").write_text("Test prompt for content generation")

        # Create dummy PDF file
        self.pdf_path = os.path.join(self.test_dir, "test.pdf")
        with open(self.pdf_path, "wb") as f:
            f.write(b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n")

        # Mock environment variables
        self.env_patcher = patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "sk-test-key-123",
                "GEMINI_API_KEY": "test-gemini-key-456",
                "AI_PROVIDER": "auto",
            },
        )
        self.env_patcher.start()

    def tearDown(self):
        """Tear down after tests."""
        # Clean up temporary directory
        shutil.rmtree(self.test_dir)
        self.env_patcher.stop()

    @patch("main.Path.cwd")
    def test_init(self, mock_cwd):
        """Test initialization of EduBrief."""
        mock_cwd.return_value = Path(self.test_dir)

        with patch("main.Path") as mock_path:
            # Mock the Path constructor to return our test directories
            def path_side_effect(path_str):
                if path_str == "prompts":
                    return self.prompts_dir
                elif path_str == "output":
                    return self.output_dir
                elif path_str == ".cache":
                    return self.cache_dir
                elif path_str == "templates":
                    return Path(self.test_dir) / "templates"
                return Path(path_str)

            mock_path.side_effect = path_side_effect

            app = EduBrief()
            self.assertIsInstance(app.config, GenerationConfig)
            self.assertIsInstance(app.generator, ContentGenerator)
            self.assertIn("test_content", app.AVAILABLE_CONTENT_TYPES)

    @patch("main.Path.cwd")
    def test_get_available_content_types(self, mock_cwd):
        """Test that available content types are discovered correctly."""
        mock_cwd.return_value = Path(self.test_dir)

        with patch("main.Path") as mock_path:

            def path_side_effect(path_str):
                if path_str == "prompts":
                    return self.prompts_dir
                elif path_str == "output":
                    return self.output_dir
                elif path_str == ".cache":
                    return self.cache_dir
                elif path_str == "templates":
                    return Path(self.test_dir) / "templates"
                return Path(path_str)

            mock_path.side_effect = path_side_effect

            app = EduBrief()
            self.assertIn("test_content", app.AVAILABLE_CONTENT_TYPES)
            self.assertEqual(len(app.AVAILABLE_CONTENT_TYPES), 1)

    @patch("main.Path.cwd")
    def test_validate_inputs_valid(self, mock_cwd):
        """Test input validation with valid inputs."""
        mock_cwd.return_value = Path(self.test_dir)

        with patch("main.Path") as mock_path:

            def path_side_effect(path_str):
                if path_str == "prompts":
                    return self.prompts_dir
                elif path_str == "output":
                    return self.output_dir
                elif path_str == ".cache":
                    return self.cache_dir
                elif path_str == "templates":
                    return Path(self.test_dir) / "templates"
                return Path(path_str)

            mock_path.side_effect = path_side_effect

            app = EduBrief()
            # Should not raise any exception
            app.validate_inputs(self.pdf_path, ["test_content"])

    @patch("main.Path.cwd")
    def test_validate_inputs_invalid_content_type(self, mock_cwd):
        """Test input validation with invalid content type."""
        mock_cwd.return_value = Path(self.test_dir)

        with patch("main.Path") as mock_path:

            def path_side_effect(path_str):
                if path_str == "prompts":
                    return self.prompts_dir
                elif path_str == "output":
                    return self.output_dir
                elif path_str == ".cache":
                    return self.cache_dir
                elif path_str == "templates":
                    return Path(self.test_dir) / "templates"
                return Path(path_str)

            mock_path.side_effect = path_side_effect

            app = EduBrief()
            with self.assertRaises(ValueError) as context:
                app.validate_inputs(self.pdf_path, ["invalid_content"])
            self.assertIn("Invalid content types", str(context.exception))

    @patch("main.Path.cwd")
    def test_validate_inputs_missing_pdf(self, mock_cwd):
        """Test input validation with non-existent PDF."""
        mock_cwd.return_value = Path(self.test_dir)

        with patch("main.Path") as mock_path:

            def path_side_effect(path_str):
                if path_str == "prompts":
                    return self.prompts_dir
                elif path_str == "output":
                    return self.output_dir
                elif path_str == ".cache":
                    return self.cache_dir
                elif path_str == "templates":
                    return Path(self.test_dir) / "templates"
                return Path(path_str)

            mock_path.side_effect = path_side_effect

            app = EduBrief()
            with self.assertRaises(FileNotFoundError):
                app.validate_inputs("non_existent.pdf", ["test_content"])

    @patch("main.Path.cwd")
    def test_validate_inputs_non_pdf_file(self, mock_cwd):
        """Test input validation with non-PDF file."""
        mock_cwd.return_value = Path(self.test_dir)

        # Create a non-PDF file
        txt_file = os.path.join(self.test_dir, "test.txt")
        with open(txt_file, "w") as f:
            f.write("This is not a PDF")

        with patch("main.Path") as mock_path:

            def path_side_effect(path_str):
                if path_str == "prompts":
                    return self.prompts_dir
                elif path_str == "output":
                    return self.output_dir
                elif path_str == ".cache":
                    return self.cache_dir
                elif path_str == "templates":
                    return Path(self.test_dir) / "templates"
                return Path(path_str)

            mock_path.side_effect = path_side_effect

            app = EduBrief()
            with self.assertRaises(ValueError) as context:
                app.validate_inputs(txt_file, ["test_content"])
            self.assertIn("must be a PDF", str(context.exception))

    def test_generation_config_defaults(self):
        """Test GenerationConfig default values."""
        config = GenerationConfig(
            provider=AIProvider.AUTO, openai_api_key="test-key", gemini_api_key="test-key"
        )

        self.assertEqual(config.provider, AIProvider.AUTO)
        self.assertEqual(config.model, "auto")
        self.assertEqual(config.temperature, 0.7)
        self.assertEqual(config.max_tokens, 4000)
        self.assertEqual(config.timeout, 60)
        self.assertEqual(config.max_retries, 3)

    def test_ai_provider_enum(self):
        """Test AIProvider enum values."""
        self.assertEqual(AIProvider.OPENAI.value, "openai")
        self.assertEqual(AIProvider.GEMINI.value, "gemini")
        self.assertEqual(AIProvider.AUTO.value, "auto")

    def test_content_generator_init(self):
        """Test ContentGenerator initialization."""
        config = GenerationConfig(
            provider=AIProvider.AUTO, openai_api_key="test-key", gemini_api_key="test-key"
        )

        with patch("main.Path") as mock_path:
            mock_path.return_value.mkdir = Mock()
            generator = ContentGenerator(config)
            self.assertEqual(generator.config, config)
            self.assertIsInstance(generator.ai_client, AIClient)

    def test_ai_client_init_with_keys(self):
        """Test AIClient initialization with API keys."""
        config = GenerationConfig(
            provider=AIProvider.AUTO, openai_api_key="sk-test-key", gemini_api_key="test-gemini-key"
        )

        client = AIClient(config)
        self.assertTrue(client.has_openai)
        self.assertTrue(client.has_gemini)

    def test_ai_client_init_no_keys(self):
        """Test AIClient initialization without API keys."""
        config = GenerationConfig(
            provider=AIProvider.AUTO, openai_api_key=None, gemini_api_key=None
        )

        with self.assertRaises(ValueError) as context:
            AIClient(config)
        self.assertIn("At least one API key", str(context.exception))


class TestConfigurationLoading(unittest.TestCase):
    """Test configuration loading from environment."""

    def test_load_config_openai_only(self):
        """Test loading config with only OpenAI key."""
        with patch.dict(
            os.environ, {"OPENAI_API_KEY": "sk-test-key", "AI_PROVIDER": "openai"}, clear=True
        ):
            with patch("main.Path") as mock_path:
                mock_path.return_value.exists.return_value = True
                mock_path.return_value.glob.return_value = []

                app = EduBrief()
                self.assertEqual(app.config.provider, AIProvider.OPENAI)
                self.assertEqual(app.config.openai_api_key, "sk-test-key")
                self.assertIsNone(app.config.gemini_api_key)

    def test_load_config_gemini_only(self):
        """Test loading config with only Gemini key."""
        with patch.dict(
            os.environ, {"GEMINI_API_KEY": "test-gemini-key", "AI_PROVIDER": "gemini"}, clear=True
        ):
            with patch("main.Path") as mock_path:
                mock_path.return_value.exists.return_value = True
                mock_path.return_value.glob.return_value = []

                app = EduBrief()
                self.assertEqual(app.config.provider, AIProvider.GEMINI)
                self.assertEqual(app.config.gemini_api_key, "test-gemini-key")
                self.assertIsNone(app.config.openai_api_key)

    def test_load_config_no_keys(self):
        """Test loading config without any keys."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("main.Path") as mock_path:
                mock_path.return_value.exists.return_value = True
                mock_path.return_value.glob.return_value = []

                with self.assertRaises(ValueError) as context:
                    EduBrief()
                self.assertIn("At least one API key is required", str(context.exception))


if __name__ == "__main__":
    unittest.main()
