<?php

require_once __DIR__ . '/../vendor/autoload.php';

use PDFPICleaner\PDFCleaner;

/**
 * Example: Custom Pattern Detection
 * 
 * This example demonstrates how to add custom patterns for detecting
 * specific types of personal or sensitive information relevant to
 * your use case or industry.
 */

if ($argc < 3) {
    echo "Usage: php custom_patterns.php <input.pdf> <output.pdf>\n";
    exit(1);
}

$inputPath = $argv[1];
$outputPath = $argv[2];

try {
    echo "Custom Pattern Detection Example\n";
    echo "================================\n\n";
    
    // Initialize the cleaner with basic configuration
    $cleaner = new PDFCleaner([
        'anonymization_level' => 'standard',
        'log_level' => 'info',
        'validation' => true
    ]);
    
    // Add custom patterns for financial documents
    echo "Adding custom patterns for financial data...\n";
    
    // Customer ID patterns
    $cleaner->addPattern(
        'customer_id',
        '/\b(?:Customer ID|Cust ID|CID)[\s#:]*([A-Z]{2}\d{6,8})\b/i'
    );
    
    // Loan account patterns
    $cleaner->addPattern(
        'loan_account',
        '/\b(?:Loan|Account)[\s#:]*(\d{4}-\d{4}-\d{4})\b/i'
    );
    
    // Policy numbers
    $cleaner->addPattern(
        'policy_number',
        '/\b(?:Policy|Pol)[\s#:]*([A-Z]{3}\d{7})\b/i'
    );
    
    // Reference numbers
    $cleaner->addPattern(
        'reference_number',
        '/\b(?:Ref|Reference)[\s#:]*(\d{10,12})\b/i'
    );
    
    // Employee ID patterns
    $cleaner->addPattern(
        'employee_id',
        '/\b(?:Employee ID|EMP|Staff ID)[\s#:]*([A-Z]\d{4,6})\b/i'
    );
    
    // Bank routing patterns (international)
    $cleaner->addPattern(
        'iban',
        '/\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b/'
    );
    
    // Swift codes
    $cleaner->addPattern(
        'swift_code',
        '/\b[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?\b/'
    );
    
    // Medicare numbers (format: 1234-56-7890A)
    $cleaner->addPattern(
        'medicare_number',
        '/\b\d{4}-\d{2}-\d{4}[A-Z]\b/'
    );
    
    // Passport numbers
    $cleaner->addPattern(
        'passport_number',
        '/\b[A-Z]{1,2}\d{6,9}\b/'
    );
    
    // IP addresses (might contain sensitive location info)
    $cleaner->addPattern(
        'ip_address',
        '/\b(?:\d{1,3}\.){3}\d{1,3}\b/'
    );
    
    echo "Custom patterns added successfully.\n\n";
    
    // Show all supported types
    echo "All supported detection types:\n";
    $types = $cleaner->getSupportedTypes();
    foreach ($types as $type) {
        echo "  • " . ucfirst(str_replace('_', ' ', $type)) . "\n";
    }
    echo "\n";
    
    // Process the PDF
    echo "Processing PDF with custom patterns...\n";
    $result = $cleaner->cleanPDF($inputPath, $outputPath);
    
    // Display results
    if ($result['success']) {
        echo "\n✓ PDF cleaning completed successfully!\n\n";
        
        echo "Detection Results:\n";
        echo "------------------\n";
        echo "Total items detected: " . count($result['detections']) . "\n";
        echo "Total anonymizations: " . $result['anonymizations'] . "\n\n";
        
        // Show detection breakdown by type
        if (!empty($result['stats']['detection_types'])) {
            echo "Detections by type:\n";
            foreach ($result['stats']['detection_types'] as $type => $count) {
                $displayName = ucfirst(str_replace('_', ' ', $type));
                echo "  {$displayName}: {$count}\n";
            }
            echo "\n";
        }
        
        // Show processing stats
        echo "Processing Statistics:\n";
        echo "---------------------\n";
        echo "Pages processed: " . $result['stats']['pages_processed'] . "\n";
        echo "Images preserved: " . $result['stats']['images_preserved'] . "\n";
        echo "Processing time: " . number_format($result['stats']['processing_time'], 2) . " seconds\n";
        
        if ($result['backup_file']) {
            echo "Original backup: " . $result['backup_file'] . "\n";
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
    
    // Demonstrate validation
    echo "\nValidating cleaned PDF...\n";
    $validation = $cleaner->validateCleaning($outputPath, []);
    
    echo "Validation Results:\n";
    echo "-------------------\n";
    echo "Is clean: " . ($validation['is_clean'] ? 'Yes' : 'No') . "\n";
    echo "Confidence: " . number_format($validation['confidence'] * 100, 1) . "%\n";
    
    if (!empty($validation['warnings'])) {
        echo "Warnings:\n";
        foreach ($validation['warnings'] as $warning) {
            echo "  ⚠ {$warning}\n";
        }
    }
    
    if (!empty($validation['remaining_pii'])) {
        echo "Remaining PII detected:\n";
        foreach ($validation['remaining_pii'] as $pii) {
            echo "  • {$pii['type']} (confidence: " . 
                 number_format($pii['confidence'] * 100, 1) . "%)\n";
        }
    }
    
    echo "\nCustom pattern detection example completed!\n";
    
} catch (Exception $e) {
    echo "\nError: " . $e->getMessage() . "\n";
    exit(1);
}