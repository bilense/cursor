"""
Setup script for the Industrial AI Camera System
"""
from setuptools import setup, find_packages

setup(
    name="industrial-ai-camera",
    version="1.0.0",
    description="Edge AI Camera System for Industrial Applications",
    author="",
    author_email="",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "fastapi>=0.104.1",
        "uvicorn[standard]>=0.24.0",
        "torch>=2.1.0",
        "torchvision>=0.16.0",
        "ultralytics>=8.0.200",
        "opencv-python>=4.8.1",
        "numpy>=1.24.3",
        "Pillow>=10.1.0",
        "pydantic>=2.5.0",
        "python-dotenv>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "ai-camera=backend.main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Manufacturing",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
