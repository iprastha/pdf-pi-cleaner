"""Data anonymization and replacement system using Faker library."""

import logging
import random
from typing import Dict, List, Optional, Callable, Any
from faker import Faker
from faker.providers import BaseProvider
from .detector import PIIMatch, PIIType
from .extractor import TextSpan


class FinancialProvider(BaseProvider):
    """Custom Faker provider for financial data."""
    
    def account_number(self) -> str:
        """Generate a realistic account number."""
        return f"{random.randint(100000, 999999):06d}{random.randint(1000, 9999):04d}"
    
    def routing_number(self) -> str:
        """Generate a realistic routing number."""
        return f"{random.randint(100000000, 999999999):09d}"
    
    def invoice_number(self) -> str:
        """Generate a realistic invoice number."""
        return f"INV-{random.randint(10000, 99999):05d}"


class DataAnonymizer:
    """Handles anonymization of detected PII using realistic fake data."""
    
    def __init__(self, locale: str = 'en_US', seed: Optional[int] = None):
        """
        Initialize the data anonymizer.
        
        Args:
            locale: Faker locale for generated data
            seed: Random seed for reproducible results
        """
        self.logger = logging.getLogger(__name__)
        self.fake = Faker(locale)
        self.fake.add_provider(FinancialProvider)
        
        if seed is not None:
            Faker.seed(seed)
            random.seed(seed)
        
        # Mapping of PII types to anonymization functions
        self._anonymizers: Dict[PIIType, Callable[[], str]] = {
            PIIType.NAME: self._anonymize_name,
            PIIType.EMAIL: self._anonymize_email,
            PIIType.PHONE: self._anonymize_phone,
            PIIType.SSN: self._anonymize_ssn,
            PIIType.ADDRESS: self._anonymize_address,
            PIIType.CREDIT_CARD: self._anonymize_credit_card,
            PIIType.DATE_OF_BIRTH: self._anonymize_date_of_birth,
            PIIType.ACCOUNT_NUMBER: self._anonymize_account_number,
            PIIType.ROUTING_NUMBER: self._anonymize_routing_number,
            PIIType.IP_ADDRESS: self._anonymize_ip_address,
            PIIType.URL: self._anonymize_url,
            PIIType.LICENSE_PLATE: self._anonymize_license_plate,
            PIIType.PASSPORT: self._anonymize_passport,
            PIIType.DRIVER_LICENSE: self._anonymize_driver_license
        }
        
        # Cache for consistent replacements
        self._replacement_cache: Dict[str, str] = {}
    
    def anonymize_matches(self, matches: List[PIIMatch], 
                         consistent: bool = True) -> Dict[PIIMatch, str]:
        """
        Generate anonymized replacements for PII matches.
        
        Args:
            matches: List of PII matches to anonymize
            consistent: If True, same text gets same replacement
            
        Returns:
            Dictionary mapping matches to their anonymized replacements
        """
        replacements = {}
        
        for match in matches:
            replacement = self._get_replacement(match, consistent)
            replacements[match] = replacement
            
            self.logger.debug(f"Anonymizing {match.type.value}: '{match.text}' -> '{replacement}'")
        
        return replacements
    
    def _get_replacement(self, match: PIIMatch, consistent: bool) -> str:
        """Get anonymized replacement for a single PII match."""
        cache_key = f"{match.type.value}:{match.text.lower()}" if consistent else None
        
        if consistent and cache_key in self._replacement_cache:
            return self._replacement_cache[cache_key]
        
        if match.type in self._anonymizers:
            replacement = self._anonymizers[match.type]()
        else:
            # Fallback for unknown types
            replacement = self._anonymize_generic(match.text)
        
        # Preserve original format characteristics
        replacement = self._preserve_format(match.text, replacement)
        
        if consistent and cache_key:
            self._replacement_cache[cache_key] = replacement
        
        return replacement
    
    def _preserve_format(self, original: str, replacement: str) -> str:
        """Preserve formatting characteristics of the original text."""
        # Preserve case pattern
        if original.isupper():
            return replacement.upper()
        elif original.islower():
            return replacement.lower()
        elif original.istitle():
            return replacement.title()
        
        # For mixed case, try to preserve the pattern
        if len(original) == len(replacement):
            result = []
            for orig_char, repl_char in zip(original, replacement):
                if orig_char.isupper():
                    result.append(repl_char.upper())
                else:
                    result.append(repl_char.lower())
            return ''.join(result)
        
        return replacement
    
    def _anonymize_name(self) -> str:
        """Generate a fake name."""
        return self.fake.name()
    
    def _anonymize_email(self) -> str:
        """Generate a fake email address."""
        return self.fake.email()
    
    def _anonymize_phone(self) -> str:
        """Generate a fake phone number."""
        return self.fake.phone_number()
    
    def _anonymize_ssn(self) -> str:
        """Generate a fake SSN."""
        # Generate in XXX-XX-XXXX format
        return f"{random.randint(100, 999):03d}-{random.randint(10, 99):02d}-{random.randint(1000, 9999):04d}"
    
    def _anonymize_address(self) -> str:
        """Generate a fake address."""
        return self.fake.street_address()
    
    def _anonymize_credit_card(self) -> str:
        """Generate a fake credit card number."""
        return self.fake.credit_card_number()
    
    def _anonymize_date_of_birth(self) -> str:
        """Generate a fake date of birth."""
        date = self.fake.date_of_birth(minimum_age=18, maximum_age=80)
        return date.strftime("%m/%d/%Y")
    
    def _anonymize_account_number(self) -> str:
        """Generate a fake account number."""
        return self.fake.account_number()
    
    def _anonymize_routing_number(self) -> str:
        """Generate a fake routing number."""
        return self.fake.routing_number()
    
    def _anonymize_ip_address(self) -> str:
        """Generate a fake IP address."""
        return self.fake.ipv4()
    
    def _anonymize_url(self) -> str:
        """Generate a fake URL."""
        return self.fake.url()
    
    def _anonymize_license_plate(self) -> str:
        """Generate a fake license plate."""
        return f"{self.fake.random_letter().upper()}{self.fake.random_letter().upper()}{self.fake.random_letter().upper()}-{random.randint(1000, 9999):04d}"
    
    def _anonymize_passport(self) -> str:
        """Generate a fake passport number."""
        return f"{self.fake.random_letter().upper()}{self.fake.random_letter().upper()}{random.randint(1000000, 9999999):07d}"
    
    def _anonymize_driver_license(self) -> str:
        """Generate a fake driver's license number."""
        return f"DL{random.randint(10000000, 99999999):08d}"
    
    def _anonymize_generic(self, text: str) -> str:
        """Generic anonymization for unknown PII types."""
        # Replace with X's or generate random string of same length
        if text.isdigit():
            return ''.join(str(random.randint(0, 9)) for _ in range(len(text)))
        elif text.isalpha():
            return ''.join(random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ') for _ in range(len(text)))
        else:
            # Mixed alphanumeric
            result = []
            for char in text:
                if char.isdigit():
                    result.append(str(random.randint(0, 9)))
                elif char.isalpha():
                    result.append(random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
                else:
                    result.append(char)  # Keep special characters
            return ''.join(result)
    
    def get_anonymization_stats(self) -> Dict[PIIType, int]:
        """Get statistics about anonymized PII types."""
        stats = {}
        for key in self._replacement_cache.keys():
            pii_type_str = key.split(':')[0]
            try:
                pii_type = PIIType(pii_type_str)
                stats[pii_type] = stats.get(pii_type, 0) + 1
            except ValueError:
                pass  # Skip invalid PII types
        return stats
    
    def clear_cache(self) -> None:
        """Clear the replacement cache."""
        self._replacement_cache.clear()
        self.logger.info("Replacement cache cleared")
    
    def add_custom_anonymizer(self, pii_type: PIIType, anonymizer_func: Callable[[], str]) -> None:
        """
        Add a custom anonymization function for a specific PII type.
        
        Args:
            pii_type: Type of PII to anonymize
            anonymizer_func: Function that returns anonymized replacement
        """
        self._anonymizers[pii_type] = anonymizer_func
        self.logger.info(f"Added custom anonymizer for {pii_type.value}")
    
    def create_anonymization_map(self, matches: List[PIIMatch]) -> Dict[str, str]:
        """
        Create a simple text->replacement mapping for all matches.
        
        Args:
            matches: List of PII matches
            
        Returns:
            Dictionary mapping original text to replacement text
        """
        text_map = {}
        replacements = self.anonymize_matches(matches, consistent=True)
        
        for match, replacement in replacements.items():
            text_map[match.text] = replacement
        
        return text_map