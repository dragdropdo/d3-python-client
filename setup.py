"""Setup configuration for dragdropdo-sdk"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="dragdropdo-sdk",
    version="1.0.0",
    author="",
    description="Official Python client library for the D3 Business API",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/dragdropdo/dragdropdo-sdk-python",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: ISC License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.28.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "responses>=0.23.0",
            "black>=22.0.0",
            "mypy>=1.0.0",
        ],
    },
)

