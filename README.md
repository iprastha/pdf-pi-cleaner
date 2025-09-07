# PDF PI Cleaner

A secure Python library for anonymizing personal information in PDF files for AI training and data sharing.

## Overview

PDF PI Cleaner automatically detects and replaces personal identifiable information (PII) in PDF documents while preserving the original layout and formatting. This makes it ideal for cleaning financial documents, invoices, medical records, and other sensitive PDFs before using them for AI training or sharing with third parties.

## Features

- 🔍 **Advanced PII Detection**: Detects names, emails, phone numbers, SSNs, credit cards, addresses, and more
- 🎨 **Layout Preservation**: Maintains original document formatting and structure
- 🖼️ **Image Handling**: Preserves or removes images as needed
- 🎲 **Realistic Fake Data**: Generates contextually appropriate replacement data using Faker
- 🔄 **Batch Processing**: Process multiple PDFs efficiently
- 📊 **Detailed Reports**: Generate reports showing what was anonymized
- ⚙️ **Configurable**: Customize detection patterns, confidence thresholds, and processing options
- 🚀 **CLI and API**: Use via command line or integrate into your applications

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/pdf-pi-cleaner.git
cd pdf-pi-cleaner

# Install in development mode
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Quick Start

### Command Line Usage

```bash
# Clean a single PDF
python -m pdf_pi_cleaner.cli clean input.pdf output.pdf

# Preview what would be cleaned
python -m pdf_pi_cleaner.cli clean --preview input.pdf output.pdf

# Clean only specific PII types
python -m pdf_pi_cleaner.cli clean --pii-types email --pii-types phone input.pdf output.pdf

# Batch process a directory
python -m pdf_pi_cleaner.cli batch input_folder/ output_folder/

# Analyze a PDF without cleaning
python -m pdf_pi_cleaner.cli analyze input.pdf
```

### Python API Usage

```python
from pathlib import Path
from pdf_pi_cleaner import PDFCleaner, CleaningConfig

# Create cleaner with custom config
config = CleaningConfig(
    confidence_threshold=0.7,
    preserve_layout=True,
    preserve_images=True,
    faker_locale='en_US'
)

cleaner = PDFCleaner(config)

# Clean a PDF
result = cleaner.clean_pdf(
    input_file=Path("input.pdf"),
    output_file=Path("cleaned.pdf"),
    create_report=True
)

if result.success:
    print(f"✅ Cleaned successfully!")
    print(f"Replacements made: {result.replacements_made}")
    print(f"PII types found: {result.pii_types_found}")
else:
    print(f"❌ Error: {result.error_message}")
```

## Supported PII Types

- **Personal**: Names, email addresses, phone numbers, dates of birth
- **Financial**: Credit card numbers, account numbers, routing numbers
- **Government**: Social Security Numbers, passport numbers, driver's license numbers
- **Technical**: IP addresses, URLs
- **Business**: Employee IDs, customer numbers (via custom patterns)
- **Medical**: Medical record numbers, NPI numbers (via built-in patterns)

## Configuration

### Configuration File

Create `~/.config/pdf-pi-cleaner/config.yaml`:

```yaml
# Detection settings
confidence_threshold: 0.7
pii_types: null  # null means all types

# Processing settings
preserve_layout: true
preserve_images: true
consistent_replacements: true

# Anonymization settings
faker_locale: "en_US"
faker_seed: null

# Custom patterns
custom_patterns:
  employee_id: "\\bEMP-\\d{6}\\b"
  project_code: "\\bPRJ-[A-Z]{3}-\\d{4}\\b"
```

### Environment Variables

```bash
export PDF_PI_CLEANER_CONFIG="/path/to/config.yaml"
```

## Advanced Usage

### Custom PII Patterns

```python
from pdf_pi_cleaner import PDFCleaner, CleaningConfig

# Add custom patterns
custom_patterns = {
    "employee_id": r"\\bEMP-\\d{6}\\b",
    "policy_number": r"\\bPOL\\d{8}\\b"
}

config = CleaningConfig(custom_patterns=custom_patterns)
cleaner = PDFCleaner(config)
```

### Batch Processing with Error Handling

```python
results = cleaner.batch_clean_pdfs(
    input_dir=Path("input_pdfs"),
    output_dir=Path("cleaned_pdfs"),
    pattern="*.pdf",
    create_reports=True
)

for result in results:
    if result.success:
        print(f"✅ {result.output_file.name}: {result.replacements_made} replacements")
    else:
        print(f"❌ {result.output_file.name}: {result.error_message}")
```

### Selective PII Cleaning

```python
from pdf_pi_cleaner.core.detector import PIIType

config = CleaningConfig(
    pii_types={PIIType.EMAIL, PIIType.PHONE, PIIType.SSN},
    confidence_threshold=0.8
)
```

## Architecture

```
pdf-pi-cleaner/
├── src/pdf_pi_cleaner/
│   ├── core/
│   │   ├── extractor.py      # PDF text extraction
│   │   ├── detector.py       # PII detection
│   │   ├── anonymizer.py     # Data anonymization
│   │   ├── layout.py         # Layout analysis
│   │   ├── reconstructor.py  # PDF reconstruction
│   │   └── cleaner.py        # Main orchestrator
│   ├── config/
│   │   ├── settings.py       # Configuration management
│   │   └── patterns.py       # Pattern management
│   ├── utils/
│   │   ├── logging_config.py # Logging utilities
│   │   └── validation.py     # Input validation
│   └── cli.py                # Command-line interface
├── tests/                    # Test suite
├── examples/                 # Usage examples
└── requirements.txt
```

## Security Considerations

- **Complete Reconstruction**: Creates entirely new PDFs to prevent data leakage
- **No Overlays**: Doesn't use text overlays that could be removed
- **Secure Patterns**: Uses carefully crafted regex patterns to avoid false positives
- **Validation**: Comprehensive input validation and error handling
- **Logging**: Secure logging that doesn't expose sensitive data

## Performance

- **Efficient Processing**: Uses PyMuPDF for fast PDF manipulation
- **Memory Optimization**: Processes large PDFs without excessive memory usage
- **Batch Optimization**: Efficient batch processing for multiple files
- **Configurable Limits**: File size limits and processing controls

## Testing

```bash
# Run all tests
pytest

# Run specific test modules
pytest tests/test_detector.py
pytest tests/test_anonymizer.py

# Run with coverage
pytest --cov=src/pdf_pi_cleaner --cov-report=html
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Run the test suite (`pytest`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Changelog

### v1.0.0
- Initial release
- Core PII detection and anonymization
- PDF layout preservation
- CLI and Python API
- Batch processing
- Configuration system
- Comprehensive test suite

## Support

- 📚 **Documentation**: Check the `examples/` directory for usage examples
- 🐛 **Bug Reports**: Open an issue on GitHub
- 💡 **Feature Requests**: Open an issue with the "enhancement" label
- 🤝 **Questions**: Start a discussion on GitHub

## Acknowledgments

- [PyMuPDF](https://github.com/pymupdf/PyMuPDF) for PDF processing
- [ReportLab](https://www.reportlab.com/) for PDF generation
- [Faker](https://faker.readthedocs.io/) for fake data generation
- [Rich](https://github.com/Textualize/rich) for beautiful CLI output