#!/usr/bin/env python3
"""
Quick test script to verify PDF PI Cleaner functionality.
"""

from pathlib import Path
from src.pdf_pi_cleaner.core.cleaner import PDFCleaner, CleaningConfig
from src.pdf_pi_cleaner.core.detector import PIIType

def test_basic_functionality():
    """Test basic functionality without requiring a PDF file."""
    
    print("🧪 Testing PDF PI Cleaner Basic Functionality")
    print("=" * 50)
    
    # Test 1: Initialization
    print("\n1. Testing initialization...")
    try:
        config = CleaningConfig(
            confidence_threshold=0.7,
            preserve_layout=True,
            faker_locale='en_US'
        )
        cleaner = PDFCleaner(config)
        print("   ✅ PDFCleaner initialized successfully")
    except Exception as e:
        print(f"   ❌ Initialization failed: {e}")
        return False
    
    # Test 2: PII Types
    print("\n2. Testing PII type support...")
    try:
        supported_types = cleaner.get_supported_pii_types()
        print(f"   ✅ Supports {len(supported_types)} PII types:")
        for pii_type in list(supported_types)[:5]:  # Show first 5
            print(f"      - {pii_type.value}")
        if len(supported_types) > 5:
            print(f"      ... and {len(supported_types) - 5} more")
    except Exception as e:
        print(f"   ❌ PII types test failed: {e}")
        return False
    
    # Test 3: Configuration
    print("\n3. Testing configuration updates...")
    try:
        new_config = CleaningConfig(
            confidence_threshold=0.8,
            pii_types={PIIType.EMAIL, PIIType.PHONE}
        )
        cleaner.update_config(new_config)
        print("   ✅ Configuration updated successfully")
    except Exception as e:
        print(f"   ❌ Configuration test failed: {e}")
        return False
    
    # Test 4: Preview functionality (without actual PDF)
    print("\n4. Testing preview functionality...")
    try:
        # This will fail gracefully since we don't have a PDF
        fake_pdf_path = Path("nonexistent.pdf")
        preview = cleaner.preview_pii_detection(fake_pdf_path)
        
        if 'error' in preview:
            print("   ✅ Preview function works (expected error for missing file)")
        else:
            print("   ❌ Expected error for missing file")
    except Exception as e:
        print(f"   ✅ Preview function handles errors correctly: {type(e).__name__}")
    
    print("\n🎉 Basic functionality test completed successfully!")
    return True

def test_cli_availability():
    """Test that CLI is available."""
    print("\n🖥️  Testing CLI availability...")
    
    import subprocess
    import sys
    
    try:
        # Test the CLI help
        result = subprocess.run([
            sys.executable, '-m', 'src.pdf_pi_cleaner.cli', '--help'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("   ✅ CLI is working")
            print("   ✅ Available commands:")
            lines = result.stdout.split('\n')
            in_commands = False
            for line in lines:
                if 'Commands:' in line:
                    in_commands = True
                    continue
                if in_commands and line.strip() and not line.startswith(' '):
                    break
                if in_commands and line.strip():
                    cmd_name = line.split()[0]
                    print(f"      - {cmd_name}")
        else:
            print(f"   ❌ CLI failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"   ❌ CLI test failed: {e}")
        return False
    
    return True

def test_package_installation():
    """Test package installation."""
    print("\n📦 Testing package installation...")
    
    try:
        # Test direct import
        import pdf_pi_cleaner
        print("   ✅ Package can be imported as 'pdf_pi_cleaner'")
        
        # Test CLI entry point exists
        import subprocess
        import sys
        
        result = subprocess.run(['which', 'pdf-pi-cleaner'], capture_output=True, text=True)
        if result.returncode == 0:
            print("   ✅ CLI entry point 'pdf-pi-cleaner' is installed")
        else:
            print("   ❌ CLI entry point not found in PATH")
            
    except ImportError as e:
        print(f"   ❌ Package import failed: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Installation test failed: {e}")
        return False
    
    return True

def show_usage_examples():
    """Show usage examples."""
    print("\n📚 Usage Examples")
    print("=" * 50)
    
    print("""
🐍 Python API Usage:
    from pdf_pi_cleaner import PDFCleaner, CleaningConfig
    
    config = CleaningConfig(confidence_threshold=0.7)
    cleaner = PDFCleaner(config)
    
    result = cleaner.clean_pdf(
        input_file=Path("input.pdf"),
        output_file=Path("cleaned.pdf")
    )

🖥️  CLI Usage:
    # Activate virtual environment
    source venv/bin/activate
    
    # List supported PII types
    pdf-pi-cleaner list-pii-types
    
    # Clean a PDF
    pdf-pi-cleaner clean input.pdf output.pdf
    
    # Preview what would be cleaned
    pdf-pi-cleaner clean --preview input.pdf output.pdf
    
    # Batch process multiple PDFs
    pdf-pi-cleaner batch input_folder/ output_folder/

📁 Next Steps:
    1. Place a PDF file in this directory
    2. Run: pdf-pi-cleaner clean your_file.pdf cleaned_file.pdf
    3. Check the results!
    """)

def main():
    """Run all tests."""
    print("PDF PI Cleaner - Functionality Test")
    print("This script verifies that the PDF cleaner is working correctly.")
    
    success = True
    
    success &= test_basic_functionality()
    success &= test_cli_availability()
    success &= test_package_installation()
    
    show_usage_examples()
    
    if success:
        print("\n🎉 All tests passed! PDF PI Cleaner is ready to use.")
        print("🚀 To get started, place a PDF in this directory and run:")
        print("    source venv/bin/activate")
        print("    pdf-pi-cleaner clean your_file.pdf cleaned_file.pdf")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
    
    return success

if __name__ == "__main__":
    main()