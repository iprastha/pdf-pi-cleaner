"""Main PDFCleaner class that orchestrates the entire anonymization process."""

import logging
import time
from typing import Optional, Set, Dict, List, Any
from pathlib import Path
from dataclasses import dataclass

from .extractor import PDFExtractor, ExtractedContent
from .detector import PIIDetector, PIIMatch, PIIType
from .anonymizer import DataAnonymizer
from .layout import LayoutAnalyzer, TextReplacement
from .reconstructor import PDFReconstructor


@dataclass
class CleaningConfig:
    """Configuration for PDF cleaning process."""
    pii_types: Optional[Set[PIIType]] = None
    confidence_threshold: float = 0.6
    preserve_layout: bool = True
    preserve_images: bool = True
    consistent_replacements: bool = True
    custom_patterns: Optional[Dict[str, str]] = None
    faker_locale: str = 'en_US'
    faker_seed: Optional[int] = None


@dataclass
class CleaningResult:
    """Result of the PDF cleaning process."""
    success: bool
    output_file: Path
    replacements_made: int
    pii_types_found: Set[PIIType]
    processing_time: float
    error_message: Optional[str] = None
    report_file: Optional[Path] = None


class PDFCleaner:
    """Main class for cleaning personal information from PDF files."""
    
    def __init__(self, config: Optional[CleaningConfig] = None):
        """
        Initialize the PDF cleaner.
        
        Args:
            config: Configuration for the cleaning process
        """
        self.config = config or CleaningConfig()
        self.logger = self._setup_logging()
        
        # Initialize components
        self.extractor = PDFExtractor()
        self.detector = PIIDetector(custom_patterns=self.config.custom_patterns)
        self.anonymizer = DataAnonymizer(
            locale=self.config.faker_locale,
            seed=self.config.faker_seed
        )
        self.layout_analyzer = LayoutAnalyzer()
        self.reconstructor = PDFReconstructor(preserve_layout=self.config.preserve_layout)
        
        self.logger.info("PDFCleaner initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the PDF cleaner."""
        logger = logging.getLogger(__name__)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        
        return logger
    
    def clean_pdf(self, input_file: Path, output_file: Path, 
                  create_report: bool = False) -> CleaningResult:
        """
        Clean personal information from a PDF file.
        
        Args:
            input_file: Path to input PDF file
            output_file: Path for cleaned output PDF
            create_report: Whether to create an anonymization report
            
        Returns:
            CleaningResult with details about the process
        """
        start_time = time.time()
        
        try:
            self.logger.info(f"Starting PDF cleaning: {input_file} -> {output_file}")
            
            # Validate inputs
            if not self._validate_inputs(input_file, output_file):
                return CleaningResult(
                    success=False,
                    output_file=output_file,
                    replacements_made=0,
                    pii_types_found=set(),
                    processing_time=0,
                    error_message="Input validation failed"
                )
            
            # Step 1: Extract content from PDF
            self.logger.info("Extracting PDF content...")
            content = self.extractor.extract_content(input_file)
            
            # Step 2: Detect PII in extracted content
            self.logger.info("Detecting personal information...")
            matches = self.detector.detect_pii(content, self.config.pii_types)
            
            # Filter by confidence threshold
            high_confidence_matches = self.detector.filter_by_confidence(
                matches, self.config.confidence_threshold
            )
            
            self.logger.info(f"Found {len(high_confidence_matches)} high-confidence PII matches")
            
            if not high_confidence_matches:
                self.logger.info("No PII found above confidence threshold, copying original file")
                return self._copy_original_file(input_file, output_file, start_time)
            
            # Step 3: Generate anonymized replacements
            self.logger.info("Generating anonymized replacements...")
            anonymized_data = self.anonymizer.anonymize_matches(
                high_confidence_matches, 
                consistent=self.config.consistent_replacements
            )
            
            # Step 4: Create text replacement instructions
            self.logger.info("Creating layout-aware replacements...")
            replacement_map = {}
            for match, replacement in anonymized_data.items():
                replacement_map[match.text] = replacement
            
            replacements = self.layout_analyzer.create_replacement_map(
                high_confidence_matches, replacement_map
            )
            
            # Optimize replacements for better visual results
            optimized_replacements = self.layout_analyzer.optimize_replacements(replacements)
            
            # Step 5: Reconstruct PDF with anonymized content
            self.logger.info("Reconstructing PDF with anonymized content...")
            reconstruction_success = self.reconstructor.reconstruct_pdf(
                input_file, output_file, optimized_replacements, content,
                preserve_images=self.config.preserve_images
            )
            
            if not reconstruction_success:
                return CleaningResult(
                    success=False,
                    output_file=output_file,
                    replacements_made=0,
                    pii_types_found=set(),
                    processing_time=time.time() - start_time,
                    error_message="PDF reconstruction failed"
                )
            
            # Step 6: Create report if requested
            report_file = None
            if create_report:
                report_file = output_file.parent / f"{output_file.stem}_report.pdf"
                stats = self._create_processing_stats(content, high_confidence_matches, start_time)
                self.reconstructor.create_anonymization_report(
                    report_file, optimized_replacements, stats
                )
            
            # Create successful result
            pii_types_found = set(match.type for match in high_confidence_matches)
            processing_time = time.time() - start_time
            
            self.logger.info(f"PDF cleaning completed successfully in {processing_time:.2f} seconds")
            
            return CleaningResult(
                success=True,
                output_file=output_file,
                replacements_made=len(optimized_replacements),
                pii_types_found=pii_types_found,
                processing_time=processing_time,
                report_file=report_file
            )
            
        except Exception as e:
            self.logger.error(f"PDF cleaning failed: {e}")
            return CleaningResult(
                success=False,
                output_file=output_file,
                replacements_made=0,
                pii_types_found=set(),
                processing_time=time.time() - start_time,
                error_message=str(e)
            )
    
    def batch_clean_pdfs(self, input_dir: Path, output_dir: Path, 
                        pattern: str = "*.pdf", create_reports: bool = False) -> List[CleaningResult]:
        """
        Clean multiple PDF files in a directory.
        
        Args:
            input_dir: Directory containing input PDF files
            output_dir: Directory for cleaned output PDFs
            pattern: File pattern to match (default: "*.pdf")
            create_reports: Whether to create reports for each file
            
        Returns:
            List of CleaningResult objects for each processed file
        """
        self.logger.info(f"Starting batch cleaning: {input_dir} -> {output_dir}")
        
        if not input_dir.exists() or not input_dir.is_dir():
            self.logger.error(f"Input directory does not exist: {input_dir}")
            return []
        
        # Create output directory if it doesn't exist
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Find all PDF files matching pattern
        pdf_files = list(input_dir.glob(pattern))
        self.logger.info(f"Found {len(pdf_files)} PDF files to process")
        
        results = []
        for pdf_file in pdf_files:
            output_file = output_dir / f"cleaned_{pdf_file.name}"
            
            self.logger.info(f"Processing {pdf_file.name}...")
            result = self.clean_pdf(pdf_file, output_file, create_reports)
            results.append(result)
            
            if result.success:
                self.logger.info(f"Successfully processed {pdf_file.name}")
            else:
                self.logger.error(f"Failed to process {pdf_file.name}: {result.error_message}")
        
        # Log summary
        successful = sum(1 for r in results if r.success)
        total_replacements = sum(r.replacements_made for r in results)
        
        self.logger.info(f"Batch processing completed: {successful}/{len(results)} files processed successfully")
        self.logger.info(f"Total PII replacements made: {total_replacements}")
        
        return results
    
    def _validate_inputs(self, input_file: Path, output_file: Path) -> bool:
        """Validate input parameters."""
        if not input_file.exists():
            self.logger.error(f"Input file does not exist: {input_file}")
            return False
        
        if not input_file.suffix.lower() == '.pdf':
            self.logger.error(f"Input file is not a PDF: {input_file}")
            return False
        
        # Ensure output directory exists
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Check if input and output are the same file
        if input_file.resolve() == output_file.resolve():
            self.logger.error("Input and output files cannot be the same")
            return False
        
        return True
    
    def _copy_original_file(self, input_file: Path, output_file: Path, start_time: float) -> CleaningResult:
        """Copy original file when no PII is found."""
        try:
            import shutil
            shutil.copy2(input_file, output_file)
            
            return CleaningResult(
                success=True,
                output_file=output_file,
                replacements_made=0,
                pii_types_found=set(),
                processing_time=time.time() - start_time
            )
        except Exception as e:
            return CleaningResult(
                success=False,
                output_file=output_file,
                replacements_made=0,
                pii_types_found=set(),
                processing_time=time.time() - start_time,
                error_message=f"Failed to copy original file: {e}"
            )
    
    def _create_processing_stats(self, content: ExtractedContent, 
                               matches: List[PIIMatch], start_time: float) -> Dict[str, Any]:
        """Create processing statistics for reporting."""
        pii_summary = self.detector.get_pii_summary(matches)
        
        return {
            'page_count': content.page_count,
            'total_text_spans': len(content.text_spans),
            'pii_matches_found': len(matches),
            'pii_types': list(pii_summary.keys()),
            'pii_counts': {str(k): v for k, v in pii_summary.items()},
            'processing_time': time.time() - start_time,
            'confidence_threshold': self.config.confidence_threshold,
            'preserve_layout': self.config.preserve_layout
        }
    
    def get_supported_pii_types(self) -> Set[PIIType]:
        """Get the set of supported PII types."""
        return set(PIIType)
    
    def update_config(self, config: CleaningConfig) -> None:
        """Update the cleaning configuration."""
        self.config = config
        
        # Reinitialize components that depend on config
        self.detector = PIIDetector(custom_patterns=self.config.custom_patterns)
        self.anonymizer = DataAnonymizer(
            locale=self.config.faker_locale,
            seed=self.config.faker_seed
        )
        self.reconstructor = PDFReconstructor(preserve_layout=self.config.preserve_layout)
        
        self.logger.info("Configuration updated successfully")
    
    def preview_pii_detection(self, input_file: Path) -> Dict[str, Any]:
        """
        Preview PII detection without cleaning the file.
        
        Args:
            input_file: Path to input PDF file
            
        Returns:
            Dictionary with detected PII information
        """
        try:
            self.logger.info(f"Previewing PII detection for: {input_file}")
            
            # Extract content
            content = self.extractor.extract_content(input_file)
            
            # Detect PII
            matches = self.detector.detect_pii(content, self.config.pii_types)
            high_confidence_matches = self.detector.filter_by_confidence(
                matches, self.config.confidence_threshold
            )
            
            # Create summary
            pii_summary = self.detector.get_pii_summary(high_confidence_matches)
            
            preview = {
                'file_path': str(input_file),
                'page_count': content.page_count,
                'total_matches': len(matches),
                'high_confidence_matches': len(high_confidence_matches),
                'pii_types_found': [str(t) for t in pii_summary.keys()],
                'pii_counts': {str(k): v for k, v in pii_summary.items()},
                'confidence_threshold': self.config.confidence_threshold,
                'sample_matches': [
                    {
                        'type': str(match.type),
                        'text': match.text[:20] + "..." if len(match.text) > 20 else match.text,
                        'confidence': round(match.confidence, 3),
                        'page': match.span.page_num + 1
                    }
                    for match in high_confidence_matches[:10]
                ]
            }
            
            return preview
            
        except Exception as e:
            self.logger.error(f"PII detection preview failed: {e}")
            return {'error': str(e)}