"""
Enhanced CLI module for EduBrief with rich output and improved user experience.
"""

import logging
import sys
from pathlib import Path
from typing import List, Optional, Tuple

import click

try:
    from rich.console import Console
    from rich.logging import RichHandler
    from rich.panel import Panel
    from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
    from rich.prompt import Confirm, Prompt
    from rich.syntax import Syntax
    from rich.table import Table
    from rich.tree import Tree

    HAS_RICH = True
except ImportError:
    HAS_RICH = False

import os
import sys

from config import AIProvider, EduBriefConfig, get_config
from main import EduBrief
from pdf_extractor import PDFExtractor

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "tests"))
import test_api

# Initialize console
console = Console() if HAS_RICH else None


def setup_logging(config: EduBriefConfig) -> None:
    """Setup logging with optional rich handler"""
    handlers = []

    if config.log_to_console and HAS_RICH:
        handlers.append(RichHandler(console=console, rich_tracebacks=True))
    elif config.log_to_console:
        handlers.append(logging.StreamHandler())

    if config.log_file:
        handlers.append(logging.FileHandler(config.log_file))

    logging.basicConfig(
        level=getattr(logging, config.log_level.value),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )


def print_banner():
    """Print application banner"""
    if HAS_RICH and console:
        banner = """
[bold blue]EduBrief[/bold blue] - [green]Educational Content Generator[/green]
[dim]Transform PDF syllabi into comprehensive educational materials using AI[/dim]
        """.strip()
        console.print(Panel(banner, expand=False, border_style="blue"))
    else:
        print("EduBrief - Educational Content Generator")
        print("=" * 50)


