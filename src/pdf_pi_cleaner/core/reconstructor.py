"""Secure PDF reconstruction with ReportLab for anonymized output."""

import logging
import tempfile
from typing import List, Dict, Optional, Tuple, Any
from pathlib import Path
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import Color, black
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import fitz
from PIL import Image
import io

from .extractor import ExtractedContent, TextSpan
from .layout import TextReplacement, LayoutAnalyzer


class PDFReconstructor:
    """Reconstructs PDF documents with anonymized content using ReportLab."""
    
    def __init__(self, preserve_layout: bool = True):
        """
        Initialize the PDF reconstructor.
        
        Args:
            preserve_layout: Whether to preserve original layout as much as possible
        """
        self.logger = logging.getLogger(__name__)
        self.preserve_layout = preserve_layout
        self.layout_analyzer = LayoutAnalyzer()
        
        # Font mapping for common fonts
        self.font_mapping = {
            'times': 'Times-Roman',
            'times-roman': 'Times-Roman',
            'times-bold': 'Times-Bold',
            'times-italic': 'Times-Italic',
            'helvetica': 'Helvetica',
            'helvetica-bold': 'Helvetica-Bold',
            'helvetica-oblique': 'Helvetica-Oblique',
            'courier': 'Courier',
            'courier-bold': 'Courier-Bold',
            'courier-oblique': 'Courier-Oblique'
        }
    
    def reconstruct_pdf(self, original_pdf: Path, output_pdf: Path, 
                       replacements: List[TextReplacement],
                       content: ExtractedContent,
                       preserve_images: bool = True) -> bool:
        """
        Reconstruct PDF with anonymized text replacements.
        
        Args:
            original_pdf: Path to original PDF file
            output_pdf: Path for output anonymized PDF
            replacements: List of text replacements to apply
            content: Original extracted content
            preserve_images: Whether to preserve images from original
            
        Returns:
            True if reconstruction successful, False otherwise
        """
        try:
            self.logger.info(f"Reconstructing PDF: {original_pdf} -> {output_pdf}")
            
            if self.preserve_layout:
                return self._reconstruct_with_layout_preservation(
                    original_pdf, output_pdf, replacements, content, preserve_images
                )
            else:
                return self._reconstruct_simple(
                    original_pdf, output_pdf, replacements, content
                )
                
        except Exception as e:
            self.logger.error(f"PDF reconstruction failed: {e}")
            return False
    
    def _reconstruct_with_layout_preservation(self, original_pdf: Path, output_pdf: Path,
                                            replacements: List[TextReplacement],
                                            content: ExtractedContent,
                                            preserve_images: bool) -> bool:
        """Reconstruct PDF preserving original layout as much as possible."""
        # Open original PDF to get page dimensions and images
        original_doc = fitz.open(str(original_pdf))
        
        # Create canvas with proper page size
        first_page = original_doc[0]
        page_width = first_page.rect.width
        page_height = first_page.rect.height
        
        c = canvas.Canvas(str(output_pdf), pagesize=(page_width, page_height))
        
        # Group replacements by page
        page_replacements = self._group_replacements_by_page(replacements)
        
        # Extract images if preserving them
        page_images = {}
        if preserve_images:
            page_images = self._extract_images(original_doc)
        
        # Process each page
        for page_num in range(original_doc.page_count):
            c.setPageSize((page_width, page_height))
            
            # Draw preserved images first (background layer)
            if page_num in page_images:
                self._draw_page_images(c, page_images[page_num], page_width, page_height)
            
            # Draw background elements (lines, shapes, etc.)
            self._draw_background_elements(c, original_doc[page_num])
            
            # Get all text spans for this page
            page_spans = [span for span in content.text_spans if span.page_num == page_num]
            
            # Apply replacements to this page
            if page_num in page_replacements:
                modified_spans = self._apply_replacements_to_spans(
                    page_spans, page_replacements[page_num]
                )
            else:
                modified_spans = page_spans
            
            # Draw text with preserved positioning
            self._draw_text_spans(c, modified_spans, page_height)
            
            c.showPage()
        
        c.save()
        original_doc.close()
        
        self.logger.info(f"PDF reconstruction completed: {len(page_replacements)} pages processed")
        return True
    
    def _reconstruct_simple(self, original_pdf: Path, output_pdf: Path,
                          replacements: List[TextReplacement],
                          content: ExtractedContent) -> bool:
        """Simple reconstruction without strict layout preservation."""
        # Create replacement mapping
        replacement_map = {}
        for repl in replacements:
            replacement_map[repl.original_text] = repl.replacement_text
        
        # Apply replacements to text
        anonymized_text = content.raw_text
        for original, replacement in replacement_map.items():
            anonymized_text = anonymized_text.replace(original, replacement)
        
        # Create new PDF with anonymized text
        doc = SimpleDocTemplate(str(output_pdf), pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Split text into paragraphs and add to story
        paragraphs = anonymized_text.split('\n\n')
        for para in paragraphs:
            if para.strip():
                p = Paragraph(para.strip(), styles['Normal'])
                story.append(p)
                story.append(Spacer(1, 12))
        
        doc.build(story)
        return True
    
    def _group_replacements_by_page(self, replacements: List[TextReplacement]) -> Dict[int, List[TextReplacement]]:
        """Group text replacements by page number."""
        page_replacements = {}
        for repl in replacements:
            if repl.page_num not in page_replacements:
                page_replacements[repl.page_num] = []
            page_replacements[repl.page_num].append(repl)
        return page_replacements
    
    def _extract_images(self, doc: fitz.Document) -> Dict[int, List[Dict]]:
        """Extract images from original PDF for preservation."""
        page_images = {}
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            images = []
            
            # Get image list from page
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list):
                try:
                    # Extract image data
                    xref = img[0]
                    pix = fitz.Pixmap(doc, xref)
                    
                    if pix.n < 5:  # Skip CMYK images for simplicity
                        img_data = pix.tobytes("png")
                        
                        # Get image rectangle on page
                        img_rects = page.get_image_rects(img)
                        
                        for rect in img_rects:
                            images.append({
                                'data': img_data,
                                'bbox': tuple(rect),
                                'index': img_index
                            })
                    
                    pix = None  # Cleanup
                    
                except Exception as e:
                    self.logger.warning(f"Failed to extract image {img_index} from page {page_num}: {e}")
            
            if images:
                page_images[page_num] = images
        
        return page_images
    
    def _draw_page_images(self, canvas_obj: canvas.Canvas, images: List[Dict], 
                         page_width: float, page_height: float) -> None:
        """Draw preserved images on the canvas."""
        for img in images:
            try:
                # Convert image data to PIL Image
                img_data = img['data']
                pil_img = Image.open(io.BytesIO(img_data))
                
                # Get position from bbox
                x0, y0, x1, y1 = img['bbox']
                width = x1 - x0
                height = y1 - y0
                
                # Convert coordinates (PDF has origin at bottom-left, ReportLab too)
                y_pos = page_height - y1
                
                # Create temporary file for ReportLab
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                    pil_img.save(tmp.name, 'PNG')
                    
                    # Draw image on canvas
                    canvas_obj.drawImage(tmp.name, x0, y_pos, width, height, 
                                       preserveAspectRatio=True)
                    
                    # Clean up temporary file
                    Path(tmp.name).unlink(missing_ok=True)
                    
            except Exception as e:
                self.logger.warning(f"Failed to draw image: {e}")
    
    def _draw_background_elements(self, canvas_obj: canvas.Canvas, page: fitz.Page) -> None:
        """Draw background elements like lines and shapes."""
        try:
            # Get page drawings (lines, rectangles, etc.)
            drawings = page.get_drawings()
            
            for drawing in drawings:
                # Simple line drawing support
                for item in drawing.get('items', []):
                    if item[0] == 'l':  # Line
                        x1, y1, x2, y2 = item[1:5]
                        canvas_obj.line(x1, page.rect.height - y1, x2, page.rect.height - y2)
                    elif item[0] == 'r':  # Rectangle  
                        x, y, w, h = item[1:5]
                        canvas_obj.rect(x, page.rect.height - y - h, w, h, fill=0)
                        
        except Exception as e:
            self.logger.warning(f"Failed to draw background elements: {e}")
    
    def _apply_replacements_to_spans(self, spans: List[TextSpan], 
                                   replacements: List[TextReplacement]) -> List[TextSpan]:
        """Apply text replacements to text spans."""
        # Create replacement mapping
        replacement_map = {}
        for repl in replacements:
            replacement_map[repl.original_text] = repl.replacement_text
        
        # Apply replacements to spans
        modified_spans = []
        for span in spans:
            modified_text = span.text
            for original, replacement in replacement_map.items():
                if original in modified_text:
                    modified_text = modified_text.replace(original, replacement)
            
            # Create new span with modified text
            modified_span = TextSpan(
                text=modified_text,
                bbox=span.bbox,
                font=span.font,
                size=span.size,
                flags=span.flags,
                color=span.color,
                page_num=span.page_num
            )
            modified_spans.append(modified_span)
        
        return modified_spans
    
    def _draw_text_spans(self, canvas_obj: canvas.Canvas, spans: List[TextSpan], 
                        page_height: float) -> None:
        """Draw text spans on the canvas with preserved formatting."""
        for span in spans:
            if not span.text.strip():
                continue
                
            try:
                # Set font and size
                font_name = self._get_reportlab_font(span.font)
                canvas_obj.setFont(font_name, span.size)
                
                # Set color
                color = self._convert_color(span.color)
                canvas_obj.setFillColor(color)
                
                # Calculate position (convert from PDF coordinates)
                x = span.bbox[0]
                y = page_height - span.bbox[3]  # Convert Y coordinate
                
                # Draw text
                canvas_obj.drawString(x, y, span.text)
                
            except Exception as e:
                self.logger.warning(f"Failed to draw text span '{span.text}': {e}")
    
    def _get_reportlab_font(self, original_font: str) -> str:
        """Map original font to ReportLab-compatible font."""
        if not original_font:
            return 'Helvetica'
        
        font_lower = original_font.lower()
        
        # Check direct mapping
        if font_lower in self.font_mapping:
            return self.font_mapping[font_lower]
        
        # Heuristic mapping based on font family
        if 'times' in font_lower:
            if 'bold' in font_lower:
                return 'Times-Bold'
            elif 'italic' in font_lower:
                return 'Times-Italic'
            else:
                return 'Times-Roman'
        elif 'helvetica' in font_lower or 'arial' in font_lower:
            if 'bold' in font_lower:
                return 'Helvetica-Bold'
            elif 'oblique' in font_lower or 'italic' in font_lower:
                return 'Helvetica-Oblique'
            else:
                return 'Helvetica'
        elif 'courier' in font_lower:
            if 'bold' in font_lower:
                return 'Courier-Bold'
            elif 'oblique' in font_lower:
                return 'Courier-Oblique'
            else:
                return 'Courier'
        
        # Default fallback
        return 'Helvetica'
    
    def _convert_color(self, color_int: int) -> Color:
        """Convert integer color to ReportLab Color object."""
        if color_int == 0:
            return black
        
        try:
            # Extract RGB components from integer
            r = (color_int >> 16) & 0xFF
            g = (color_int >> 8) & 0xFF
            b = color_int & 0xFF
            
            return Color(r/255.0, g/255.0, b/255.0)
        except:
            return black
    
    def create_anonymization_report(self, output_path: Path, 
                                  replacements: List[TextReplacement],
                                  stats: Dict[str, Any]) -> bool:
        """
        Create a report of anonymization actions performed.
        
        Args:
            output_path: Path for the report PDF
            replacements: List of text replacements made
            stats: Statistics about the anonymization process
            
        Returns:
            True if report created successfully
        """
        try:
            doc = SimpleDocTemplate(str(output_path), pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            
            # Title
            title = Paragraph("PDF Anonymization Report", styles['Title'])
            story.append(title)
            story.append(Spacer(1, 20))
            
            # Summary statistics
            summary = Paragraph("Summary", styles['Heading1'])
            story.append(summary)
            
            summary_text = f"""
            Total replacements made: {len(replacements)}<br/>
            Pages processed: {stats.get('page_count', 'N/A')}<br/>
            PII types found: {', '.join(str(t) for t in stats.get('pii_types', []))}<br/>
            Processing time: {stats.get('processing_time', 'N/A')} seconds
            """
            
            summary_para = Paragraph(summary_text, styles['Normal'])
            story.append(summary_para)
            story.append(Spacer(1, 20))
            
            # Detailed replacements (first 50 to avoid huge reports)
            if replacements:
                details = Paragraph("Sample Replacements", styles['Heading1'])
                story.append(details)
                
                for i, repl in enumerate(replacements[:50]):
                    repl_text = f"{i+1}. '{repl.original_text}' → '{repl.replacement_text}' (Page {repl.page_num + 1})"
                    repl_para = Paragraph(repl_text, styles['Normal'])
                    story.append(repl_para)
                
                if len(replacements) > 50:
                    more = Paragraph(f"... and {len(replacements) - 50} more replacements", styles['Italic'])
                    story.append(more)
            
            doc.build(story)
            self.logger.info(f"Anonymization report created: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to create anonymization report: {e}")
            return False