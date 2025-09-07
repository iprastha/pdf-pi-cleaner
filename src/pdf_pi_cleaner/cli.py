"""Command-line interface for PDF PI Cleaner."""

import click
import sys
import time
from pathlib import Path
from typing import Optional, List, Set
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, TaskID
from rich.panel import Panel
from rich import print as rprint

from .core.cleaner import PDFCleaner, CleaningConfig, CleaningResult
from .core.detector import PIIType
from .utils.logging_config import setup_logging
from .utils.validation import validate_file_path, validate_directory_path, check_file_size


console = Console()


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--log-file', type=click.Path(), help='Log to file')
@click.option('--json-logs', is_flag=True, help='Use JSON log format')
@click.pass_context
def cli(ctx, verbose: bool, log_file: Optional[str], json_logs: bool):
    """PDF Personal Information Cleaner - Anonymize PDFs for AI training."""
    ctx.ensure_object(dict)
    
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    log_file_path = Path(log_file) if log_file else None
    
    setup_logging(
        level=log_level,
        log_file=log_file_path,
        use_rich=not json_logs,
        json_format=json_logs
    )
    
    ctx.obj['verbose'] = verbose


@cli.command()
@click.argument('input_file', type=click.Path(exists=True, path_type=Path))
@click.argument('output_file', type=click.Path(path_type=Path))
@click.option('--confidence', '-c', type=float, default=0.6, 
              help='Confidence threshold for PII detection (0.0-1.0)')
@click.option('--no-layout', is_flag=True, help='Disable layout preservation')
@click.option('--no-images', is_flag=True, help='Remove images from output')
@click.option('--inconsistent', is_flag=True, help='Use inconsistent replacements')
@click.option('--locale', default='en_US', help='Faker locale for generated data')
@click.option('--seed', type=int, help='Random seed for reproducible results')
@click.option('--report', is_flag=True, help='Generate anonymization report')
@click.option('--preview', is_flag=True, help='Preview PII detection without cleaning')
@click.option('--pii-types', multiple=True, 
              type=click.Choice([t.value for t in PIIType], case_sensitive=False),
              help='Specific PII types to detect (can be used multiple times)')
@click.pass_context
def clean(ctx, input_file: Path, output_file: Path, confidence: float,
         no_layout: bool, no_images: bool, inconsistent: bool,
         locale: str, seed: Optional[int], report: bool, preview: bool,
         pii_types: List[str]):
    """Clean a single PDF file by anonymizing personal information."""
    
    try:
        # Validate inputs
        validate_file_path(input_file, must_exist=True, allowed_extensions=['.pdf'])
        
        # Create configuration
        config = CleaningConfig(
            confidence_threshold=confidence,
            preserve_layout=not no_layout,
            preserve_images=not no_images,
            consistent_replacements=not inconsistent,
            faker_locale=locale,
            faker_seed=seed,
            pii_types=set(PIIType(t) for t in pii_types) if pii_types else None
        )
        
        # Initialize cleaner
        cleaner = PDFCleaner(config)
        
        # Preview mode
        if preview:
            console.print("\n[bold blue]Previewing PII Detection[/bold blue]")
            
            with console.status("Analyzing PDF for personal information..."):
                preview_result = cleaner.preview_pii_detection(input_file)
            
            if 'error' in preview_result:
                console.print(f"[bold red]Error:[/bold red] {preview_result['error']}")
                sys.exit(1)
            
            _display_preview_results(preview_result)
            return
        
        # Clean PDF
        console.print(f"\n[bold blue]Cleaning PDF:[/bold blue] {input_file.name}")
        
        with console.status("Processing PDF..."):
            result = cleaner.clean_pdf(input_file, output_file, create_report=report)
        
        _display_cleaning_results(result)
        
        if not result.success:
            sys.exit(1)
            
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        if ctx.obj.get('verbose'):
            console.print_exception()
        sys.exit(1)


