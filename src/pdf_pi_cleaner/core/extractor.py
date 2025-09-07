"""PDF text extraction and layout analysis using PyMuPDF."""

import fitz
import logging
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TextSpan:
    """Represents a text span with position and formatting information."""
    text: str
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    font: str
    size: float
    flags: int
    color: int
    page_num: int


@dataclass
class ExtractedContent:
    """Container for extracted PDF content."""
    text_spans: List[TextSpan]
    raw_text: str
    page_count: int
    metadata: Dict[str, Any]


class PDFExtractor:
    """Extracts text and layout information from PDF files using PyMuPDF."""
    
    def __init__(self):
        """Initialize the PDF extractor."""
        self.logger = logging.getLogger(__name__)
    
    def extract_content(self, pdf_path: Path) -> ExtractedContent:
        """
        Extract text content and layout information from a PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            ExtractedContent with text spans and metadata
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
            ValueError: If file is not a valid PDF
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        try:
            doc = fitz.open(str(pdf_path))
            
            if doc.is_pdf is False:
                raise ValueError(f"File is not a valid PDF: {pdf_path}")
            
            self.logger.info(f"Extracting content from {pdf_path} ({doc.page_count} pages)")
            
            text_spans = []
            raw_text_parts = []
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                
                # Extract text with detailed formatting information
                text_dict = page.get_text("dict")
                page_spans = self._extract_page_spans(text_dict, page_num)
                text_spans.extend(page_spans)
                
                # Extract raw text for full-text operations
                raw_text_parts.append(page.get_text())
            
            metadata = self._extract_metadata(doc)
            doc.close()
            
            return ExtractedContent(
                text_spans=text_spans,
                raw_text='\n'.join(raw_text_parts),
                page_count=len(raw_text_parts),
                metadata=metadata
            )
            
        except Exception as e:
            self.logger.error(f"Error extracting PDF content: {e}")
            raise ValueError(f"Failed to extract PDF content: {e}")
    
    def _extract_page_spans(self, text_dict: Dict, page_num: int) -> List[TextSpan]:
        """Extract text spans from a page's text dictionary."""
        spans = []
        
        for block in text_dict.get("blocks", []):
            if block.get("type") == 0:  # Text block
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if text:  # Only include non-empty text
                            text_span = TextSpan(
                                text=text,
                                bbox=tuple(span.get("bbox", [0, 0, 0, 0])),
                                font=span.get("font", ""),
                                size=span.get("size", 0),
                                flags=span.get("flags", 0),
                                color=span.get("color", 0),
                                page_num=page_num
                            )
                            spans.append(text_span)
        
        return spans
    
    def _extract_metadata(self, doc: fitz.Document) -> Dict[str, Any]:
        """Extract metadata from the PDF document."""
        metadata = doc.metadata.copy() if doc.metadata else {}
        
        # Add additional useful information
        metadata.update({
            "page_count": doc.page_count,
            "is_encrypted": doc.is_encrypted,
            "has_links": any(page.get_links() for page in doc),
            "has_annotations": any(page.annots() for page in doc)
        })
        
        return metadata
    
    def get_text_by_coordinates(self, pdf_path: Path, coordinates: List[Tuple[float, float, float, float]], 
                               page_num: int = 0) -> List[str]:
        """
        Extract text from specific coordinate regions.
        
        Args:
            pdf_path: Path to the PDF file
            coordinates: List of bounding boxes (x0, y0, x1, y1)
            page_num: Page number (0-based)
            
        Returns:
            List of extracted text strings
        """
        try:
            doc = fitz.open(str(pdf_path))
            
            if page_num >= doc.page_count:
                self.logger.warning(f"Page {page_num} doesn't exist in document")
                return []
            
            page = doc[page_num]
            extracted_texts = []
            
            for bbox in coordinates:
                rect = fitz.Rect(bbox)
                text = page.get_text("text", clip=rect).strip()
                extracted_texts.append(text)
            
            doc.close()
            return extracted_texts
            
        except Exception as e:
            self.logger.error(f"Error extracting text by coordinates: {e}")
            return []
    
    def find_text_coordinates(self, content: ExtractedContent, search_text: str) -> List[TextSpan]:
        """
        Find all text spans that contain the search text.
        
        Args:
            content: Extracted PDF content
            search_text: Text to search for
            
        Returns:
            List of matching text spans
        """
        matches = []
        search_lower = search_text.lower()
        
        for span in content.text_spans:
            if search_lower in span.text.lower():
                matches.append(span)
        
        return matches
    
    def get_page_dimensions(self, pdf_path: Path) -> List[Tuple[float, float]]:
        """
        Get dimensions (width, height) for each page.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            List of (width, height) tuples for each page
        """
        try:
            doc = fitz.open(str(pdf_path))
            dimensions = []
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                rect = page.rect
                dimensions.append((rect.width, rect.height))
            
            doc.close()
            return dimensions
            
        except Exception as e:
            self.logger.error(f"Error getting page dimensions: {e}")
            return []