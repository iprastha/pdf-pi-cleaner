"""Configuration settings management for PDF PI Cleaner."""

import yaml
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Union, Set
from dataclasses import dataclass, asdict, field
from ..core.detector import PIIType


@dataclass
class Settings:
    """Main configuration settings for PDF PI Cleaner."""
    
    # Detection settings
    confidence_threshold: float = 0.6
    pii_types: Optional[Set[str]] = None  # Convert PIIType to string for serialization
    custom_patterns: Dict[str, str] = field(default_factory=dict)
    
    # Processing settings
    preserve_layout: bool = True
    preserve_images: bool = True
    consistent_replacements: bool = True
    
    # Anonymization settings
    faker_locale: str = 'en_US'
    faker_seed: Optional[int] = None
    
    # Performance settings
    max_file_size_mb: float = 100.0
    batch_size: int = 10
    parallel_processing: bool = False
    max_workers: int = 4
    
    # Output settings
    output_format: str = 'pdf'
    create_reports: bool = False
    report_format: str = 'pdf'
    backup_originals: bool = True
    
    # Logging settings
    log_level: str = 'INFO'
    log_file: Optional[str] = None
    json_logs: bool = False
    
    def __post_init__(self):
        """Validate settings after initialization."""
        if self.confidence_threshold < 0.0 or self.confidence_threshold > 1.0:
            raise ValueError("confidence_threshold must be between 0.0 and 1.0")
        
        if self.max_file_size_mb <= 0:
            raise ValueError("max_file_size_mb must be positive")
        
        if self.batch_size < 1:
            raise ValueError("batch_size must be at least 1")
        
        if self.max_workers < 1:
            raise ValueError("max_workers must be at least 1")
    
    def get_pii_types_enum(self) -> Optional[Set[PIIType]]:
        """Convert string PII types back to PIIType enum."""
        if self.pii_types is None:
            return None
        
        return set(PIIType(pii_type) for pii_type in self.pii_types)
    
    def set_pii_types_enum(self, pii_types: Optional[Set[PIIType]]):
        """Set PII types from PIIType enum."""
        if pii_types is None:
            self.pii_types = None
        else:
            self.pii_types = set(pii_type.value for pii_type in pii_types)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Settings':
        """Create settings from dictionary."""
        # Handle pii_types conversion
        if 'pii_types' in data and data['pii_types'] is not None:
            if isinstance(data['pii_types'], list):
                data['pii_types'] = set(data['pii_types'])
        
        return cls(**data)
    
    def validate(self) -> None:
        """Validate all settings."""
        self.__post_init__()
        
        # Validate custom patterns
        import re
        for name, pattern in self.custom_patterns.items():
            try:
                re.compile(pattern)
            except re.error as e:
                raise ValueError(f"Invalid regex pattern for '{name}': {e}")
        
        # Validate log level
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.log_level.upper() not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        
        # Validate output format
        valid_formats = ['pdf']  # Can be extended in future
        if self.output_format not in valid_formats:
            raise ValueError(f"output_format must be one of {valid_formats}")
        
        # Validate report format
        valid_report_formats = ['pdf', 'json', 'html']
        if self.report_format not in valid_report_formats:
            raise ValueError(f"report_format must be one of {valid_report_formats}")


def get_config_dir() -> Path:
    """Get the configuration directory."""
    import os
    
    # Check for environment variable first
    if 'PDF_PI_CLEANER_CONFIG' in os.environ:
        return Path(os.environ['PDF_PI_CLEANER_CONFIG'])
    
    # Use user config directory
    if os.name == 'nt':  # Windows
        config_dir = Path(os.environ.get('APPDATA', '')) / 'pdf-pi-cleaner'
    else:  # Unix-like
        config_dir = Path.home() / '.config' / 'pdf-pi-cleaner'
    
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def get_default_config_file() -> Path:
    """Get the default configuration file path."""
    return get_config_dir() / 'config.yaml'


def load_config(config_path: Optional[Path] = None) -> Settings:
    """
    Load configuration from file.
    
    Args:
        config_path: Path to config file (uses default if None)
        
    Returns:
        Settings object
    """
    if config_path is None:
        config_path = get_default_config_file()
    
    logger = logging.getLogger(__name__)
    
    if not config_path.exists():
        logger.info(f"Config file not found at {config_path}, using defaults")
        return Settings()
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            if config_path.suffix.lower() == '.json':
                data = json.load(f)
            else:  # Assume YAML
                data = yaml.safe_load(f) or {}
        
        logger.info(f"Loaded configuration from {config_path}")
        settings = Settings.from_dict(data)
        settings.validate()
        
        return settings
        
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        logger.info("Using default configuration")
        return Settings()


