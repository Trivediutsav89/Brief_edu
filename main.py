#!/usr/bin/env python3
"""
EduBrief - Educational Content Generator
Simple entry point that imports from src directory
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

if __name__ == "__main__":
    from cli import cli

    cli()
