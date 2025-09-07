#!/usr/bin/env python3
"""
Command-line interface usage examples for PDF PI Cleaner.

This script demonstrates various CLI commands and their usage patterns.
It doesn't actually run the commands (to avoid dependencies on actual files),
but shows you the commands you would run.
"""

import subprocess
from pathlib import Path


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print('=' * 60)


def print_command(description: str, command: str, explanation: str = ""):
    """Print a formatted command example."""
    print(f"\n📋 {description}")
    print(f"   Command: {command}")
    if explanation:
        print(f"   Info: {explanation}")


def show_basic_cli_examples():
    """Show basic CLI usage examples."""
    
    print_section("Basic CLI Usage Examples")
    
    print_command(
        "Clean a single PDF file",
        "python -m pdf_pi_cleaner.cli clean input.pdf output.pdf",
        "Uses default settings to anonymize all PII types"
    )
    
    print_command(
        "Clean with custom confidence threshold",
        "python -m pdf_pi_cleaner.cli clean --confidence 0.8 input.pdf output.pdf",
        "Only anonymize PII detected with 80%+ confidence"
    )
    
    print_command(
        "Clean without preserving layout", 
        "python -m pdf_pi_cleaner.cli clean --no-layout input.pdf output.pdf",
        "Faster processing, but may change document appearance"
    )
    
    print_command(
        "Clean and generate a report",
        "python -m pdf_pi_cleaner.cli clean --report input.pdf output.pdf",
        "Creates an additional PDF report showing what was anonymized"
    )
    
    print_command(
        "Preview PII detection without cleaning",
        "python -m pdf_pi_cleaner.cli clean --preview input.pdf output.pdf",
        "Shows what would be detected/anonymized without actually doing it"
    )


def show_selective_cleaning_examples():
    """Show examples of selective PII cleaning."""
    
    print_section("Selective PII Cleaning")
    
    print_command(
        "Clean only email addresses",
        "python -m pdf_pi_cleaner.cli clean --pii-types email input.pdf output.pdf",
        "Only anonymizes email addresses, leaves other PII unchanged"
    )
    
    print_command(
        "Clean multiple specific PII types",
        "python -m pdf_pi_cleaner.cli clean --pii-types email --pii-types phone --pii-types ssn input.pdf output.pdf",
        "Anonymizes emails, phone numbers, and SSNs only"
    )
    
    print_command(
        "Clean financial data only",
        "python -m pdf_pi_cleaner.cli clean --pii-types credit_card --pii-types account_number input.pdf output.pdf",
        "Focus on financial information"
    )


def show_batch_processing_examples():
    """Show batch processing examples."""
    
    print_section("Batch Processing")
    
    print_command(
        "Process all PDFs in a directory",
        "python -m pdf_pi_cleaner.cli batch input_folder/ output_folder/",
        "Cleans all PDF files in input_folder and saves to output_folder"
    )
    
    print_command(
        "Batch process with pattern matching",
        "python -m pdf_pi_cleaner.cli batch --pattern 'invoice*.pdf' input_folder/ output_folder/",
        "Only processes files that match the pattern"
    )
    
    print_command(
        "Batch process with limits",
        "python -m pdf_pi_cleaner.cli batch --max-files 10 input_folder/ output_folder/",
        "Process at most 10 files"
    )
    
    print_command(
        "Batch process with error handling",
        "python -m pdf_pi_cleaner.cli batch --continue-on-error input_folder/ output_folder/",
        "Continue processing other files even if some fail"
    )
    
    print_command(
        "Batch process and generate reports",
        "python -m pdf_pi_cleaner.cli batch --report input_folder/ output_folder/",
        "Generate anonymization reports for each processed file"
    )


def show_analysis_examples():
    """Show analysis and inspection examples."""
    
    print_section("Analysis and Inspection")
    
    print_command(
        "Analyze a PDF without cleaning",
        "python -m pdf_pi_cleaner.cli analyze input.pdf",
        "Shows detailed information about PII found in the document"
    )
    
    print_command(
        "Analyze with custom confidence",
        "python -m pdf_pi_cleaner.cli analyze --confidence 0.9 input.pdf",
        "Only show very high-confidence PII detections"
    )
    
    print_command(
        "List supported PII types",
        "python -m pdf_pi_cleaner.cli list-pii-types",
        "Shows all PII types that can be detected and anonymized"
    )


def show_advanced_options():
    """Show advanced CLI options."""
    
    print_section("Advanced Options")
    
    print_command(
        "Use custom faker locale",
        "python -m pdf_pi_cleaner.cli clean --locale es_ES input.pdf output.pdf", 
        "Generate Spanish fake data instead of English"
    )
    
    print_command(
        "Use reproducible results",
        "python -m pdf_pi_cleaner.cli clean --seed 12345 input.pdf output.pdf",
        "Same seed will produce same anonymized output"
    )
    
    print_command(
        "Disable image preservation",
        "python -m pdf_pi_cleaner.cli clean --no-images input.pdf output.pdf",
        "Remove all images from output PDF"
    )
    
    print_command(
        "Use inconsistent replacements", 
        "python -m pdf_pi_cleaner.cli clean --inconsistent input.pdf output.pdf",
        "Same PII text gets different replacements each time"
    )


