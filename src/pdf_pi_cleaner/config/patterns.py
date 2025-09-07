"""Pattern management for custom PII detection."""

import re
import json
import yaml
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field
from enum import Enum


class PatternCategory(Enum):
    """Categories for organizing patterns."""
    FINANCIAL = "financial"
    PERSONAL = "personal" 
    MEDICAL = "medical"
    BUSINESS = "business"
    GOVERNMENT = "government"
    CUSTOM = "custom"


@dataclass
class Pattern:
    """Represents a single PII detection pattern."""
    name: str
    regex: str
    description: str
    category: PatternCategory = PatternCategory.CUSTOM
    confidence_boost: float = 0.0  # Boost confidence for this pattern
    enabled: bool = True
    test_cases: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate pattern after initialization."""
        self.validate()
    
    def validate(self) -> None:
        """Validate the regex pattern."""
        try:
            re.compile(self.regex)
        except re.error as e:
            raise ValueError(f"Invalid regex pattern '{self.name}': {e}")
    
    def test_pattern(self) -> Dict[str, Any]:
        """Test the pattern against test cases."""
        if not self.test_cases:
            return {'tested': False, 'message': 'No test cases provided'}
        
        compiled_pattern = re.compile(self.regex, re.IGNORECASE)
        results = []
        
        for test_case in self.test_cases:
            match = compiled_pattern.search(test_case)
            results.append({
                'test_case': test_case,
                'matched': match is not None,
                'match_text': match.group() if match else None
            })
        
        passed = sum(1 for r in results if r['matched'])
        
        return {
            'tested': True,
            'total_cases': len(self.test_cases),
            'passed': passed,
            'success_rate': passed / len(self.test_cases),
            'results': results
        }


@dataclass
class PatternSet:
    """A collection of related patterns."""
    name: str
    description: str
    patterns: Dict[str, Pattern] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_pattern(self, pattern: Pattern) -> None:
        """Add a pattern to this set."""
        pattern.validate()
        self.patterns[pattern.name] = pattern
    
    def remove_pattern(self, name: str) -> bool:
        """Remove a pattern by name."""
        if name in self.patterns:
            del self.patterns[name]
            return True
        return False
    
    def get_enabled_patterns(self) -> Dict[str, Pattern]:
        """Get only enabled patterns."""
        return {name: pattern for name, pattern in self.patterns.items() if pattern.enabled}
    
    def get_patterns_by_category(self, category: PatternCategory) -> Dict[str, Pattern]:
        """Get patterns filtered by category."""
        return {name: pattern for name, pattern in self.patterns.items() 
                if pattern.category == category}
    
    def test_all_patterns(self) -> Dict[str, Any]:
        """Test all patterns in this set."""
        results = {}
        for name, pattern in self.patterns.items():
            if pattern.enabled:
                results[name] = pattern.test_pattern()
        
        total_tested = sum(1 for r in results.values() if r['tested'])
        avg_success = sum(r['success_rate'] for r in results.values() if r['tested']) / max(total_tested, 1)
        
        return {
            'set_name': self.name,
            'patterns_tested': total_tested,
            'average_success_rate': avg_success,
            'individual_results': results
        }


class PatternManager:
    """Manages pattern sets and provides pattern operations."""
    
    def __init__(self):
        """Initialize the pattern manager."""
        self.logger = logging.getLogger(__name__)
        self.pattern_sets: Dict[str, PatternSet] = {}
        self._load_builtin_patterns()
    
    def _load_builtin_patterns(self) -> None:
        """Load built-in pattern sets."""
        
        # Financial patterns
        financial_set = PatternSet(
            name="financial",
            description="Financial and banking-related patterns"
        )
        
        financial_patterns = [
            Pattern(
                name="credit_card_amex",
                regex=r'\b3[47][0-9]{13}\b',
                description="American Express credit card numbers",
                category=PatternCategory.FINANCIAL,
                test_cases=["3782822463100005", "371449635398431"]
            ),
            Pattern(
                name="credit_card_visa",
                regex=r'\b4[0-9]{12}(?:[0-9]{3})?\b',
                description="Visa credit card numbers", 
                category=PatternCategory.FINANCIAL,
                test_cases=["4111111111111111", "4012888888881881"]
            ),
            Pattern(
                name="iban",
                regex=r'\b[A-Z]{2}[0-9]{2}[A-Z0-9]{4}[0-9]{7}([A-Z0-9]?){0,16}\b',
                description="International Bank Account Numbers",
                category=PatternCategory.FINANCIAL,
                test_cases=["GB82WEST12345698765432", "DE89370400440532013000"]
            ),
            Pattern(
                name="swift_code",
                regex=r'\b[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?\b',
                description="SWIFT/BIC codes",
                category=PatternCategory.FINANCIAL,
                test_cases=["DEUTDEFF", "CHASUS33XXX"]
            )
        ]
        
        for pattern in financial_patterns:
            financial_set.add_pattern(pattern)
        
        self.pattern_sets["financial"] = financial_set
        
        # Medical patterns
        medical_set = PatternSet(
            name="medical", 
            description="Medical and healthcare-related patterns"
        )
        
        medical_patterns = [
            Pattern(
                name="npi_number",
                regex=r'\b[0-9]{10}\b',
                description="National Provider Identifier (NPI) numbers",
                category=PatternCategory.MEDICAL,
                test_cases=["1234567890", "9876543210"]
            ),
            Pattern(
                name="medical_record_number",
                regex=r'\b(?:MRN?|MEDICAL\s+RECORD)[-\s]*(?:NO|NUM|NUMBER)?[-\s]*:?\s*([0-9]{6,12})\b',
                description="Medical record numbers",
                category=PatternCategory.MEDICAL,
                test_cases=["MRN: 123456789", "Medical Record Number 987654321"]
            ),
            Pattern(
                name="dea_number",
                regex=r'\b[ABFGHMPRS][A-Z][0-9]{7}\b',
                description="DEA registration numbers",
                category=PatternCategory.MEDICAL,
                test_cases=["BM1234567", "AS9876543"]
            )
        ]
        
        for pattern in medical_patterns:
            medical_set.add_pattern(pattern)
            
        self.pattern_sets["medical"] = medical_set
        
        # Business patterns
        business_set = PatternSet(
            name="business",
            description="Business and corporate-related patterns"
        )
        
        business_patterns = [
            Pattern(
                name="ein",
                regex=r'\b[0-9]{2}-[0-9]{7}\b',
                description="Employer Identification Numbers",
                category=PatternCategory.BUSINESS,
                test_cases=["12-3456789", "98-7654321"]
            ),
            Pattern(
                name="duns_number", 
                regex=r'\b[0-9]{2}-[0-9]{3}-[0-9]{4}\b',
                description="D-U-N-S Numbers",
                category=PatternCategory.BUSINESS,
                test_cases=["12-345-6789", "98-765-4321"]
            )
        ]
        
        for pattern in business_patterns:
            business_set.add_pattern(pattern)
            
        self.pattern_sets["business"] = business_set
    
    def add_pattern_set(self, pattern_set: PatternSet) -> None:
        """Add a pattern set to the manager."""
        self.pattern_sets[pattern_set.name] = pattern_set
        self.logger.info(f"Added pattern set: {pattern_set.name}")
    
    def remove_pattern_set(self, name: str) -> bool:
        """Remove a pattern set by name."""
        if name in self.pattern_sets:
            del self.pattern_sets[name]
            self.logger.info(f"Removed pattern set: {name}")
            return True
        return False
    
    def get_pattern_set(self, name: str) -> Optional[PatternSet]:
        """Get a pattern set by name."""
        return self.pattern_sets.get(name)
    
    def list_pattern_sets(self) -> List[str]:
        """List all available pattern set names."""
        return list(self.pattern_sets.keys())
    
    def get_all_patterns(self, enabled_only: bool = True) -> Dict[str, str]:
        """
        Get all patterns from all sets as name -> regex mapping.
        
        Args:
            enabled_only: Only return enabled patterns
            
        Returns:
            Dictionary mapping pattern names to regex strings
        """
        all_patterns = {}
        
        for pattern_set in self.pattern_sets.values():
            if enabled_only:
                patterns = pattern_set.get_enabled_patterns()
            else:
                patterns = pattern_set.patterns
                
            for name, pattern in patterns.items():
                all_patterns[name] = pattern.regex
        
        return all_patterns
    
    def get_patterns_by_category(self, category: PatternCategory) -> Dict[str, str]:
        """Get all patterns of a specific category."""
        patterns = {}
        
        for pattern_set in self.pattern_sets.values():
            category_patterns = pattern_set.get_patterns_by_category(category)
            for name, pattern in category_patterns.items():
                if pattern.enabled:
                    patterns[name] = pattern.regex
        
        return patterns
    
    def search_patterns(self, query: str) -> List[Pattern]:
        """Search patterns by name or description."""
        results = []
        query_lower = query.lower()
        
        for pattern_set in self.pattern_sets.values():
            for pattern in pattern_set.patterns.values():
                if (query_lower in pattern.name.lower() or 
                    query_lower in pattern.description.lower()):
                    results.append(pattern)
        
        return results
    
    def test_pattern_sets(self, pattern_set_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Test specified pattern sets or all if none specified."""
        if pattern_set_names is None:
            pattern_set_names = list(self.pattern_sets.keys())
        
        results = {}
        for name in pattern_set_names:
            if name in self.pattern_sets:
                results[name] = self.pattern_sets[name].test_all_patterns()
        
        return results
    
    def save_pattern_set(self, pattern_set_name: str, file_path: Path) -> bool:
        """Save a pattern set to file."""
        if pattern_set_name not in self.pattern_sets:
            self.logger.error(f"Pattern set '{pattern_set_name}' not found")
            return False
        
        pattern_set = self.pattern_sets[pattern_set_name]
        
        try:
            # Convert to serializable format
            data = {
                'name': pattern_set.name,
                'description': pattern_set.description,
                'metadata': pattern_set.metadata,
                'patterns': {}
            }
            
            for name, pattern in pattern_set.patterns.items():
                data['patterns'][name] = {
                    'name': pattern.name,
                    'regex': pattern.regex,
                    'description': pattern.description,
                    'category': pattern.category.value,
                    'confidence_boost': pattern.confidence_boost,
                    'enabled': pattern.enabled,
                    'test_cases': pattern.test_cases
                }
            
            # Save based on file extension
            with open(file_path, 'w', encoding='utf-8') as f:
                if file_path.suffix.lower() == '.json':
                    json.dump(data, f, indent=2)
                else:  # Save as YAML
                    yaml.dump(data, f, default_flow_style=False)
            
            self.logger.info(f"Saved pattern set '{pattern_set_name}' to {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save pattern set: {e}")
            return False
    
    def load_pattern_set(self, file_path: Path) -> bool:
        """Load a pattern set from file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.suffix.lower() == '.json':
                    data = json.load(f)
                else:  # Assume YAML
                    data = yaml.safe_load(f)
            
            # Create pattern set
            pattern_set = PatternSet(
                name=data['name'],
                description=data['description'],
                metadata=data.get('metadata', {})
            )
            
            # Load patterns
            for name, pattern_data in data['patterns'].items():
                pattern = Pattern(
                    name=pattern_data['name'],
                    regex=pattern_data['regex'],
                    description=pattern_data['description'],
                    category=PatternCategory(pattern_data.get('category', 'custom')),
                    confidence_boost=pattern_data.get('confidence_boost', 0.0),
                    enabled=pattern_data.get('enabled', True),
                    test_cases=pattern_data.get('test_cases', [])
                )
                pattern_set.add_pattern(pattern)
            
            self.add_pattern_set(pattern_set)
            self.logger.info(f"Loaded pattern set from {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load pattern set from {file_path}: {e}")
            return False
    
    def create_pattern_from_examples(self, name: str, examples: List[str], 
                                   description: str = "") -> Optional[Pattern]:
        """
        Create a pattern by analyzing examples (basic heuristic approach).
        
        Args:
            name: Name for the pattern
            examples: List of example strings that should match
            description: Description of what the pattern detects
            
        Returns:
            Generated pattern or None if generation fails
        """
        if not examples:
            return None
        
        # Simple heuristic pattern generation
        # This is a basic implementation - could be enhanced with ML
        
        # Check if all examples are numeric
        if all(example.isdigit() for example in examples):
            min_len = min(len(ex) for ex in examples)
            max_len = max(len(ex) for ex in examples)
            
            if min_len == max_len:
                regex = f'\\b[0-9]{{{min_len}}}\\b'
            else:
                regex = f'\\b[0-9]{{{min_len},{max_len}}}\\b'
        
        # Check if all examples follow same pattern with separators
        elif all('-' in example for example in examples):
            # Analyze dash-separated pattern
            parts = examples[0].split('-')
            regex_parts = []
            
            for i, part in enumerate(parts):
                part_lens = [len(ex.split('-')[i]) for ex in examples if len(ex.split('-')) > i]
                if part_lens and all(ex.split('-')[i].isdigit() for ex in examples):
                    min_len = min(part_lens)
                    max_len = max(part_lens) 
                    regex_parts.append(f'[0-9]{{{min_len},{max_len}}}')
                else:
                    regex_parts.append('[A-Z0-9]+')
            
            regex = '\\b' + '-'.join(regex_parts) + '\\b'
        
        else:
            # Default alphanumeric pattern
            min_len = min(len(ex) for ex in examples)
            max_len = max(len(ex) for ex in examples)
            regex = f'\\b[A-Z0-9]{{{min_len},{max_len}}}\\b'
        
        try:
            pattern = Pattern(
                name=name,
                regex=regex,
                description=description or f"Auto-generated pattern for {name}",
                category=PatternCategory.CUSTOM,
                test_cases=examples
            )
            
            # Test the generated pattern
            test_results = pattern.test_pattern()
            if test_results['success_rate'] < 0.8:  # Less than 80% success
                self.logger.warning(f"Generated pattern has low success rate: {test_results['success_rate']}")
            
            return pattern
            
        except Exception as e:
            self.logger.error(f"Failed to create pattern from examples: {e}")
            return None