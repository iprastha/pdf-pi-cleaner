#!/usr/bin/env python3
"""
Basic usage example for PDF PI Cleaner.

This example demonstrates how to clean a single PDF file using the Python API.
"""

import logging
from pathlib import Path
from src.pdf_pi_cleaner.core.cleaner import PDFCleaner, CleaningConfig
from src.pdf_pi_cleaner.core.detector import PIIType

def main():
    """Main example function."""
    
    # Setup logging to see what's happening
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    
    # Define input and output paths
    input_file = Path("sample_invoice.pdf")  # Replace with your PDF path
    output_file = Path("cleaned_invoice.pdf")
    
    # Check if input file exists
    if not input_file.exists():
        print(f"Error: Input file '{input_file}' not found.")
        print("Please place a PDF file named 'sample_invoice.pdf' in this directory or update the path.")
        return
    
    print(f"Cleaning PDF: {input_file}")
    print(f"Output will be saved to: {output_file}")
    
    # Create configuration (using defaults)
    config = CleaningConfig(
        confidence_threshold=0.7,  # Slightly higher threshold for better precision
        preserve_layout=True,      # Keep the original layout
        preserve_images=True,      # Keep images
        consistent_replacements=True,  # Same PII gets same replacement
        faker_locale='en_US'       # Use US English for fake data generation
    )
    
    # Initialize the PDF cleaner
    cleaner = PDFCleaner(config)
    
    # Clean the PDF
    result = cleaner.clean_pdf(input_file, output_file, create_report=True)
    
    # Display results
    if result.success:
        print(f"\n✅ PDF cleaned successfully!")
        print(f"   Output file: {result.output_file}")
        print(f"   Replacements made: {result.replacements_made}")
        print(f"   PII types found: {', '.join(t.value for t in result.pii_types_found)}")
        print(f"   Processing time: {result.processing_time:.2f} seconds")
        
        if result.report_file:
            print(f"   Report generated: {result.report_file}")
    else:
        print(f"\n❌ PDF cleaning failed: {result.error_message}")


def preview_example():
    """Example of previewing PII detection without cleaning."""
    
    input_file = Path("sample_invoice.pdf")
    
    if not input_file.exists():
        print(f"Preview example: Input file '{input_file}' not found.")
        return
    
    print(f"\n--- Previewing PII Detection for {input_file} ---")
    
    # Create cleaner with default config
    cleaner = PDFCleaner()
    
    # Preview what would be detected/cleaned
    preview = cleaner.preview_pii_detection(input_file)
    
    if 'error' in preview:
        print(f"Error during preview: {preview['error']}")
        return
    
    print(f"Pages: {preview['page_count']}")
    print(f"Total PII matches found: {preview['total_matches']}")
    print(f"High-confidence matches: {preview['high_confidence_matches']}")
    print(f"Confidence threshold: {preview['confidence_threshold']}")
    
    if preview['pii_types_found']:
        print(f"PII types detected: {', '.join(preview['pii_types_found'])}")
        
        print("\nSample matches:")
        for match in preview['sample_matches'][:5]:  # Show first 5
            print(f"  - {match['type']}: '{match['text']}' (confidence: {match['confidence']:.3f}, page: {match['page']})")
    else:
        print("No PII detected!")


def selective_cleaning_example():
    """Example of cleaning only specific types of PII."""
    
    input_file = Path("sample_invoice.pdf")
    output_file = Path("selective_cleaned_invoice.pdf")
    
    if not input_file.exists():
        print(f"Selective cleaning example: Input file '{input_file}' not found.")
        return
    
    print(f"\n--- Selective PII Cleaning for {input_file} ---")
    
    # Configure to only clean email addresses and phone numbers
    config = CleaningConfig(
        pii_types={PIIType.EMAIL, PIIType.PHONE},  # Only these types
        confidence_threshold=0.6,
        preserve_layout=True
    )
    
    cleaner = PDFCleaner(config)
    result = cleaner.clean_pdf(input_file, output_file)
    
    if result.success:
        print(f"✅ Selective cleaning completed!")
        print(f"   Only cleaned: email, phone")
        print(f"   Replacements: {result.replacements_made}")
        print(f"   Output: {result.output_file}")
    else:
        print(f"❌ Selective cleaning failed: {result.error_message}")


def batch_processing_example():
    """Example of processing multiple PDF files."""
    
    input_dir = Path("input_pdfs")
    output_dir = Path("cleaned_pdfs")
    
    # Create directories if they don't exist
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)
    
    # Check if there are any PDFs to process
    pdf_files = list(input_dir.glob("*.pdf"))
    if not pdf_files:
        print(f"Batch processing example: No PDF files found in '{input_dir}'")
        print(f"Please add some PDF files to the '{input_dir}' directory.")
        return
    
    print(f"\n--- Batch Processing Example ---")
    print(f"Processing {len(pdf_files)} PDF files from '{input_dir}'")
    
    # Configure for batch processing
    config = CleaningConfig(
        confidence_threshold=0.7,
        preserve_layout=True,
        preserve_images=True
    )
    
    cleaner = PDFCleaner(config)
    
    # Process all PDFs in the directory
    results = cleaner.batch_clean_pdfs(input_dir, output_dir, create_reports=False)
    
    # Summary
    successful = sum(1 for r in results if r.success)
    total_replacements = sum(r.replacements_made for r in results if r.success)
    
    print(f"\nBatch processing completed:")
    print(f"  ✅ Successful: {successful}/{len(results)}")
    print(f"  🔄 Total replacements: {total_replacements}")
    print(f"  📁 Output directory: {output_dir}")
    
    # Show failed files if any
    failed = [r for r in results if not r.success]
    if failed:
        print(f"  ❌ Failed files:")
        for result in failed:
            print(f"     - {result.output_file.name}: {result.error_message}")


if __name__ == "__main__":
    print("PDF PI Cleaner - Basic Usage Examples")
    print("=" * 40)
    
    try:
        # Run basic example
        main()
        
        # Run preview example
        preview_example()
        
        # Run selective cleaning example
        selective_cleaning_example()
        
        # Run batch processing example
        batch_processing_example()
        
    except KeyboardInterrupt:
        print("\nExecution interrupted by user.")
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\nDone! Check the output files to see the results.")