#!/usr/bin/env python3
from setuptools import find_packages, setup

setup(
    name="edubrief",
    version="2.0.0",
    packages=find_packages(),
    install_requires=[
        "requests>=2.25.0",
        "python-dotenv>=0.19.0",
        "PyPDF2>=3.0.0",
        "click>=8.0.0",
        "pydantic>=2.0.0",
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "edubrief=main:main",
        ],
    },
    python_requires=">=3.8",
)
