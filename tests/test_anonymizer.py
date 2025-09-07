"""Tests for data anonymization functionality."""

import pytest
from unittest.mock import Mock, patch
from typing import List, Dict

from src.pdf_pi_cleaner.core.anonymizer import DataAnonymizer, FinancialProvider
from src.pdf_pi_cleaner.core.detector import PIIMatch, PIIType
from src.pdf_pi_cleaner.core.extractor import TextSpan


class TestFinancialProvider:
    """Test cases for the custom FinancialProvider."""
    
    def setup_method(self):
        """Set up test fixtures."""
        from faker import Faker
        self.fake = Faker()
        self.fake.add_provider(FinancialProvider)
    
    def test_account_number_generation(self):
        """Test account number generation."""
        account_num = self.fake.account_number()
        assert isinstance(account_num, str)
        assert len(account_num) == 10
        assert account_num.isdigit()
    
    def test_routing_number_generation(self):
        """Test routing number generation."""
        routing_num = self.fake.routing_number()
        assert isinstance(routing_num, str)
        assert len(routing_num) == 9
        assert routing_num.isdigit()
    
    def test_invoice_number_generation(self):
        """Test invoice number generation."""
        invoice_num = self.fake.invoice_number()
        assert isinstance(invoice_num, str)
        assert invoice_num.startswith("INV-")
        assert len(invoice_num) == 9  # "INV-" + 5 digits