def print_config_info(config: EduBriefConfig):
    """Print configuration information"""
    if HAS_RICH and console:
        table = Table(title="Configuration", show_header=True, header_style="bold magenta")
        table.add_column("Setting", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")

        table.add_row("AI Provider", config.get_provider_info())
        table.add_row("Model", config.model)
        table.add_row("Temperature", str(config.temperature))
        table.add_row("Max Tokens", str(config.max_tokens))
        table.add_row("Output Directory", str(config.output_dir))
        table.add_row("Cache Enabled", "Yes" if config.cache_extracted_pdfs else "No")

        console.print(table)
    else:
        print("\nConfiguration:")
        print(f"  AI Provider: {config.get_provider_info()}")
        print(f"  Model: {config.model}")
        print(f"  Temperature: {config.temperature}")
        print(f"  Output Directory: {config.output_dir}")


def print_available_content_types(content_types: List[str]):
    """Print available content types"""
    if HAS_RICH and console:
        tree = Tree("[bold]Available Content Types[/bold]")
        for content_type in content_types:
            tree.add(f"[green]{content_type}[/green]")
        console.print(tree)
    else:
        print("\nAvailable Content Types:")
        for content_type in content_types:
            print(f"  - {content_type}")


def print_generation_summary(results: dict):
    """Print generation summary"""
    if HAS_RICH and console:
        table = Table(title="Generation Summary", show_header=True, header_style="bold magenta")
        table.add_column("Content Type", style="cyan", no_wrap=True)
        table.add_column("Status", style="bold")
        table.add_column("Output File", style="dim")
        table.add_column("Model Used", style="yellow")

        for content_type, (content, path, model_info) in results.items():
            if content:
                status = "[green]✓ Success[/green]"
                file_path = str(path) if path else "N/A"
                model = model_info or "Unknown"
            else:
                status = "[red]✗ Failed[/red]"
                file_path = "N/A"
                model = "N/A"

            table.add_row(content_type, status, file_path, model)

        console.print(table)

        # Summary stats
        successful = sum(1 for result in results.values() if result[0] is not None)
        total = len(results)

        if successful == total:
            console.print(
                f"\n[bold green]All {total} content types generated successfully! 🎉[/bold green]"
            )
        elif successful > 0:
            console.print(
                f"\n[yellow]{successful}/{total} content types generated successfully[/yellow]"
            )
        else:
            console.print(f"\n[bold red]All content generation failed ❌[/bold red]")
    else:
        print("\nGeneration Summary:")
        print("=" * 50)

        successful = 0
        for content_type, (content, path, model_info) in results.items():
            if content:
                print(f"✓ {content_type}: {path} (via {model_info})")
                successful += 1
            else:
                print(f"✗ {content_type}: Failed")

        total = len(results)
        print(f"\nTotal: {successful}/{total} successful")


def validate_pdf_file(pdf_path: str) -> Path:
    """Validate PDF file exists and is readable"""
    path = Path(pdf_path)

    if not path.exists():
        if HAS_RICH and console:
            console.print(f"[red]Error: PDF file not found: {pdf_path}[/red]")
        else:
            print(f"Error: PDF file not found: {pdf_path}")
        sys.exit(1)

    if not path.suffix.lower() == ".pdf":
        if HAS_RICH and console:
            console.print(f"[red]Error: File is not a PDF: {pdf_path}[/red]")
        else:
            print(f"Error: File is not a PDF: {pdf_path}")
        sys.exit(1)

    return path


def validate_content_types(content_types: List[str], available_types: List[str]) -> List[str]:
    """Validate content types against available types"""
    if not content_types:
        return available_types

    invalid_types = [ct for ct in content_types if ct not in available_types]
    if invalid_types:
        if HAS_RICH and console:
            console.print(f"[red]Error: Invalid content types: {', '.join(invalid_types)}[/red]")
            print_available_content_types(available_types)
        else:
            print(f"Error: Invalid content types: {', '.join(invalid_types)}")
            print(f"Available types: {', '.join(available_types)}")
        sys.exit(1)

    return content_types


def check_dependencies():
    """Check for required dependencies"""
    missing_deps = []

    # Check PDF processing libraries
    pdf_libs = []
    try:
        import PyPDF2

        pdf_libs.append("PyPDF2")
    except ImportError:
        pass

    try:
        import pdfplumber

        pdf_libs.append("pdfplumber")
    except ImportError:
        pass

    try:
        import fitz

        pdf_libs.append("PyMuPDF")
    except ImportError:
        pass

    if not pdf_libs:
        missing_deps.append("At least one PDF library (PyPDF2, pdfplumber, or PyMuPDF)")

    # Check requests
    try:
        import requests
    except ImportError:
        missing_deps.append("requests")

    # Check dotenv
    try:
        import dotenv
    except ImportError:
        missing_deps.append("python-dotenv")

    if missing_deps:
        if HAS_RICH and console:
            console.print("[red]Missing required dependencies:[/red]")
            for dep in missing_deps:
                console.print(f"  - {dep}")
            console.print("\n[yellow]Install missing dependencies with:[/yellow]")
            console.print("  pip install -r requirements.txt")
        else:
            print("Missing required dependencies:")
            for dep in missing_deps:
                print(f"  - {dep}")
            print("\nInstall missing dependencies with:")
            print("  pip install -r requirements.txt")
        sys.exit(1)

    return pdf_libs


@click.group(invoke_without_command=True)
@click.option("--config-file", "-c", type=click.Path(exists=True), help="Custom config file")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.option("--quiet", "-q", is_flag=True, help="Suppress all output except errors")
@click.pass_context
def cli(ctx, config_file, verbose, quiet):
    """EduBrief - Educational Content Generator

    Transform PDF syllabi into comprehensive educational materials using AI.
    """
    if ctx.invoked_subcommand is None:
        # Show help if no subcommand is provided
        click.echo(ctx.get_help())


@cli.command()
@click.argument("pdf_path", type=click.Path(exists=True))
@click.argument("content_types", nargs=-1)
@click.option("--output-dir", "-o", type=click.Path(), help="Output directory")
@click.option(
    "--provider", "-p", type=click.Choice(["auto", "openai", "gemini"]), help="AI provider"
)
@click.option("--model", "-m", help="AI model to use")
@click.option("--temperature", "-t", type=float, help="Generation temperature (0.0-2.0)")
@click.option("--max-tokens", type=int, help="Maximum tokens to generate")
@click.option("--no-cache", is_flag=True, help="Disable PDF caching")
@click.option("--force", "-f", is_flag=True, help="Overwrite existing output files")
@click.option("--interactive", "-i", is_flag=True, help="Interactive mode")
def generate(
    pdf_path,
    content_types,
    output_dir,
    provider,
    model,
    temperature,
    max_tokens,
    no_cache,
    force,
    interactive,
):
    """Generate educational content from PDF syllabus"""

    # Check dependencies
    pdf_libs = check_dependencies()

    if HAS_RICH and console:
        console.print(f"[dim]Available PDF libraries: {', '.join(pdf_libs)}[/dim]")

    # Load configuration
    try:
        config = get_config()
    except Exception as e:
        if HAS_RICH and console:
            console.print(f"[red]Configuration error: {e}[/red]")
        else:
            print(f"Configuration error: {e}")
        sys.exit(1)

    # Override config with CLI options
    if output_dir:
        config.output_dir = Path(output_dir)
    if provider:
        config.ai_provider = AIProvider(provider)
    if model:
        config.model = model
    if temperature is not None:
        config.temperature = temperature
    if max_tokens:
        config.max_tokens = max_tokens
    if no_cache:
        config.cache_extracted_pdfs = False

    # Setup logging
    setup_logging(config)

    # Print banner and config
    print_banner()
    print_config_info(config)

    # Validate inputs
    pdf_file = validate_pdf_file(pdf_path)

    # Get available content types (this would need to be implemented)
    # For now, using the default ones
    available_content_types = config.default_content_types

    if interactive and not content_types:
        if HAS_RICH and console:
            print_available_content_types(available_content_types)
            content_types = click.prompt(
                "Enter content types (comma-separated) or press Enter for all",
                default="",
                show_default=False,
            ).split(",")
            content_types = [ct.strip() for ct in content_types if ct.strip()]
        else:
            print("\nAvailable content types:")
            for ct in available_content_types:
                print(f"  - {ct}")
            types_input = input("\nEnter content types (comma-separated) or press Enter for all: ")
            content_types = [ct.strip() for ct in types_input.split(",") if ct.strip()]

    selected_types = validate_content_types(list(content_types), available_content_types)

    if HAS_RICH and console:
        console.print(f"\n[bold]Generating content types:[/bold] {', '.join(selected_types)}")
    else:
        print(f"\nGenerating content types: {', '.join(selected_types)}")

    # Check for existing output files
    if not force:
        existing_files = []
        for content_type in selected_types:
            output_file = config.output_dir / f"{content_type}.md"
            if output_file.exists():
                existing_files.append(str(output_file))

        if existing_files:
            if HAS_RICH and console:
                console.print("[yellow]Warning: The following output files already exist:[/yellow]")
                for file in existing_files:
                    console.print(f"  - {file}")

                if not Confirm.ask("Overwrite existing files?"):
                    console.print("[red]Aborted[/red]")
                    sys.exit(1)
            else:
                print("Warning: The following output files already exist:")
                for file in existing_files:
                    print(f"  - {file}")

                response = input("Overwrite existing files? (y/N): ")
                if response.lower() not in ["y", "yes"]:
                    print("Aborted")
                    sys.exit(1)

    # Import and run the main application
    try:
        from main import EduBrief

        app = EduBrief()

        if HAS_RICH and console:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task = progress.add_task("Generating content...", total=len(selected_types))

                results = app.run(str(pdf_file), selected_types)
                progress.update(task, completed=len(selected_types))
        else:
            print("Generating content...")
            results = app.run(str(pdf_file), selected_types)

        # Print results
        print_generation_summary(results)

        # Exit with appropriate code
        successful = sum(1 for result in results.values() if result[0] is not None)
        if successful == 0:
            sys.exit(1)
        elif successful < len(results):
            sys.exit(2)
        else:
            sys.exit(0)

    except KeyboardInterrupt:
        if HAS_RICH and console:
            console.print("\n[yellow]Operation cancelled by user[/yellow]")
        else:
            print("\nOperation cancelled by user")
        sys.exit(130)
    except Exception as e:
        if HAS_RICH and console:
            console.print(f"\n[red]Error: {e}[/red]")
            console.print_exception()
        else:
            print(f"\nError: {e}")
        sys.exit(1)


@cli.command()
def config():
    """Show current configuration"""
    try:
        config = get_config()
        print_banner()
        print_config_info(config)

        if HAS_RICH and console:
            console.print("\n[dim]Environment variables that can be set:[/dim]")
            env_vars = [
                "OPENAI_API_KEY",
                "GEMINI_API_KEY",
                "AI_PROVIDER",
                "MODEL",
                "TEMPERATURE",
                "MAX_TOKENS",
                "OUTPUT_DIR",
                "LOG_LEVEL",
            ]
            for var in env_vars:
                console.print(f"  - {var}")
        else:
            print("\nEnvironment variables that can be set:")
            env_vars = [
                "OPENAI_API_KEY",
                "GEMINI_API_KEY",
                "AI_PROVIDER",
                "MODEL",
                "TEMPERATURE",
                "MAX_TOKENS",
                "OUTPUT_DIR",
                "LOG_LEVEL",
            ]
            for var in env_vars:
                print(f"  - {var}")

    except Exception as e:
        if HAS_RICH and console:
            console.print(f"[red]Configuration error: {e}[/red]")
        else:
            print(f"Configuration error: {e}")
        sys.exit(1)


@cli.command()
def test():
    """Test API connectivity"""
    try:
        # Import and run the test script
        test_main = test_api.main
        test_main()
    except Exception as e:
        if HAS_RICH and console:
            console.print(f"[red]Test failed: {e}[/red]")
        else:
            print(f"Test failed: {e}")
        sys.exit(1)


@cli.command()
@click.argument("pdf_path", type=click.Path(exists=True))
def info(pdf_path):
    """Show PDF information without extracting content"""
    try:
        from src.pdf_extractor import PDFExtractor

        extractor = PDFExtractor()
        pdf_info = extractor.get_pdf_info(pdf_path)

        if HAS_RICH and console:
            table = Table(title=f"PDF Information: {Path(pdf_path).name}", show_header=True)
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="green")

            table.add_row("File Size", f"{pdf_info.get('file_size', 0):,} bytes")
            table.add_row("Page Count", str(pdf_info.get("page_count", "Unknown")))

            if "metadata" in pdf_info:
                metadata = pdf_info["metadata"]
                if metadata.get("title"):
                    table.add_row("Title", metadata["title"])
                if metadata.get("author"):
                    table.add_row("Author", metadata["author"])
                if metadata.get("subject"):
                    table.add_row("Subject", metadata["subject"])

            console.print(table)
        else:
            print(f"PDF Information: {Path(pdf_path).name}")
            print(f"File Size: {pdf_info.get('file_size', 0):,} bytes")
            print(f"Page Count: {pdf_info.get('page_count', 'Unknown')}")

            if "metadata" in pdf_info:
                metadata = pdf_info["metadata"]
                if metadata.get("title"):
                    print(f"Title: {metadata['title']}")
                if metadata.get("author"):
                    print(f"Author: {metadata['author']}")
                if metadata.get("subject"):
                    print(f"Subject: {metadata['subject']}")

    except Exception as e:
        if HAS_RICH and console:
            console.print(f"[red]Error reading PDF: {e}[/red]")
        else:
            print(f"Error reading PDF: {e}")
        sys.exit(1)


