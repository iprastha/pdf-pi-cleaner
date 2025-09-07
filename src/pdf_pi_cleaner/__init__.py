"""
PDF Personal Information Cleaner

A secure Python library for anonymizing personal information in PDF files 
for AI training purposes while preserving document layout and structure.
"""

__version__ = "1.0.0"
__author__ = "PDF PI Cleaner Team"
__email__ = "info@example.com"

from .core.cleaner import PDFCleaner
from .core.detector import PIIDetector
from .core.anonymizer import DataAnonymizer
from .core.extractor import PDFExtractor
from .core.reconstructor import PDFReconstructor

__all__ = [
    "PDFCleaner",
    "PIIDetector", 
    "DataAnonymizer",
    "PDFExtractor",
    "PDFReconstructor",
]