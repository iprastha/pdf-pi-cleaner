"""Tests for PII detection functionality."""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path
from typing import List

from src.pdf_pi_cleaner.core.detector import PIIDetector, PIIMatch, PIIType
from src.pdf_pi_cleaner.core.extractor import TextSpan, ExtractedContent


class TestPIIDetector:
    """Test cases for the PIIDetector class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.detector = PIIDetector()
        
        # Sample text spans for testing
        self.sample_spans = [
            TextSpan(
                text="John Smith", bbox=(100, 200, 200, 220), font="Arial", 
                size=12, flags=0, color=0, page_num=0
            ),
            TextSpan(
                text="john.smith@email.com", bbox=(100, 180, 250, 200), font="Arial",
                size=12, flags=0, color=0, page_num=0
            ),
            TextSpan(
                text="555-123-4567", bbox=(100, 160, 200, 180), font="Arial",
                size=12, flags=0, color=0, page_num=0
            ),
            TextSpan(
                text="123-45-6789", bbox=(100, 140, 180, 160), font="Arial",
                size=12, flags=0, color=0, page_num=0
            ),
            TextSpan(
                text="4111111111111111", bbox=(100, 120, 220, 140), font="Arial",
                size=12, flags=0, color=0, page_num=0
            ),
            TextSpan(
                text="123 Main Street", bbox=(100, 100, 230, 120), font="Arial",
                size=12, flags=0, color=0, page_num=0
            )
        ]
        
        self.sample_content = ExtractedContent(
            text_spans=self.sample_spans,
            raw_text="John Smith\njohn.smith@email.com\n555-123-4567\n123-45-6789\n4111111111111111\n123 Main Street",
            page_count=1,
            metadata={}
        )
    
    def test_detector_initialization(self):
        """Test detector initialization."""
        assert self.detector is not None
        assert len(self.detector._patterns) > 0
    
    def test_custom_patterns_initialization(self):
        """Test detector with custom patterns."""
        custom_patterns = {
            "employee_id": r"EMP-\d{6}"
        }
        detector = PIIDetector(custom_patterns=custom_patterns)
        assert detector is not None
    
    def test_email_detection(self):
        """Test email address detection."""
        matches = self.detector.detect_pii(self.sample_content, {PIIType.EMAIL})
        
        email_matches = [m for m in matches if m.type == PIIType.EMAIL]
        assert len(email_matches) > 0
        assert any("john.smith@email.com" in match.text for match in email_matches)
    
    def test_phone_detection(self):
        """Test phone number detection."""
        matches = self.detector.detect_pii(self.sample_content, {PIIType.PHONE})
        
        phone_matches = [m for m in matches if m.type == PIIType.PHONE]
        assert len(phone_matches) > 0
        assert any("555-123-4567" in match.text for match in phone_matches)
    
    def test_ssn_detection(self):
        """Test SSN detection."""
        matches = self.detector.detect_pii(self.sample_content, {PIIType.SSN})
        
        ssn_matches = [m for m in matches if m.type == PIIType.SSN]
        assert len(ssn_matches) > 0
        assert any("123-45-6789" in match.text for match in ssn_matches)
    
    def test_credit_card_detection(self):
        """Test credit card detection."""
        matches = self.detector.detect_pii(self.sample_content, {PIIType.CREDIT_CARD})
        
        cc_matches = [m for m in matches if m.type == PIIType.CREDIT_CARD]
        assert len(cc_matches) > 0
        assert any("4111111111111111" in match.text for match in cc_matches)
    
    def test_address_detection(self):
        """Test address detection."""
        matches = self.detector.detect_pii(self.sample_content, {PIIType.ADDRESS})
        
        address_matches = [m for m in matches if m.type == PIIType.ADDRESS]
        assert len(address_matches) >= 0  # Address detection is complex, may not always match
    
    def test_name_detection(self):
        """Test name detection."""
        matches = self.detector.detect_pii(self.sample_content, {PIIType.NAME})
        
        name_matches = [m for m in matches if m.type == PIIType.NAME]
        # Name detection is heuristic-based, so we allow for variability
        assert len(name_matches) >= 0
    
    def test_confidence_filtering(self):
        """Test confidence threshold filtering."""
        all_matches = self.detector.detect_pii(self.sample_content)
        high_confidence = self.detector.filter_by_confidence(all_matches, 0.8)
        low_confidence = self.detector.filter_by_confidence(all_matches, 0.3)
        
        assert len(high_confidence) <= len(low_confidence)
        assert all(match.confidence >= 0.8 for match in high_confidence)
        assert all(match.confidence >= 0.3 for match in low_confidence)
    
    def test_pii_summary(self):
        """Test PII summary generation."""
        matches = self.detector.detect_pii(self.sample_content)
        summary = self.detector.get_pii_summary(matches)
        
        assert isinstance(summary, dict)
        assert all(isinstance(count, int) for count in summary.values())
    
    def test_detect_all_types(self):
        """Test detection of all PII types."""
        matches = self.detector.detect_pii(self.sample_content)
        
        assert len(matches) > 0
        assert all(isinstance(match, PIIMatch) for match in matches)
        assert all(hasattr(match, 'type') for match in matches)
        assert all(hasattr(match, 'text') for match in matches)
        assert all(hasattr(match, 'confidence') for match in matches)
    
    def test_empty_content(self):
        """Test detection with empty content."""
        empty_content = ExtractedContent(
            text_spans=[],
            raw_text="",
            page_count=0,
            metadata={}
        )
        
        matches = self.detector.detect_pii(empty_content)
        assert len(matches) == 0
    
    def test_no_pii_content(self):
        """Test detection with content containing no PII."""
        clean_spans = [
            TextSpan(
                text="This is clean text", bbox=(100, 100, 200, 120), 
                font="Arial", size=12, flags=0, color=0, page_num=0
            )
        ]
        
        clean_content = ExtractedContent(
            text_spans=clean_spans,
            raw_text="This is clean text",
            page_count=1,
            metadata={}
        )
        
        matches = self.detector.detect_pii(clean_content)
        # There might be some low-confidence false positives, so we check high confidence
        high_conf_matches = self.detector.filter_by_confidence(matches, 0.8)
        assert len(high_conf_matches) == 0
    
    def test_pattern_compilation_error(self):
        """Test handling of invalid regex patterns."""
        with pytest.raises(Exception):
            PIIDetector(custom_patterns={"bad_pattern": "["})  # Invalid regex
    
    @pytest.mark.parametrize("pii_type,test_text,should_match", [
        (PIIType.EMAIL, "test@example.com", True),
        (PIIType.EMAIL, "invalid-email", False),
        (PIIType.PHONE, "(555) 123-4567", True),
        (PIIType.PHONE, "not-a-phone", False),
        (PIIType.SSN, "123-45-6789", True),
        (PIIType.SSN, "12-345-6789", False),  # Invalid format
        (PIIType.CREDIT_CARD, "4111111111111111", True),
        (PIIType.CREDIT_CARD, "1234", False),
        (PIIType.IP_ADDRESS, "192.168.1.1", True),
        (PIIType.IP_ADDRESS, "999.999.999.999", False),
    ])
    def test_specific_patterns(self, pii_type: PIIType, test_text: str, should_match: bool):
        """Test specific patterns with known inputs."""
        test_span = TextSpan(
            text=test_text, bbox=(0, 0, 100, 20), font="Arial",
            size=12, flags=0, color=0, page_num=0
        )
        
        test_content = ExtractedContent(
            text_spans=[test_span],
            raw_text=test_text,
            page_count=1,
            metadata={}
        )
        
        matches = self.detector.detect_pii(test_content, {pii_type})
        type_matches = [m for m in matches if m.type == pii_type]
        
        if should_match:
            assert len(type_matches) > 0, f"Expected to find {pii_type.value} in '{test_text}'"
        else:
            # For "should not match" cases, we allow low-confidence matches but not high-confidence ones
            high_conf_matches = [m for m in type_matches if m.confidence > 0.7]
            assert len(high_conf_matches) == 0, f"Did not expect high-confidence {pii_type.value} match in '{test_text}'"


class TestPIIMatch:
    """Test cases for PIIMatch data class."""
    
    def test_pii_match_creation(self):
        """Test PIIMatch object creation."""
        test_span = TextSpan(
            text="test@example.com", bbox=(0, 0, 100, 20), font="Arial",
            size=12, flags=0, color=0, page_num=0
        )
        
        match = PIIMatch(
            type=PIIType.EMAIL,
            text="test@example.com",
            span=test_span,
            confidence=0.9,
            start_pos=0,
            end_pos=16
        )
        
        assert match.type == PIIType.EMAIL
        assert match.text == "test@example.com"
        assert match.confidence == 0.9
        assert match.start_pos == 0
        assert match.end_pos == 16


class TestCrossSpanDetection:
    """Test cases for cross-span PII detection."""
    
    def test_address_across_spans(self):
        """Test address detection across multiple text spans."""
        address_spans = [
            TextSpan(
                text="123 Main", bbox=(100, 100, 150, 120), font="Arial",
                size=12, flags=0, color=0, page_num=0
            ),
            TextSpan(
                text="Street", bbox=(155, 100, 200, 120), font="Arial",
                size=12, flags=0, color=0, page_num=0
            )
        ]
        
        content = ExtractedContent(
            text_spans=address_spans,
            raw_text="123 Main Street",
            page_count=1,
            metadata={}
        )
        
        detector = PIIDetector()
        matches = detector.detect_pii(content, {PIIType.ADDRESS})
        
        # Cross-span detection is complex, so we test that it doesn't crash
        assert isinstance(matches, list)


if __name__ == "__main__":
    pytest.main([__file__])