@cli.command()
@click.option("--all", "clear_all", is_flag=True, help="Clear all cache files")
@click.argument("pdf_path", type=click.Path(), required=False)
def clear_cache(clear_all, pdf_path):
    """Clear extraction cache"""
    try:
        from src.pdf_extractor import PDFExtractor

        extractor = PDFExtractor()

        if clear_all:
            removed = extractor.clear_cache()
            if HAS_RICH and console:
                console.print(f"[green]Cleared {removed} cache files[/green]")
            else:
                print(f"Cleared {removed} cache files")
        elif pdf_path:
            removed = extractor.clear_cache(pdf_path)
            if removed:
                if HAS_RICH and console:
                    console.print(f"[green]Cleared cache for {pdf_path}[/green]")
                else:
                    print(f"Cleared cache for {pdf_path}")
            else:
                if HAS_RICH and console:
                    console.print(f"[yellow]No cache found for {pdf_path}[/yellow]")
                else:
                    print(f"No cache found for {pdf_path}")
        else:
            click.echo("Specify --all to clear all cache or provide a PDF path")

    except Exception as e:
        if HAS_RICH and console:
            console.print(f"[red]Error clearing cache: {e}[/red]")
        else:
            print(f"Error clearing cache: {e}")
        sys.exit(1)


if __name__ == "__main__":
    cli()