@cli.command()
@click.argument('input_dir', type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument('output_dir', type=click.Path(path_type=Path))
@click.option('--pattern', default='*.pdf', help='File pattern to match')
@click.option('--confidence', '-c', type=float, default=0.6,
              help='Confidence threshold for PII detection')
@click.option('--max-files', type=int, help='Maximum number of files to process')
@click.option('--report', is_flag=True, help='Generate reports for each file')
@click.option('--continue-on-error', is_flag=True, help='Continue processing on errors')
@click.pass_context
def batch(ctx, input_dir: Path, output_dir: Path, pattern: str, 
         confidence: float, max_files: Optional[int], report: bool,
         continue_on_error: bool):
    """Clean multiple PDF files in a directory."""
    
    try:
        # Validate directories
        validate_directory_path(input_dir, must_exist=True)
        validate_directory_path(output_dir, must_exist=False, create_if_missing=True)
        
        # Find PDF files
        pdf_files = list(input_dir.glob(pattern))
        if max_files:
            pdf_files = pdf_files[:max_files]
        
        if not pdf_files:
            console.print(f"[yellow]No PDF files found matching pattern '{pattern}' in {input_dir}[/yellow]")
            return
        
        console.print(f"\n[bold blue]Batch Processing:[/bold blue] {len(pdf_files)} files")
        
        # Create configuration
        config = CleaningConfig(confidence_threshold=confidence)
        cleaner = PDFCleaner(config)
        
        # Process files with progress bar
        results = []
        with Progress() as progress:
            task = progress.add_task("Processing PDFs...", total=len(pdf_files))
            
            for pdf_file in pdf_files:
                try:
                    output_file = output_dir / f"cleaned_{pdf_file.name}"
                    
                    progress.update(task, description=f"Processing {pdf_file.name}")
                    result = cleaner.clean_pdf(pdf_file, output_file, create_report=report)
                    results.append(result)
                    
                    if not result.success and not continue_on_error:
                        console.print(f"[red]Failed to process {pdf_file.name}: {result.error_message}[/red]")
                        break
                        
                except Exception as e:
                    if not continue_on_error:
                        raise
                    console.print(f"[red]Error processing {pdf_file.name}: {e}[/red]")
                
                progress.advance(task)
        
        # Display batch results
        _display_batch_results(results)
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        if ctx.obj.get('verbose'):
            console.print_exception()
        sys.exit(1)


@cli.command()
@click.argument('input_file', type=click.Path(exists=True, path_type=Path))
@click.option('--confidence', '-c', type=float, default=0.6,
              help='Confidence threshold for PII detection')
def analyze(input_file: Path, confidence: float):
    """Analyze a PDF file for personal information without cleaning."""
    
    try:
        validate_file_path(input_file, must_exist=True, allowed_extensions=['.pdf'])
        
        config = CleaningConfig(confidence_threshold=confidence)
        cleaner = PDFCleaner(config)
        
        console.print(f"\n[bold blue]Analyzing PDF:[/bold blue] {input_file.name}")
        
        with console.status("Detecting personal information..."):
            preview_result = cleaner.preview_pii_detection(input_file)
        
        if 'error' in preview_result:
            console.print(f"[bold red]Error:[/bold red] {preview_result['error']}")
            sys.exit(1)
        
        _display_detailed_analysis(preview_result)
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)


@cli.command()
def list_pii_types():
    """List all supported PII types."""
    
    console.print("\n[bold blue]Supported PII Types:[/bold blue]")
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Type", style="cyan")
    table.add_column("Description", style="white")
    
    pii_descriptions = {
        PIIType.NAME: "Personal names",
        PIIType.EMAIL: "Email addresses",
        PIIType.PHONE: "Phone numbers",
        PIIType.SSN: "Social Security Numbers",
        PIIType.ADDRESS: "Street addresses",
        PIIType.CREDIT_CARD: "Credit card numbers",
        PIIType.DATE_OF_BIRTH: "Dates of birth",
        PIIType.ACCOUNT_NUMBER: "Account numbers",
        PIIType.ROUTING_NUMBER: "Bank routing numbers",
        PIIType.IP_ADDRESS: "IP addresses",
        PIIType.URL: "URLs",
        PIIType.LICENSE_PLATE: "License plate numbers",
        PIIType.PASSPORT: "Passport numbers",
        PIIType.DRIVER_LICENSE: "Driver's license numbers"
    }
    
    for pii_type in PIIType:
        description = pii_descriptions.get(pii_type, "")
        table.add_row(pii_type.value, description)
    
    console.print(table)