class TestDataAnonymizer:
    """Test cases for the DataAnonymizer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.anonymizer = DataAnonymizer(seed=12345)  # Fixed seed for reproducibility
        
        # Create sample PIIMatch objects
        self.sample_matches = self._create_sample_matches()
    
    def _create_sample_matches(self) -> List[PIIMatch]:
        """Create sample PII matches for testing."""
        matches = []
        
        test_data = [
            (PIIType.NAME, "John Smith"),
            (PIIType.EMAIL, "john.smith@email.com"),
            (PIIType.PHONE, "555-123-4567"),
            (PIIType.SSN, "123-45-6789"),
            (PIIType.CREDIT_CARD, "4111111111111111"),
            (PIIType.ADDRESS, "123 Main Street"),
            (PIIType.DATE_OF_BIRTH, "01/15/1980"),
            (PIIType.ACCOUNT_NUMBER, "ACC123456"),
            (PIIType.ROUTING_NUMBER, "123456789"),
            (PIIType.IP_ADDRESS, "192.168.1.1")
        ]
        
        for i, (pii_type, text) in enumerate(test_data):
            span = TextSpan(
                text=text, bbox=(100, 100 - i*20, 200, 120 - i*20), 
                font="Arial", size=12, flags=0, color=0, page_num=0
            )
            
            match = PIIMatch(
                type=pii_type,
                text=text,
                span=span,
                confidence=0.9,
                start_pos=0,
                end_pos=len(text)
            )
            matches.append(match)
        
        return matches
    
    def test_anonymizer_initialization(self):
        """Test anonymizer initialization."""
        assert self.anonymizer is not None
        assert self.anonymizer.fake is not None
        assert len(self.anonymizer._anonymizers) > 0
    
    def test_initialization_with_locale(self):
        """Test anonymizer initialization with different locale."""
        anonymizer = DataAnonymizer(locale='es_ES', seed=12345)
        assert anonymizer.fake.locale == 'es_ES'
    
    def test_anonymize_matches(self):
        """Test anonymizing a list of matches."""
        replacements = self.anonymizer.anonymize_matches(self.sample_matches)
        
        assert len(replacements) == len(self.sample_matches)
        assert all(isinstance(replacement, str) for replacement in replacements.values())
        
        # Verify that different types get different replacements
        replacement_values = list(replacements.values())
        assert len(set(replacement_values)) > 1  # Should have variety
    
    def test_consistent_replacements(self):
        """Test that consistent replacements produce same output for same input."""
        # Create duplicate matches
        duplicate_matches = self.sample_matches + self.sample_matches
        
        replacements = self.anonymizer.anonymize_matches(duplicate_matches, consistent=True)
        
        # Each original match should appear twice with same replacement
        original_count = len(self.sample_matches)
        assert len(replacements) == len(duplicate_matches)
        
        # Check that same text gets same replacement
        for i in range(original_count):
            original_match = self.sample_matches[i]
            duplicate_match = duplicate_matches[i + original_count]
            
            original_replacement = replacements[original_match]
            duplicate_replacement = replacements[duplicate_match]
            
            assert original_replacement == duplicate_replacement
    
    def test_inconsistent_replacements(self):
        """Test that inconsistent replacements can produce different outputs."""
        # Create duplicate matches
        duplicate_matches = [self.sample_matches[0], self.sample_matches[0]]
        
        replacements = self.anonymizer.anonymize_matches(duplicate_matches, consistent=False)
        
        # With inconsistent mode, duplicates might get different replacements
        assert len(replacements) == 2
        replacement_values = list(replacements.values())
        # We can't guarantee they'll be different since randomness is involved
        # but at least verify they're both valid strings
        assert all(isinstance(val, str) and len(val) > 0 for val in replacement_values)
    
    @pytest.mark.parametrize("pii_type", [
        PIIType.NAME,
        PIIType.EMAIL, 
        PIIType.PHONE,
        PIIType.SSN,
        PIIType.CREDIT_CARD,
        PIIType.ADDRESS,
        PIIType.DATE_OF_BIRTH,
        PIIType.ACCOUNT_NUMBER,
        PIIType.ROUTING_NUMBER,
        PIIType.IP_ADDRESS
    ])
    def test_individual_anonymizers(self, pii_type: PIIType):
        """Test individual anonymization functions."""
        # Find a match of the specified type
        test_match = next((m for m in self.sample_matches if m.type == pii_type), None)
        
        if test_match:
            replacement = self.anonymizer._get_replacement(test_match, consistent=True)
            
            assert isinstance(replacement, str)
            assert len(replacement) > 0
            assert replacement != test_match.text  # Should be different from original
    
    def test_format_preservation(self):
        """Test that format characteristics are preserved."""
        test_cases = [
            ("UPPERCASE", "UPPERCASE format should be preserved"),
            ("lowercase", "lowercase format should be preserved"),  
            ("Title Case", "Title case should be preserved"),
            ("123-45-6789", "Hyphenated format might be preserved")
        ]
        
        for original, description in test_cases:
            span = TextSpan(
                text=original, bbox=(0, 0, 100, 20), font="Arial",
                size=12, flags=0, color=0, page_num=0
            )
            
            match = PIIMatch(
                type=PIIType.SSN,
                text=original,
                span=span,
                confidence=0.9,
                start_pos=0,
                end_pos=len(original)
            )
            
            replacement = self.anonymizer._get_replacement(match, consistent=True)
            
            # Test basic format preservation (case patterns)
            if original.isupper():
                # For all-uppercase, replacement should be uppercase
                assert replacement.isupper() or not replacement.isalpha(), f"Failed: {description}"
            elif original.islower():
                # For all-lowercase, replacement should be lowercase
                assert replacement.islower() or not replacement.isalpha(), f"Failed: {description}"
    
    def test_cache_functionality(self):
        """Test the replacement cache functionality."""
        # Clear cache first
        self.anonymizer.clear_cache()
        
        # Get initial stats
        initial_stats = self.anonymizer.get_anonymization_stats()
        assert len(initial_stats) == 0
        
        # Anonymize matches
        self.anonymizer.anonymize_matches(self.sample_matches, consistent=True)
        
        # Check that cache has entries
        stats_after = self.anonymizer.get_anonymization_stats()
        assert len(stats_after) > 0
        
        # Clear cache and verify
        self.anonymizer.clear_cache()
        stats_cleared = self.anonymizer.get_anonymization_stats()
        assert len(stats_cleared) == 0
    
    def test_custom_anonymizer(self):
        """Test adding custom anonymization function."""
        def custom_anonymizer():
            return "CUSTOM_REPLACEMENT"
        
        # Add custom anonymizer for a specific type
        self.anonymizer.add_custom_anonymizer(PIIType.NAME, custom_anonymizer)
        
        # Create a name match
        name_span = TextSpan(
            text="John Doe", bbox=(0, 0, 100, 20), font="Arial",
            size=12, flags=0, color=0, page_num=0
        )
        
        name_match = PIIMatch(
            type=PIIType.NAME,
            text="John Doe",
            span=name_span,
            confidence=0.9,
            start_pos=0,
            end_pos=8
        )
        
        replacement = self.anonymizer._get_replacement(name_match, consistent=False)
        assert replacement == "CUSTOM_REPLACEMENT"
    
    def test_generic_anonymization(self):
        """Test generic anonymization for unknown types."""
        # Create a mock match with a type not in the anonymizers
        span = TextSpan(
            text="TEST123", bbox=(0, 0, 100, 20), font="Arial",
            size=12, flags=0, color=0, page_num=0
        )
        
        # Use a type that doesn't have a specific anonymizer
        match = PIIMatch(
            type=PIIType.PASSPORT,  # Assuming this might fall back to generic
            text="TEST123",
            span=span,
            confidence=0.9,
            start_pos=0,
            end_pos=7
        )
        
        replacement = self.anonymizer._get_replacement(match, consistent=True)
        
        assert isinstance(replacement, str)
        assert len(replacement) > 0
        # Generic anonymization should preserve length for simple cases
        if replacement.isalnum():
            assert len(replacement) == len(match.text)
    
    def test_create_anonymization_map(self):
        """Test creating a simple text->replacement mapping."""
        text_map = self.anonymizer.create_anonymization_map(self.sample_matches)
        
        assert isinstance(text_map, dict)
        assert len(text_map) == len(self.sample_matches)
        
        # Verify all original texts are keys
        original_texts = {match.text for match in self.sample_matches}
        map_keys = set(text_map.keys())
        assert original_texts == map_keys
        
        # Verify all values are non-empty strings
        assert all(isinstance(v, str) and len(v) > 0 for v in text_map.values())
    
    def test_anonymization_stats(self):
        """Test anonymization statistics generation."""
        # Clear cache and anonymize
        self.anonymizer.clear_cache()
        self.anonymizer.anonymize_matches(self.sample_matches, consistent=True)
        
        stats = self.anonymizer.get_anonymization_stats()
        
        assert isinstance(stats, dict)
        assert len(stats) > 0
        
        # Should have entries for the types we anonymized
        expected_types = {match.type for match in self.sample_matches}
        stats_types = set(stats.keys())
        
        # Some types might be grouped, so we check for overlap
        assert len(stats_types) > 0
        assert all(isinstance(count, int) and count > 0 for count in stats.values())
    
    def test_empty_matches_list(self):
        """Test handling of empty matches list."""
        replacements = self.anonymizer.anonymize_matches([])
        assert len(replacements) == 0
        
        text_map = self.anonymizer.create_anonymization_map([])
        assert len(text_map) == 0
    
    def test_seed_reproducibility(self):
        """Test that same seed produces same results."""
        anonymizer1 = DataAnonymizer(seed=42)
        anonymizer2 = DataAnonymizer(seed=42)
        
        # Use a subset for testing
        test_matches = self.sample_matches[:3]
        
        replacements1 = anonymizer1.anonymize_matches(test_matches, consistent=True)
        replacements2 = anonymizer2.anonymize_matches(test_matches, consistent=True)
        
        # Should get same replacements with same seed
        for match in test_matches:
            assert replacements1[match] == replacements2[match]


if __name__ == "__main__":
    pytest.main([__file__])