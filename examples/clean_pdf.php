<?php

require_once __DIR__ . '/../vendor/autoload.php';

use PDFPICleaner\PDFCleaner;

/**
 * Example: Basic PDF Cleaning
 * 
 * This example demonstrates how to use the PDF PI Cleaner to remove
 * personal information from a PDF document.
 */

// Check command line arguments
if ($argc < 3) {
    echo "Usage: php clean_pdf.php <input.pdf> <output.pdf> [options]\n";
    echo "\nOptions:\n";
    echo "  --level=<minimal|standard|aggressive>  Set anonymization level (default: standard)\n";
    echo "  --no-images                           Don't preserve images\n";
    echo "  --no-backup                           Don't create backup of original\n";
    echo "  --verbose                             Enable verbose logging\n";
    echo "\nExample:\n";
    echo "  php clean_pdf.php document.pdf cleaned_document.pdf --level=aggressive --verbose\n";
    exit(1);
}

$inputPath = $argv[1];
$outputPath = $argv[2];

// Parse options
$options = [];
$level = 'standard';
$preserveImages = true;
$createBackup = true;
$verbose = false;

for ($i = 3; $i < $argc; $i++) {
    $arg = $argv[$i];
    
    if (strpos($arg, '--level=') === 0) {
        $level = substr($arg, 8);
    } elseif ($arg === '--no-images') {
        $preserveImages = false;
    } elseif ($arg === '--no-backup') {
        $createBackup = false;
    } elseif ($arg === '--verbose') {
        $verbose = true;
    }
}

// Configure the PDF cleaner
$config = [
    'anonymization_level' => $level,
    'preserve_images' => $preserveImages,
    'backup_original' => $createBackup,
    'log_level' => $verbose ? 'debug' : 'error',
    'validation' => true
];

try {
    echo "PDF Personal Information Cleaner\n";
    echo "================================\n\n";
    
    echo "Input file: {$inputPath}\n";
    echo "Output file: {$outputPath}\n";
    echo "Anonymization level: {$level}\n";
    echo "Preserve images: " . ($preserveImages ? 'Yes' : 'No') . "\n";
    echo "Create backup: " . ($createBackup ? 'Yes' : 'No') . "\n\n";
    
    // Initialize the cleaner
    $cleaner = new PDFCleaner($config);
    
    echo "Processing PDF...\n";
    $startTime = microtime(true);
    
    // Clean the PDF
    $result = $cleaner->cleanPDF($inputPath, $outputPath);
    
    $processingTime = microtime(true) - $startTime;
    
    // Display results
    if ($result['success']) {
        echo "\n✓ PDF cleaning completed successfully!\n\n";
        
        echo "Results:\n";
        echo "--------\n";
        echo "Personal information detected: " . count($result['detections']) . " items\n";
        echo "Anonymizations made: " . $result['anonymizations'] . "\n";
        echo "Pages processed: " . $result['stats']['pages_processed'] . "\n";
        
        if ($preserveImages) {
            echo "Images preserved: " . $result['stats']['images_preserved'] . "\n";
        }
        
        echo "Processing time: " . number_format($processingTime, 2) . " seconds\n";
        
        if ($createBackup && $result['backup_file']) {
            echo "Backup created: " . $result['backup_file'] . "\n";
        }
        
        // Show detection breakdown
        if (!empty($result['stats']['detection_types'])) {
            echo "\nDetections by type:\n";
            foreach ($result['stats']['detection_types'] as $type => $count) {
                echo "  " . ucfirst(str_replace('_', ' ', $type)) . ": {$count}\n";
            }
        }
        
        // Show warnings if any
        if (!empty($result['warnings'])) {
            echo "\nWarnings:\n";
            foreach ($result['warnings'] as $warning) {
                echo "  ⚠ {$warning}\n";
            }
        }
        
    } else {
        echo "\n✗ PDF cleaning failed!\n\n";
        
        if (!empty($result['errors'])) {
            echo "Errors:\n";
            foreach ($result['errors'] as $error) {
                echo "  • {$error}\n";
            }
        }
        
        exit(1);
    }
    
} catch (Exception $e) {
    echo "\n✗ Error: " . $e->getMessage() . "\n";
    exit(1);
}