def _display_preview_results(preview: dict):
    """Display PII detection preview results."""
    
    if preview['total_matches'] == 0:
        console.print("\n[green]✓ No personal information detected[/green]")
        return
    
    # Summary panel
    summary_text = f"""
    [bold]File:[/bold] {Path(preview['file_path']).name}
    [bold]Pages:[/bold] {preview['page_count']}
    [bold]Total matches:[/bold] {preview['total_matches']}
    [bold]High confidence:[/bold] {preview['high_confidence_matches']}
    [bold]Threshold:[/bold] {preview['confidence_threshold']}
    """
    
    console.print(Panel(summary_text.strip(), title="Detection Summary", border_style="blue"))
    
    # PII types found
    if preview['pii_types_found']:
        console.print("\n[bold yellow]PII Types Found:[/bold yellow]")
        for pii_type in preview['pii_types_found']:
            count = preview['pii_counts'].get(pii_type, 0)
            console.print(f"  • {pii_type}: {count} matches")
    
    # Sample matches
    if preview['sample_matches']:
        console.print("\n[bold yellow]Sample Matches:[/bold yellow]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Type", style="cyan")
        table.add_column("Text", style="white")
        table.add_column("Confidence", style="green")
        table.add_column("Page", style="blue")
        
        for match in preview['sample_matches']:
            table.add_row(
                match['type'],
                match['text'],
                str(match['confidence']),
                str(match['page'])
            )
        
        console.print(table)


def _display_cleaning_results(result: CleaningResult):
    """Display PDF cleaning results."""
    
    if result.success:
        console.print(f"\n[bold green]✓ PDF cleaned successfully[/bold green]")
        
        summary_text = f"""
        [bold]Output file:[/bold] {result.output_file.name}
        [bold]Replacements made:[/bold] {result.replacements_made}
        [bold]PII types found:[/bold] {len(result.pii_types_found)}
        [bold]Processing time:[/bold] {result.processing_time:.2f} seconds
        """
        
        if result.report_file:
            summary_text += f"\n[bold]Report file:[/bold] {result.report_file.name}"
        
        console.print(Panel(summary_text.strip(), title="Cleaning Results", border_style="green"))
        
        if result.pii_types_found:
            console.print(f"\n[bold]PII types anonymized:[/bold] {', '.join(t.value for t in result.pii_types_found)}")
    
    else:
        console.print(f"\n[bold red]✗ PDF cleaning failed[/bold red]")
        console.print(f"[red]Error: {result.error_message}[/red]")


def _display_batch_results(results: List[CleaningResult]):
    """Display batch processing results."""
    
    successful = [r for r in results if r.success]
    failed = [r for r in results if not r.success]
    
    total_replacements = sum(r.replacements_made for r in successful)
    avg_time = sum(r.processing_time for r in results) / len(results) if results else 0
    
    summary_text = f"""
    [bold]Total files:[/bold] {len(results)}
    [bold]Successful:[/bold] {len(successful)}
    [bold]Failed:[/bold] {len(failed)}
    [bold]Total replacements:[/bold] {total_replacements}
    [bold]Average time:[/bold] {avg_time:.2f} seconds
    """
    
    color = "green" if not failed else "yellow"
    console.print(Panel(summary_text.strip(), title="Batch Results", border_style=color))
    
    if failed:
        console.print("\n[bold red]Failed files:[/bold red]")
        for result in failed:
            console.print(f"  • {result.output_file.name}: {result.error_message}")


def _display_detailed_analysis(preview: dict):
    """Display detailed analysis results."""
    
    _display_preview_results(preview)
    
    if preview['total_matches'] > 0:
        console.print(f"\n[bold blue]Recommendation:[/bold blue]")
        
        if preview['high_confidence_matches'] > 0:
            console.print("  This PDF contains personal information that should be anonymized.")
            console.print(f"  Run: [cyan]pdf-pi-cleaner clean \"{preview['file_path']}\" output.pdf[/cyan]")
        else:
            console.print("  Low confidence matches found. Consider adjusting the confidence threshold.")
            console.print(f"  Try: [cyan]pdf-pi-cleaner clean --confidence 0.4 \"{preview['file_path']}\" output.pdf[/cyan]")


if __name__ == '__main__':
    cli()