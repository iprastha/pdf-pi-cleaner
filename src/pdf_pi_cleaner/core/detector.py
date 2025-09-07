"""Personal Information (PII) detection engine with comprehensive regex patterns."""

import re
import logging
from typing import List, Dict, Set, Pattern, NamedTuple, Optional
from enum import Enum
from dataclasses import dataclass
from .extractor import TextSpan, ExtractedContent


class PIIType(Enum):
    """Types of Personal Identifiable Information."""
    NAME = "name"
    EMAIL = "email"
    PHONE = "phone"
    SSN = "ssn"
    ADDRESS = "address"
    CREDIT_CARD = "credit_card"
    DATE_OF_BIRTH = "date_of_birth"
    ACCOUNT_NUMBER = "account_number"
    ROUTING_NUMBER = "routing_number"
    IP_ADDRESS = "ip_address"
    URL = "url"
    LICENSE_PLATE = "license_plate"
    PASSPORT = "passport"
    DRIVER_LICENSE = "driver_license"


@dataclass(frozen=True)
class PIIMatch:
    """Represents a detected PII match."""
    type: PIIType
    text: str
    span: TextSpan
    confidence: float
    start_pos: int
    end_pos: int


class PIIDetector:
    """Detects various types of personal information in PDF content."""
    
    def __init__(self, custom_patterns: Optional[Dict[str, str]] = None):
        """
        Initialize the PII detector with regex patterns.
        
        Args:
            custom_patterns: Optional custom regex patterns {name: pattern}
        """
        self.logger = logging.getLogger(__name__)
        self._patterns: Dict[PIIType, Pattern] = {}
        self._compile_patterns()
        
        if custom_patterns:
            self._add_custom_patterns(custom_patterns)
    
    def _compile_patterns(self) -> None:
        """Compile regex patterns for different PII types."""
        patterns = {
            PIIType.EMAIL: r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            
            PIIType.PHONE: r'(?:\+?1[-.\s]?)?(?:\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4})',
            
            PIIType.SSN: r'\b(?:\d{3}-?\d{2}-?\d{4}|\d{9})\b',
            
            PIIType.CREDIT_CARD: r'\b(?:4\d{3}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}|'  # Visa
                                 r'5[1-5]\d{2}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}|'  # Mastercard
                                 r'3[47]\d{2}[\s-]?\d{6}[\s-]?\d{5}|'  # American Express
                                 r'6(?:011|5\d{2})[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4})\b',  # Discover
            
            PIIType.DATE_OF_BIRTH: r'\b(?:0?[1-9]|1[0-2])[-/](?:0?[1-9]|[12]\d|3[01])[-/](?:19|20)\d{2}\b|'
                                  r'\b(?:0?[1-9]|[12]\d|3[01])[-/](?:0?[1-9]|1[0-2])[-/](?:19|20)\d{2}\b',
            
            PIIType.ACCOUNT_NUMBER: r'\b(?:Account|Acct)[\s#:]*(\d{6,12})\b',
            
            PIIType.ROUTING_NUMBER: r'\b(?:Routing|ABA)[\s#:]*(\d{9})\b',
            
            PIIType.IP_ADDRESS: r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}'
                               r'(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
            
            PIIType.URL: r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:[\w.])*)?)?',
            
            PIIType.LICENSE_PLATE: r'\b[A-Z0-9]{2,3}[-\s]?[A-Z0-9]{3,4}\b',
            
            PIIType.PASSPORT: r'\b[A-Z]{1,2}\d{6,9}\b',
            
            PIIType.DRIVER_LICENSE: r'\b(?:DL|Driver|License)[\s#:]*([A-Z0-9]{6,12})\b',
            
            # Address patterns (more complex)
            PIIType.ADDRESS: r'\b\d{1,5}\s+(?:[A-Za-z0-9\s]+)(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Circle|Cir|Court|Ct|Place|Pl)\b',
            
            # Name patterns (heuristic-based)
            PIIType.NAME: r'\b(?:[A-Z][a-z]+\s+){1,2}[A-Z][a-z]+\b(?=\s|$|[,.!?])'
        }
        
        for pii_type, pattern in patterns.items():
            try:
                self._patterns[pii_type] = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            except re.error as e:
                self.logger.error(f"Error compiling pattern for {pii_type}: {e}")
    
    def _add_custom_patterns(self, custom_patterns: Dict[str, str]) -> None:
        """Add custom regex patterns."""
        for name, pattern in custom_patterns.items():
            try:
                # Create a custom PIIType or use a generic one
                custom_type = PIIType(f"custom_{name}")
                self._patterns[custom_type] = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
            except (re.error, ValueError) as e:
                self.logger.error(f"Error adding custom pattern {name}: {e}")
    
    def detect_pii(self, content: ExtractedContent, pii_types: Optional[Set[PIIType]] = None) -> List[PIIMatch]:
        """
        Detect PII in extracted PDF content.
        
        Args:
            content: Extracted PDF content
            pii_types: Optional set of PII types to detect (all if None)
            
        Returns:
            List of PII matches found
        """
        if pii_types is None:
            pii_types = set(self._patterns.keys())
        
        matches = []
        
        # First pass: detect in individual text spans for precise positioning
        for span in content.text_spans:
            span_matches = self._detect_in_span(span, pii_types)
            matches.extend(span_matches)
        
        # Second pass: detect in concatenated text for cross-span patterns
        cross_span_matches = self._detect_cross_span(content, pii_types)
        matches.extend(cross_span_matches)
        
        # Remove duplicates and sort by confidence
        unique_matches = self._deduplicate_matches(matches)
        return sorted(unique_matches, key=lambda x: x.confidence, reverse=True)
    
    def _detect_in_span(self, span: TextSpan, pii_types: Set[PIIType]) -> List[PIIMatch]:
        """Detect PII within a single text span."""
        matches = []
        
        for pii_type in pii_types:
            if pii_type not in self._patterns:
                continue
                
            pattern = self._patterns[pii_type]
            
            for match in pattern.finditer(span.text):
                confidence = self._calculate_confidence(pii_type, match.group(), span)
                
                if confidence > 0.5:  # Threshold for inclusion
                    pii_match = PIIMatch(
                        type=pii_type,
                        text=match.group(),
                        span=span,
                        confidence=confidence,
                        start_pos=match.start(),
                        end_pos=match.end()
                    )
                    matches.append(pii_match)
        
        return matches
    
    def _detect_cross_span(self, content: ExtractedContent, pii_types: Set[PIIType]) -> List[PIIMatch]:
        """Detect PII that might span across multiple text spans."""
        matches = []
        
        # For address detection, we need to look at larger text blocks
        if PIIType.ADDRESS in pii_types:
            # Group spans by proximity (same line or close lines)
            grouped_spans = self._group_spans_by_proximity(content.text_spans)
            
            for group in grouped_spans:
                combined_text = " ".join(span.text for span in group)
                pattern = self._patterns[PIIType.ADDRESS]
                
                for match in pattern.finditer(combined_text):
                    # Find which span(s) contain this match
                    relevant_span = group[0]  # Use first span as representative
                    confidence = self._calculate_confidence(PIIType.ADDRESS, match.group(), relevant_span)
                    
                    if confidence > 0.6:
                        pii_match = PIIMatch(
                            type=PIIType.ADDRESS,
                            text=match.group(),
                            span=relevant_span,
                            confidence=confidence,
                            start_pos=match.start(),
                            end_pos=match.end()
                        )
                        matches.append(pii_match)
        
        return matches
    
    def _group_spans_by_proximity(self, spans: List[TextSpan]) -> List[List[TextSpan]]:
        """Group text spans that are close together (same line or nearby)."""
        groups = []
        current_group = []
        
        sorted_spans = sorted(spans, key=lambda s: (s.page_num, s.bbox[1], s.bbox[0]))
        
        for span in sorted_spans:
            if not current_group:
                current_group.append(span)
            else:
                last_span = current_group[-1]
                
                # Same page and similar Y coordinate (same line)
                if (span.page_num == last_span.page_num and 
                    abs(span.bbox[1] - last_span.bbox[1]) < 5):
                    current_group.append(span)
                else:
                    if current_group:
                        groups.append(current_group)
                    current_group = [span]
        
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def _calculate_confidence(self, pii_type: PIIType, text: str, span: TextSpan) -> float:
        """Calculate confidence score for a PII match."""
        base_confidence = 0.7
        
        # Adjust confidence based on PII type
        if pii_type in [PIIType.EMAIL, PIIType.SSN, PIIType.CREDIT_CARD]:
            base_confidence = 0.9  # High confidence for well-structured data
        elif pii_type == PIIType.NAME:
            base_confidence = 0.6  # Lower confidence for name detection
        elif pii_type == PIIType.ADDRESS:
            base_confidence = 0.7  # Medium confidence for addresses
        
        # Adjust based on context (font size, position, etc.)
        if span.size > 12:  # Larger text might be more important
            base_confidence += 0.1
        
        # Adjust based on text length and format
        if len(text) < 3:  # Very short text less likely to be meaningful PII
            base_confidence -= 0.2
        elif len(text) > 50:  # Very long text less likely to be simple PII
            base_confidence -= 0.1
        
        return min(max(base_confidence, 0.0), 1.0)
    
    def _deduplicate_matches(self, matches: List[PIIMatch]) -> List[PIIMatch]:
        """Remove duplicate matches based on text content and position."""
        seen = set()
        unique_matches = []
        
        for match in matches:
            # Create a unique key based on text, type, and approximate position
            key = (match.text.lower(), match.type, 
                   round(match.span.bbox[0]), round(match.span.bbox[1]))
            
            if key not in seen:
                seen.add(key)
                unique_matches.append(match)
        
        return unique_matches
    
    def get_pii_summary(self, matches: List[PIIMatch]) -> Dict[PIIType, int]:
        """Get a summary count of PII types found."""
        summary = {}
        for match in matches:
            summary[match.type] = summary.get(match.type, 0) + 1
        return summary
    
    def filter_by_confidence(self, matches: List[PIIMatch], min_confidence: float) -> List[PIIMatch]:
        """Filter matches by minimum confidence threshold."""
        return [match for match in matches if match.confidence >= min_confidence]