def save_config(settings: Settings, config_path: Optional[Path] = None) -> bool:
    """
    Save configuration to file.
    
    Args:
        settings: Settings object to save
        config_path: Path to save config (uses default if None)
        
    Returns:
        True if successful
    """
    if config_path is None:
        config_path = get_default_config_file()
    
    logger = logging.getLogger(__name__)
    
    try:
        # Validate settings before saving
        settings.validate()
        
        # Ensure directory exists
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dict
        data = settings.to_dict()
        
        # Save based on file extension
        with open(config_path, 'w', encoding='utf-8') as f:
            if config_path.suffix.lower() == '.json':
                json.dump(data, f, indent=2, default=str)
            else:  # Save as YAML
                yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
        
        logger.info(f"Configuration saved to {config_path}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to save config to {config_path}: {e}")
        return False


def create_default_config() -> Settings:
    """Create default configuration with common patterns."""
    settings = Settings()
    
    # Add some common custom patterns
    settings.custom_patterns.update({
        'employee_id': r'\b(?:EMP|EMPLOYEE)[-\s]*(?:ID|NUM)?[-\s]*:?\s*([A-Z0-9]{4,12})\b',
        'customer_id': r'\b(?:CUST|CUSTOMER)[-\s]*(?:ID|NUM)?[-\s]*:?\s*([A-Z0-9]{6,15})\b',
        'policy_number': r'\b(?:POLICY|POL)[-\s]*(?:NO|NUM|NUMBER)?[-\s]*:?\s*([A-Z0-9]{8,20})\b',
        'claim_number': r'\b(?:CLAIM)[-\s]*(?:NO|NUM|NUMBER)?[-\s]*:?\s*([A-Z0-9]{6,15})\b',
        'medical_record': r'\b(?:MR|MRN|MEDICAL\s+RECORD)[-\s]*(?:NO|NUM|NUMBER)?[-\s]*:?\s*([0-9]{6,12})\b'
    })
    
    return settings


def merge_configs(base: Settings, override: Settings) -> Settings:
    """
    Merge two configuration objects, with override taking precedence.
    
    Args:
        base: Base configuration
        override: Override configuration
        
    Returns:
        Merged configuration
    """
    base_dict = base.to_dict()
    override_dict = override.to_dict()
    
    # Deep merge dictionaries
    def deep_merge(base_dict: Dict, override_dict: Dict) -> Dict:
        result = base_dict.copy()
        
        for key, value in override_dict.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    merged_dict = deep_merge(base_dict, override_dict)
    return Settings.from_dict(merged_dict)


def get_config_template() -> str:
    """Get a configuration file template with documentation."""
    return """
# PDF PI Cleaner Configuration File
# This file controls the behavior of the PDF anonymization process

# Detection Settings
confidence_threshold: 0.6  # Minimum confidence for PII detection (0.0-1.0)
pii_types: null  # Specific PII types to detect, null means all types
  # Examples:
  # - name
  # - email  
  # - phone
  # - ssn

# Custom regex patterns for additional PII detection
custom_patterns:
  # employee_id: "\\b(?:EMP|EMPLOYEE)[-\\s]*(?:ID|NUM)?[-\\s]*:?\\s*([A-Z0-9]{4,12})\\b"
  # customer_id: "\\b(?:CUST|CUSTOMER)[-\\s]*(?:ID|NUM)?[-\\s]*:?\\s*([A-Z0-9]{6,15})\\b"

# Processing Settings  
preserve_layout: true      # Try to preserve original PDF layout
preserve_images: true      # Keep images in the output PDF
consistent_replacements: true  # Same text gets same replacement

# Anonymization Settings
faker_locale: "en_US"      # Locale for generated fake data
faker_seed: null           # Random seed for reproducible results

# Performance Settings
max_file_size_mb: 100.0    # Maximum file size to process
batch_size: 10             # Number of files to process in batch
parallel_processing: false # Enable parallel processing (experimental)
max_workers: 4             # Number of parallel workers

# Output Settings
output_format: "pdf"       # Output format (currently only PDF)
create_reports: false      # Generate anonymization reports
report_format: "pdf"       # Report format (pdf, json, html)
backup_originals: true     # Create backups of original files

# Logging Settings
log_level: "INFO"          # Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
log_file: null             # Log file path (null for console only)
json_logs: false           # Use JSON log format
"""


def export_config_template(output_path: Path) -> bool:
    """
    Export a configuration template to a file.
    
    Args:
        output_path: Where to save the template
        
    Returns:
        True if successful
    """
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(get_config_template().strip())
        
        return True
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to export config template: {e}")
        return False