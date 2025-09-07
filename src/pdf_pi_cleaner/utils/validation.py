"""Input validation and error handling utilities."""

import re
import logging
import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Union
import fitz  # PyMuPDF
from pydantic import BaseModel, validator, ValidationError


class FileValidationError(Exception):
    """Custom exception for file validation errors."""
    pass


class PDFValidationError(Exception):
    """Custom exception for PDF-specific validation errors."""
    pass


class ConfigValidationError(Exception):
    """Custom exception for configuration validation errors."""
    pass


def validate_file_path(file_path: Union[str, Path], 
                      must_exist: bool = True,
                      allowed_extensions: Optional[List[str]] = None) -> Path:
    """
    Validate a file path with comprehensive checks.
    
    Args:
        file_path: Path to validate
        must_exist: Whether the file must already exist
        allowed_extensions: List of allowed file extensions (e.g., ['.pdf'])
        
    Returns:
        Validated Path object
        
    Raises:
        FileValidationError: If validation fails
    """
    if isinstance(file_path, str):
        path = Path(file_path)
    else:
        path = file_path
    
    # Check if file exists when required
    if must_exist and not path.exists():
        raise FileValidationError(f"File does not exist: {path}")
    
    # Check if it's a file (not directory) when it exists
    if path.exists() and not path.is_file():
        raise FileValidationError(f"Path is not a file: {path}")
    
    # Check file extension
    if allowed_extensions:
        if path.suffix.lower() not in [ext.lower() for ext in allowed_extensions]:
            raise FileValidationError(f"Invalid file extension. Expected one of {allowed_extensions}, got {path.suffix}")
    
    # Check file permissions
    if path.exists():
        try:
            # Test readability by attempting to open
            with open(path, 'rb') as f:
                pass
        except (PermissionError, OSError) as e:
            raise FileValidationError(f"File is not readable: {path} - {e}")
    
    return path


def validate_directory_path(dir_path: Union[str, Path], 
                          must_exist: bool = True,
                          create_if_missing: bool = False) -> Path:
    """
    Validate a directory path.
    
    Args:
        dir_path: Directory path to validate
        must_exist: Whether the directory must already exist
        create_if_missing: Create directory if it doesn't exist
        
    Returns:
        Validated Path object
        
    Raises:
        FileValidationError: If validation fails
    """
    if isinstance(dir_path, str):
        path = Path(dir_path)
    else:
        path = dir_path
    
    if not path.exists():
        if must_exist and not create_if_missing:
            raise FileValidationError(f"Directory does not exist: {path}")
        elif create_if_missing:
            try:
                path.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise FileValidationError(f"Failed to create directory {path}: {e}")
    
    if path.exists() and not path.is_dir():
        raise FileValidationError(f"Path is not a directory: {path}")
    
    return path


def validate_pdf_file(pdf_path: Path, check_encryption: bool = True) -> Dict[str, Any]:
    """
    Validate a PDF file and return metadata.
    
    Args:
        pdf_path: Path to PDF file
        check_encryption: Whether to check for password protection
        
    Returns:
        Dictionary with PDF metadata and validation results
        
    Raises:
        PDFValidationError: If PDF validation fails
    """
    try:
        doc = fitz.open(str(pdf_path))
        
        # Basic PDF validation
        if not doc.is_pdf:
            doc.close()
            raise PDFValidationError(f"File is not a valid PDF: {pdf_path}")
        
        # Check for encryption
        if check_encryption and doc.is_encrypted:
            doc.close()
            raise PDFValidationError(f"PDF is password protected: {pdf_path}")
        
        # Collect metadata
        metadata = {
            'page_count': doc.page_count,
            'is_encrypted': doc.is_encrypted,
            'metadata': doc.metadata or {},
            'file_size': pdf_path.stat().st_size,
            'is_valid': True
        }
        
        # Check if PDF has content
        has_content = False
        for page_num in range(min(doc.page_count, 3)):  # Check first 3 pages
            page = doc[page_num]
            text = page.get_text().strip()
            if text:
                has_content = True
                break
        
        metadata['has_text_content'] = has_content
        
        doc.close()
        return metadata
        
    except Exception as e:
        raise PDFValidationError(f"Failed to validate PDF {pdf_path}: {e}")


def validate_regex_pattern(pattern: str, test_strings: Optional[List[str]] = None) -> bool:
    """
    Validate a regex pattern.
    
    Args:
        pattern: Regex pattern to validate
        test_strings: Optional list of strings to test pattern against
        
    Returns:
        True if pattern is valid
        
    Raises:
        ValidationError: If pattern is invalid
    """
    try:
        compiled_pattern = re.compile(pattern)
        
        # Test against provided strings if any
        if test_strings:
            for test_string in test_strings:
                try:
                    compiled_pattern.search(test_string)
                except Exception as e:
                    raise ValidationError(f"Pattern failed on test string '{test_string}': {e}")
        
        return True
        
    except re.error as e:
        raise ValidationError(f"Invalid regex pattern '{pattern}': {e}")