def show_logging_examples():
    """Show logging and debugging examples."""
    
    print_section("Logging and Debugging")
    
    print_command(
        "Enable verbose logging",
        "python -m pdf_pi_cleaner.cli --verbose clean input.pdf output.pdf",
        "Shows detailed processing information"
    )
    
    print_command(
        "Log to file",
        "python -m pdf_pi_cleaner.cli --log-file processing.log clean input.pdf output.pdf",
        "Saves logs to a file instead of console"
    )
    
    print_command(
        "Use JSON log format",
        "python -m pdf_pi_cleaner.cli --json-logs --log-file logs.json clean input.pdf output.pdf",
        "Structured logging for automated processing"
    )


def show_configuration_examples():
    """Show configuration examples."""
    
    print_section("Configuration Management")
    
    print("💡 Configuration files allow you to save commonly used settings:")
    print("   Create ~/.config/pdf-pi-cleaner/config.yaml with your preferences")
    print("   
    # Example config.yaml content:
    confidence_threshold: 0.8
    preserve_layout: true
    preserve_images: false
    faker_locale: 'en_US'
    create_reports: true
    custom_patterns:
      employee_id: '\\bEMP-\\d{6}\\b'
      project_code: '\\bPRJ-[A-Z]{3}-\\d{4}\\b'
    """)


def show_pipeline_examples():
    """Show examples of using CLI in automated pipelines."""
    
    print_section("Automation and Pipeline Usage")
    
    print("🔧 Shell script examples:")
    print("""
    # Clean all PDFs in a directory and check success
    for pdf in input_folder/*.pdf; do
        if python -m pdf_pi_cleaner.cli clean "$pdf" "cleaned_$(basename "$pdf")"; then
            echo "✅ Successfully cleaned $pdf"
        else
            echo "❌ Failed to clean $pdf"
        fi
    done
    """)
    
    print("🐍 Python automation example:")
    print("""
    import subprocess
    from pathlib import Path
    
    def clean_pdf_batch(input_dir, output_dir):
        cmd = [
            'python', '-m', 'pdf_pi_cleaner.cli', 'batch',
            '--confidence', '0.8',
            '--report',
            str(input_dir),
            str(output_dir)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0, result.stdout, result.stderr
    """)


def show_troubleshooting_tips():
    """Show troubleshooting tips."""
    
    print_section("Troubleshooting Tips")
    
    print("🔍 Common issues and solutions:")
    print("""
    1. "File not found" error:
       - Check that input file path is correct
       - Use absolute paths if relative paths don't work
       
    2. "Permission denied" error:
       - Ensure output directory is writable
       - Check that input PDF is not open in another application
       
    3. "PDF is encrypted" error:
       - The PDF requires a password
       - Remove password protection before processing
       
    4. No PII detected:
       - Try lowering confidence threshold with --confidence 0.4
       - Use --preview to see what's being detected
       - Check if PDF contains searchable text (not just images)
       
    5. Output PDF is blank:
       - Try --no-layout option for simpler reconstruction
       - Check logs with --verbose for more details
       
    6. Processing is slow:
       - Large PDFs take more time
       - Use --no-images to speed up processing
       - Consider batch processing for multiple files
    """)


def main():
    """Main function showing all CLI examples."""
    
    print("PDF PI Cleaner - CLI Usage Examples")
    print("This script shows command-line usage patterns.")
    print("Replace 'input.pdf' and 'output.pdf' with your actual file paths.")
    
    show_basic_cli_examples()
    show_selective_cleaning_examples()
    show_batch_processing_examples()
    show_analysis_examples()
    show_advanced_options()
    show_logging_examples()
    show_configuration_examples()
    show_pipeline_examples()
    show_troubleshooting_tips()
    
    print(f"\n{'=' * 60}")
    print("  Quick Start")
    print('=' * 60)
    print("""
To get started quickly:

1. Install the package:
   pip install -e .

2. Clean a single PDF:
   python -m pdf_pi_cleaner.cli clean your_document.pdf cleaned_document.pdf

3. Preview what would be cleaned:
   python -m pdf_pi_cleaner.cli clean --preview your_document.pdf output.pdf

4. Get help on any command:
   python -m pdf_pi_cleaner.cli --help
   python -m pdf_pi_cleaner.cli clean --help
   python -m pdf_pi_cleaner.cli batch --help
    """)


if __name__ == "__main__":
    main()