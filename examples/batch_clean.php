<?php

require_once __DIR__ . '/../vendor/autoload.php';

use PDFPICleaner\PDFCleaner;

/**
 * Example: Batch PDF Cleaning
 * 
 * This example demonstrates how to clean multiple PDF files in a directory
 * for bulk processing of documents containing financial data.
 */

if ($argc < 3) {
    echo "Usage: php batch_clean.php <input_directory> <output_directory> [options]\n";
    echo "\nOptions:\n";
    echo "  --level=<minimal|standard|aggressive>  Set anonymization level (default: standard)\n";
    echo "  --pattern=<pattern>                    File pattern to match (default: *.pdf)\n";
    echo "  --recursive                            Process subdirectories recursively\n";
    echo "  --continue-on-error                    Continue processing if a file fails\n";
    echo "  --verbose                              Enable verbose logging\n";
    echo "\nExample:\n";
    echo "  php batch_clean.php ./input ./output --level=aggressive --recursive --verbose\n";
    exit(1);
}

$inputDir = rtrim($argv[1], '/');
$outputDir = rtrim($argv[2], '/');

// Parse options
$level = 'standard';
$pattern = '*.pdf';
$recursive = false;
$continueOnError = false;
$verbose = false;

for ($i = 3; $i < $argc; $i++) {
    $arg = $argv[$i];
    
    if (strpos($arg, '--level=') === 0) {
        $level = substr($arg, 8);
    } elseif (strpos($arg, '--pattern=') === 0) {
        $pattern = substr($arg, 10);
    } elseif ($arg === '--recursive') {
        $recursive = true;
    } elseif ($arg === '--continue-on-error') {
        $continueOnError = true;
    } elseif ($arg === '--verbose') {
        $verbose = true;
    }
}

// Validate directories
if (!is_dir($inputDir)) {
    echo "Error: Input directory does not exist: {$inputDir}\n";
    exit(1);
}

if (!is_dir($outputDir)) {
    if (!mkdir($outputDir, 0755, true)) {
        echo "Error: Cannot create output directory: {$outputDir}\n";
        exit(1);
    }
}

// Configure the PDF cleaner
$config = [
    'anonymization_level' => $level,
    'preserve_images' => true,
    'backup_original' => false, // Don't create backups for batch processing
    'log_level' => $verbose ? 'info' : 'error',
    'validation' => true
];

/**
 * Find PDF files in directory
 */
function findPdfFiles($directory, $pattern, $recursive) {
    $files = [];
    
    if ($recursive) {
        $iterator = new RecursiveIteratorIterator(
            new RecursiveDirectoryIterator($directory, RecursiveDirectoryIterator::SKIP_DOTS),
            RecursiveIteratorIterator::SELF_FIRST
        );
    } else {
        $iterator = new DirectoryIterator($directory);
    }
    
    foreach ($iterator as $file) {
        if ($file->isFile()) {
            $filename = $file->getFilename();
            if (fnmatch($pattern, $filename)) {
                $files[] = $file->getPathname();
            }
        }
    }
    
    return $files;
}

/**
 * Create output path maintaining directory structure
 */
function createOutputPath($inputFile, $inputDir, $outputDir) {
    $relativePath = str_replace($inputDir, '', $inputFile);
    $outputPath = $outputDir . $relativePath;
    
    // Ensure output directory exists
    $outputFileDir = dirname($outputPath);
    if (!is_dir($outputFileDir)) {
        mkdir($outputFileDir, 0755, true);
    }
    
    return $outputPath;
}

try {
    echo "Batch PDF Personal Information Cleaner\n";
    echo "======================================\n\n";
    
    echo "Input directory: {$inputDir}\n";
    echo "Output directory: {$outputDir}\n";
    echo "File pattern: {$pattern}\n";
    echo "Recursive: " . ($recursive ? 'Yes' : 'No') . "\n";
    echo "Anonymization level: {$level}\n";
    echo "Continue on error: " . ($continueOnError ? 'Yes' : 'No') . "\n\n";
    
    // Find PDF files
    echo "Searching for PDF files...\n";
    $pdfFiles = findPdfFiles($inputDir, $pattern, $recursive);
    
    if (empty($pdfFiles)) {
        echo "No PDF files found matching pattern: {$pattern}\n";
        exit(0);
    }
    
    echo "Found " . count($pdfFiles) . " PDF file(s) to process.\n\n";
    
    // Initialize the cleaner
    $cleaner = new PDFCleaner($config);
    
    // Process each file
    $results = [
        'total' => count($pdfFiles),
        'success' => 0,
        'failed' => 0,
        'total_detections' => 0,
        'total_anonymizations' => 0,
        'failed_files' => []
    ];
    
    $startTime = microtime(true);
    
    foreach ($pdfFiles as $index => $inputFile) {
        $fileNum = $index + 1;
        $filename = basename($inputFile);
        
        echo "[{$fileNum}/{$results['total']}] Processing: {$filename}";
        
        try {
            $outputFile = createOutputPath($inputFile, $inputDir, $outputDir);
            
            $result = $cleaner->cleanPDF($inputFile, $outputFile);
            
            if ($result['success']) {
                $detections = count($result['detections']);
                $anonymizations = $result['anonymizations'];
                
                echo " ✓ ({$detections} detections, {$anonymizations} anonymizations)\n";
                
                $results['success']++;
                $results['total_detections'] += $detections;
                $results['total_anonymizations'] += $anonymizations;
                
            } else {
                echo " ✗ FAILED\n";
                $results['failed']++;
                $results['failed_files'][] = [
                    'file' => $filename,
                    'errors' => $result['errors']
                ];
                
                if (!$continueOnError) {
                    throw new Exception("Processing failed for: {$filename}");
                }
            }
            
        } catch (Exception $e) {
            echo " ✗ ERROR: " . $e->getMessage() . "\n";
            $results['failed']++;
            $results['failed_files'][] = [
                'file' => $filename,
                'errors' => [$e->getMessage()]
            ];
            
            if (!$continueOnError) {
                throw $e;
            }
        }
        
        // Progress indicator
        if ($verbose && ($fileNum % 10 === 0 || $fileNum === $results['total'])) {
            $progress = ($fileNum / $results['total']) * 100;
            echo "Progress: " . number_format($progress, 1) . "%\n";
        }
    }
    
    $totalTime = microtime(true) - $startTime;
    
    // Final results
    echo "\nBatch Processing Complete\n";
    echo "========================\n";
    echo "Total files: {$results['total']}\n";
    echo "Successfully processed: {$results['success']}\n";
    echo "Failed: {$results['failed']}\n";
    echo "Total detections: {$results['total_detections']}\n";
    echo "Total anonymizations: {$results['total_anonymizations']}\n";
    echo "Processing time: " . number_format($totalTime, 2) . " seconds\n";
    
    if ($results['total'] > 0) {
        $avgTime = $totalTime / $results['total'];
        echo "Average time per file: " . number_format($avgTime, 2) . " seconds\n";
    }
    
    // Show failed files
    if (!empty($results['failed_files'])) {
        echo "\nFailed Files:\n";
        echo "-------------\n";
        foreach ($results['failed_files'] as $failure) {
            echo "• {$failure['file']}\n";
            foreach ($failure['errors'] as $error) {
                echo "  - {$error}\n";
            }
        }
    }
    
    // Exit with appropriate code
    exit($results['failed'] > 0 ? 1 : 0);
    
} catch (Exception $e) {
    echo "\nBatch processing failed: " . $e->getMessage() . "\n";
    exit(1);
}