class PDFCleanerConfig(BaseModel):
    """Pydantic model for validating PDF cleaner configuration."""
    
    confidence_threshold: float = 0.6
    preserve_layout: bool = True
    preserve_images: bool = True
    consistent_replacements: bool = True
    faker_locale: str = 'en_US'
    faker_seed: Optional[int] = None
    custom_patterns: Optional[Dict[str, str]] = None
    max_file_size_mb: float = 100.0
    batch_size: int = 10
    
    @validator('confidence_threshold')
    def validate_confidence_threshold(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('confidence_threshold must be between 0.0 and 1.0')
        return v
    
    @validator('faker_seed')
    def validate_faker_seed(cls, v):
        if v is not None and (v < 0 or v > 2**32 - 1):
            raise ValueError('faker_seed must be between 0 and 2^32-1')
        return v
    
    @validator('custom_patterns')
    def validate_custom_patterns(cls, v):
        if v is not None:
            for name, pattern in v.items():
                try:
                    re.compile(pattern)
                except re.error as e:
                    raise ValueError(f"Invalid regex pattern for '{name}': {e}")
        return v
    
    @validator('max_file_size_mb')
    def validate_max_file_size(cls, v):
        if v <= 0:
            raise ValueError('max_file_size_mb must be positive')
        return v
    
    @validator('batch_size')
    def validate_batch_size(cls, v):
        if v < 1:
            raise ValueError('batch_size must be at least 1')
        return v


def validate_config(config_dict: Dict[str, Any]) -> PDFCleanerConfig:
    """
    Validate configuration dictionary using Pydantic model.
    
    Args:
        config_dict: Configuration dictionary to validate
        
    Returns:
        Validated PDFCleanerConfig object
        
    Raises:
        ConfigValidationError: If validation fails
    """
    try:
        return PDFCleanerConfig(**config_dict)
    except ValidationError as e:
        raise ConfigValidationError(f"Configuration validation failed: {e}")


def check_file_size(file_path: Path, max_size_mb: float) -> bool:
    """
    Check if file size is within limits.
    
    Args:
        file_path: Path to file
        max_size_mb: Maximum allowed size in MB
        
    Returns:
        True if file size is acceptable
        
    Raises:
        FileValidationError: If file is too large
    """
    if not file_path.exists():
        raise FileValidationError(f"File does not exist: {file_path}")
    
    file_size_mb = file_path.stat().st_size / (1024 * 1024)
    
    if file_size_mb > max_size_mb:
        raise FileValidationError(f"File too large: {file_size_mb:.1f}MB exceeds limit of {max_size_mb}MB")
    
    return True


def validate_output_permissions(output_path: Path) -> bool:
    """
    Check if output location is writable.
    
    Args:
        output_path: Intended output file path
        
    Returns:
        True if location is writable
        
    Raises:
        FileValidationError: If location is not writable
    """
    output_dir = output_path.parent
    
    # Check if directory exists and is writable
    if output_dir.exists():
        if not output_dir.is_dir():
            raise FileValidationError(f"Output parent is not a directory: {output_dir}")
        if not os.access(output_dir, os.W_OK):
            raise FileValidationError(f"Output directory is not writable: {output_dir}")
    else:
        # Try to create directory
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise FileValidationError(f"Cannot create output directory {output_dir}: {e}")
    
    # Check if output file already exists and is writable
    if output_path.exists():
        if not output_path.is_file():
            raise FileValidationError(f"Output path exists but is not a file: {output_path}")
        if not os.access(output_path, os.W_OK):
            raise FileValidationError(f"Output file is not writable: {output_path}")
    
    return True


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """
    Sanitize filename to be safe for filesystem.
    
    Args:
        filename: Original filename
        max_length: Maximum length for filename
        
    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    invalid_chars = r'[<>:"/\\|?*\x00-\x1f]'
    sanitized = re.sub(invalid_chars, '_', filename)
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip('. ')
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'untitled'
    
    # Truncate if too long
    if len(sanitized) > max_length:
        name, ext = Path(sanitized).stem, Path(sanitized).suffix
        max_name_length = max_length - len(ext)
        if max_name_length > 0:
            sanitized = name[:max_name_length] + ext
        else:
            sanitized = name[:max_length]
    
    return sanitized


class ValidationSummary:
    """Collect and report validation results."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.info: List[str] = []
    
    def add_error(self, message: str):
        """Add an error message."""
        self.errors.append(message)
        self.logger.error(message)
    
    def add_warning(self, message: str):
        """Add a warning message."""
        self.warnings.append(message)
        self.logger.warning(message)
    
    def add_info(self, message: str):
        """Add an info message."""
        self.info.append(message)
        self.logger.info(message)
    
    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return len(self.errors) > 0
    
    def get_summary(self) -> Dict[str, Any]:
        """Get validation summary."""
        return {
            'errors': self.errors,
            'warnings': self.warnings,
            'info': self.info,
            'has_errors': self.has_errors(),
            'total_issues': len(self.errors) + len(self.warnings)
        }
    
    def log_summary(self):
        """Log the validation summary."""
        if self.has_errors():
            self.logger.error(f"Validation failed with {len(self.errors)} errors and {len(self.warnings)} warnings")
        elif self.warnings:
            self.logger.warning(f"Validation completed with {len(self.warnings)} warnings")
        else:
            self.logger.info("Validation completed successfully")