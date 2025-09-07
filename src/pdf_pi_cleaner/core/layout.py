"""Layout analysis and coordinate extraction for precise text positioning."""

import logging
from typing import List, Dict, Tuple, Optional, NamedTuple
from dataclasses import dataclass
from collections import defaultdict
import numpy as np
from .extractor import TextSpan, ExtractedContent
from .detector import PIIMatch


@dataclass
class LayoutRegion:
    """Represents a distinct region in the PDF layout."""
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    spans: List[TextSpan]
    region_type: str  # header, body, footer, sidebar, etc.
    page_num: int


@dataclass
class TextReplacement:
    """Represents a text replacement with precise positioning."""
    original_text: str
    replacement_text: str
    bbox: Tuple[float, float, float, float]
    page_num: int
    font: str
    size: float
    color: int


class LayoutAnalyzer:
    """Analyzes PDF layout and provides precise coordinate mapping for text replacement."""
    
    def __init__(self):
        """Initialize the layout analyzer."""
        self.logger = logging.getLogger(__name__)
    
    def analyze_layout(self, content: ExtractedContent) -> List[LayoutRegion]:
        """
        Analyze the layout structure of PDF pages.
        
        Args:
            content: Extracted PDF content
            
        Returns:
            List of identified layout regions
        """
        regions = []
        
        # Group spans by page
        pages = self._group_spans_by_page(content.text_spans)
        
        for page_num, spans in pages.items():
            page_regions = self._analyze_page_layout(spans, page_num)
            regions.extend(page_regions)
        
        self.logger.info(f"Identified {len(regions)} layout regions across {len(pages)} pages")
        return regions
    
    def _group_spans_by_page(self, spans: List[TextSpan]) -> Dict[int, List[TextSpan]]:
        """Group text spans by page number."""
        pages = defaultdict(list)
        for span in spans:
            pages[span.page_num].append(span)
        return dict(pages)
    
    def _analyze_page_layout(self, spans: List[TextSpan], page_num: int) -> List[LayoutRegion]:
        """Analyze layout of a single page."""
        if not spans:
            return []
        
        # Sort spans by vertical position (top to bottom)
        sorted_spans = sorted(spans, key=lambda s: s.bbox[1])
        
        # Calculate page bounds
        min_x = min(span.bbox[0] for span in spans)
        max_x = max(span.bbox[2] for span in spans)
        min_y = min(span.bbox[1] for span in spans)
        max_y = max(span.bbox[3] for span in spans)
        
        page_height = max_y - min_y
        
        regions = []
        
        # Identify header region (top 15% of page)
        header_threshold = min_y + (page_height * 0.15)
        header_spans = [s for s in spans if s.bbox[1] < header_threshold]
        
        if header_spans:
            header_bbox = self._calculate_region_bbox(header_spans)
            regions.append(LayoutRegion(
                bbox=header_bbox,
                spans=header_spans,
                region_type="header",
                page_num=page_num
            ))
        
        # Identify footer region (bottom 15% of page)
        footer_threshold = max_y - (page_height * 0.15)
        footer_spans = [s for s in spans if s.bbox[3] > footer_threshold]
        
        if footer_spans:
            footer_bbox = self._calculate_region_bbox(footer_spans)
            regions.append(LayoutRegion(
                bbox=footer_bbox,
                spans=footer_spans,
                region_type="footer",
                page_num=page_num
            ))
        
        # Main body region (everything else)
        body_spans = [s for s in spans 
                     if s not in header_spans and s not in footer_spans]
        
        if body_spans:
            # Further analyze body for columns/sections
            body_regions = self._analyze_body_layout(body_spans, page_num)
            regions.extend(body_regions)
        
        return regions
    
    def _analyze_body_layout(self, spans: List[TextSpan], page_num: int) -> List[LayoutRegion]:
        """Analyze the body layout for columns and sections."""
        if not spans:
            return []
        
        # Detect columns based on X coordinates
        x_positions = [span.bbox[0] for span in spans]
        columns = self._detect_columns(x_positions)
        
        if len(columns) > 1:
            # Multi-column layout
            regions = []
            for i, col_x in enumerate(columns):
                col_spans = [s for s in spans if abs(s.bbox[0] - col_x) < 50]  # 50pt tolerance
                if col_spans:
                    col_bbox = self._calculate_region_bbox(col_spans)
                    regions.append(LayoutRegion(
                        bbox=col_bbox,
                        spans=col_spans,
                        region_type=f"column_{i+1}",
                        page_num=page_num
                    ))
            return regions
        else:
            # Single column layout
            body_bbox = self._calculate_region_bbox(spans)
            return [LayoutRegion(
                bbox=body_bbox,
                spans=spans,
                region_type="body",
                page_num=page_num
            )]
    
    def _detect_columns(self, x_positions: List[float]) -> List[float]:
        """Detect column positions based on X coordinates clustering."""
        if not x_positions:
            return []
        
        # Use simple clustering to find column starts
        x_positions = sorted(set(x_positions))
        
        if len(x_positions) <= 1:
            return x_positions
        
        # Find gaps larger than typical word spacing (>20pt)
        columns = [x_positions[0]]
        for i in range(1, len(x_positions)):
            if x_positions[i] - x_positions[i-1] > 20:
                columns.append(x_positions[i])
        
        return columns
    
    def _calculate_region_bbox(self, spans: List[TextSpan]) -> Tuple[float, float, float, float]:
        """Calculate bounding box for a group of text spans."""
        if not spans:
            return (0, 0, 0, 0)
        
        min_x = min(span.bbox[0] for span in spans)
        min_y = min(span.bbox[1] for span in spans)
        max_x = max(span.bbox[2] for span in spans)
        max_y = max(span.bbox[3] for span in spans)
        
        return (min_x, min_y, max_x, max_y)
    
    def create_replacement_map(self, matches: List[PIIMatch], 
                              anonymized_data: Dict[str, str]) -> List[TextReplacement]:
        """
        Create precise text replacement instructions for PDF reconstruction.
        
        Args:
            matches: List of PII matches to replace
            anonymized_data: Dictionary mapping original text to replacements
            
        Returns:
            List of text replacement instructions
        """
        replacements = []
        
        for match in matches:
            if match.text in anonymized_data:
                replacement = TextReplacement(
                    original_text=match.text,
                    replacement_text=anonymized_data[match.text],
                    bbox=match.span.bbox,
                    page_num=match.span.page_num,
                    font=match.span.font,
                    size=match.span.size,
                    color=match.span.color
                )
                replacements.append(replacement)
        
        # Sort by page and position for efficient processing
        replacements.sort(key=lambda r: (r.page_num, r.bbox[1], r.bbox[0]))
        
        self.logger.info(f"Created {len(replacements)} text replacements")
        return replacements
    
    def find_overlapping_spans(self, target_bbox: Tuple[float, float, float, float],
                              spans: List[TextSpan], tolerance: float = 2.0) -> List[TextSpan]:
        """
        Find text spans that overlap with a target bounding box.
        
        Args:
            target_bbox: Target bounding box (x0, y0, x1, y1)
            spans: List of text spans to check
            tolerance: Tolerance for overlap detection
            
        Returns:
            List of overlapping spans
        """
        overlapping = []
        tx0, ty0, tx1, ty1 = target_bbox
        
        for span in spans:
            sx0, sy0, sx1, sy1 = span.bbox
            
            # Check for overlap with tolerance
            if (sx0 <= tx1 + tolerance and sx1 >= tx0 - tolerance and
                sy0 <= ty1 + tolerance and sy1 >= ty0 - tolerance):
                overlapping.append(span)
        
        return overlapping
    
    def calculate_text_metrics(self, spans: List[TextSpan]) -> Dict[str, float]:
        """
        Calculate text metrics for a collection of spans.
        
        Args:
            spans: List of text spans
            
        Returns:
            Dictionary with text metrics
        """
        if not spans:
            return {}
        
        sizes = [span.size for span in spans]
        
        metrics = {
            'avg_font_size': np.mean(sizes),
            'median_font_size': np.median(sizes),
            'min_font_size': np.min(sizes),
            'max_font_size': np.max(sizes),
            'line_height_avg': self._calculate_average_line_height(spans),
            'character_spacing': self._calculate_character_spacing(spans)
        }
        
        return metrics
    
    def _calculate_average_line_height(self, spans: List[TextSpan]) -> float:
        """Calculate average line height from text spans."""
        if len(spans) < 2:
            return 0.0
        
        # Group spans by approximate Y position (same line)
        lines = defaultdict(list)
        for span in spans:
            line_key = round(span.bbox[1] / 5) * 5  # Group by 5pt intervals
            lines[line_key].append(span)
        
        line_positions = sorted(lines.keys())
        if len(line_positions) < 2:
            return 0.0
        
        # Calculate distances between consecutive lines
        distances = []
        for i in range(1, len(line_positions)):
            distance = line_positions[i] - line_positions[i-1]
            distances.append(distance)
        
        return np.mean(distances) if distances else 0.0
    
    def _calculate_character_spacing(self, spans: List[TextSpan]) -> float:
        """Calculate average character spacing from text spans."""
        if not spans:
            return 0.0
        
        spacings = []
        for span in spans:
            if len(span.text) > 1:
                width = span.bbox[2] - span.bbox[0]
                char_width = width / len(span.text)
                spacings.append(char_width)
        
        return np.mean(spacings) if spacings else 0.0
    
    def optimize_replacements(self, replacements: List[TextReplacement]) -> List[TextReplacement]:
        """
        Optimize text replacements to minimize visual disruption.
        
        Args:
            replacements: List of text replacements
            
        Returns:
            Optimized list of replacements
        """
        optimized = []
        
        for replacement in replacements:
            # Calculate length difference
            orig_len = len(replacement.original_text)
            new_len = len(replacement.replacement_text)
            
            # If replacement is significantly longer/shorter, adjust font size
            if abs(orig_len - new_len) > 2:
                # Rough approximation of width adjustment
                width_ratio = orig_len / new_len if new_len > 0 else 1.0
                adjusted_size = replacement.size * min(width_ratio, 1.2)  # Cap at 120%
                
                optimized_replacement = TextReplacement(
                    original_text=replacement.original_text,
                    replacement_text=replacement.replacement_text,
                    bbox=replacement.bbox,
                    page_num=replacement.page_num,
                    font=replacement.font,
                    size=max(adjusted_size, 6.0),  # Minimum readable size
                    color=replacement.color
                )
                optimized.append(optimized_replacement)
            else:
                optimized.append(replacement)
        
        return optimized