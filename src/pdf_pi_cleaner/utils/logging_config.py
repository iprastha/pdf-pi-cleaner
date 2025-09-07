"""Comprehensive logging configuration for PDF PI Cleaner."""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional, Dict, Any
from rich.console import Console
from rich.logging import RichHandler
import json


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for different log levels."""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green  
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        if record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"
        return super().format(record)


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record):
        log_entry = {
            'timestamp': self.formatTime(record, self.datefmt),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
            
        return json.dumps(log_entry)


def setup_logging(level: str = "INFO", 
                 log_file: Optional[Path] = None,
                 use_rich: bool = True,
                 json_format: bool = False,
                 max_bytes: int = 10 * 1024 * 1024,  # 10MB
                 backup_count: int = 5) -> logging.Logger:
    """
    Setup comprehensive logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for logging
        use_rich: Use Rich for colorized console output
        json_format: Use JSON formatting for structured logs
        max_bytes: Maximum log file size before rotation
        backup_count: Number of backup files to keep
        
    Returns:
        Configured root logger
    """
    # Clear existing handlers
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    
    # Set logging level
    numeric_level = getattr(logging, level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f'Invalid log level: {level}')
    root_logger.setLevel(numeric_level)
    
    # Console handler
    if use_rich:
        console = Console()
        console_handler = RichHandler(
            console=console,
            show_time=True,
            show_path=True,
            markup=True,
            rich_tracebacks=True
        )
        console_format = "%(message)s"
    else:
        console_handler = logging.StreamHandler(sys.stdout)
        if json_format:
            console_format = JSONFormatter()
        else:
            console_format = ColoredFormatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
    
    if not isinstance(console_format, logging.Formatter):
        console_handler.setFormatter(logging.Formatter(console_format))
    else:
        console_handler.setFormatter(console_format)
    
    root_logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        
        if json_format:
            file_formatter = JSONFormatter()
        else:
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
            )
        
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name."""
    return logging.getLogger(name)


class LoggingContext:
    """Context manager for temporary logging configuration changes."""
    
    def __init__(self, logger: logging.Logger, level: Optional[str] = None):
        self.logger = logger
        self.old_level = logger.level
        self.new_level = getattr(logging, level.upper()) if level else None
    
    def __enter__(self):
        if self.new_level is not None:
            self.logger.setLevel(self.new_level)
        return self.logger
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logger.setLevel(self.old_level)


class ProcessingLogger:
    """Specialized logger for processing operations with progress tracking."""
    
    def __init__(self, name: str, total_items: Optional[int] = None):
        self.logger = logging.getLogger(name)
        self.total_items = total_items
        self.processed_items = 0
        
    def log_progress(self, message: str, increment: int = 1):
        """Log progress with item counting."""
        self.processed_items += increment
        
        if self.total_items:
            progress = (self.processed_items / self.total_items) * 100
            self.logger.info(f"{message} ({self.processed_items}/{self.total_items} - {progress:.1f}%)")
        else:
            self.logger.info(f"{message} (item #{self.processed_items})")
    
    def log_completion(self, message: str = "Processing completed"):
        """Log completion with final statistics."""
        if self.total_items:
            self.logger.info(f"{message} - {self.processed_items}/{self.total_items} items processed")
        else:
            self.logger.info(f"{message} - {self.processed_items} items processed")


def log_exception(logger: logging.Logger, message: str = "An error occurred"):
    """Decorator to log exceptions with full traceback."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.exception(f"{message}: {e}")
                raise
        return wrapper
    return decorator


def configure_library_logging():
    """Configure logging for third-party libraries to reduce noise."""
    # Reduce verbosity of common libraries
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('reportlab').setLevel(logging.WARNING)
    logging.getLogger('faker').setLevel(logging.WARNING)


# Performance logging utilities
class PerformanceLogger:
    """Logger for performance monitoring and timing."""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self._timers: Dict[str, float] = {}
    
    def start_timer(self, operation: str):
        """Start timing an operation."""
        import time
        self._timers[operation] = time.time()
        self.logger.debug(f"Started timing: {operation}")
    
    def end_timer(self, operation: str, log_level: str = "INFO"):
        """End timing and log the duration."""
        import time
        if operation not in self._timers:
            self.logger.warning(f"Timer not found for operation: {operation}")
            return
        
        duration = time.time() - self._timers[operation]
        del self._timers[operation]
        
        log_method = getattr(self.logger, log_level.lower())
        log_method(f"Operation '{operation}' completed in {duration:.3f} seconds")
        
        return duration
    
    def log_memory_usage(self, operation: str = "Memory usage"):
        """Log current memory usage."""
        try:
            import psutil
            import os
            
            process = psutil.Process(os.getpid())
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / (1024 * 1024)
            
            self.logger.info(f"{operation}: {memory_mb:.1f} MB")
            
        except ImportError:
            self.logger.debug("psutil not available for memory monitoring")


# Error handling utilities
class ErrorCollector:
    """Collect and summarize errors during batch operations."""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.errors: List[Dict[str, Any]] = []
    
    def add_error(self, operation: str, error: Exception, context: Optional[Dict] = None):
        """Add an error to the collection."""
        error_info = {
            'operation': operation,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context or {}
        }
        
        self.errors.append(error_info)
        self.logger.error(f"Error in {operation}: {error}")
    
    def log_summary(self):
        """Log a summary of all collected errors."""
        if not self.errors:
            self.logger.info("No errors occurred during processing")
            return
        
        self.logger.error(f"Processing completed with {len(self.errors)} errors:")
        
        # Group errors by type
        error_types = {}
        for error in self.errors:
            error_type = error['error_type']
            error_types[error_type] = error_types.get(error_type, 0) + 1
        
        for error_type, count in error_types.items():
            self.logger.error(f"  {error_type}: {count} occurrences")
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get a summary of errors as a dictionary."""
        error_types = {}
        for error in self.errors:
            error_type = error['error_type']
            error_types[error_type] = error_types.get(error_type, 0) + 1
        
        return {
            'total_errors': len(self.errors),
            'error_types': error_types,
            'errors': self.errors
        }