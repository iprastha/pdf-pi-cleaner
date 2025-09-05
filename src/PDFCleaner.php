<?php

namespace PDFPICleaner;

class PDFCleaner
{
    private $textExtractor;
    private $personalInfoDetector;
    private $dataAnonymizer;
    private $layoutParser;
    private $imageExtractor;
    private $pdfReconstructor;
    private $config;
    
    public function __construct(array $config = [])
    {
        $this->config = array_merge([
            'temp_dir' => sys_get_temp_dir() . '/pdf-cleaner',
            'preserve_layout' => true,
            'preserve_images' => true,
            'anonymization_level' => 'standard', // standard, aggressive, minimal
            'custom_patterns' => [],
            'excluded_types' => [],
            'log_level' => 'error', // debug, info, warning, error
            'validation' => true,
            'backup_original' => true
        ], $config);
        
        $this->initializeComponents();
    }
    
    /**
     * Main method to clean PDF and remove personal information
     */
    public function cleanPDF(string $inputPath, string $outputPath): array
    {
        $this->validateInput($inputPath, $outputPath);
        
        $result = [
            'success' => false,
            'input_file' => $inputPath,
            'output_file' => $outputPath,
            'backup_file' => null,
            'detections' => [],
            'anonymizations' => [],
            'stats' => [],
            'warnings' => [],
            'errors' => []
        ];
        
        try {
            $this->log('info', "Starting PDF cleaning process for: {$inputPath}");
            
            // Step 1: Create backup if requested
            if ($this->config['backup_original']) {
                $result['backup_file'] = $this->createBackup($inputPath);
            }
            
            // Step 2: Extract text and metadata
            $this->log('debug', 'Extracting text and metadata');
            $extractedData = $this->textExtractor->extractWithPositions($inputPath);
            
            // Step 3: Detect personal information
            $this->log('debug', 'Detecting personal information');
            $detections = $this->personalInfoDetector->detectInPositionedText(
                $extractedData['positioned_text']
            );
            $result['detections'] = $this->sanitizeDetectionsForOutput($detections);
            
            if (empty($detections)) {
                $this->log('info', 'No personal information detected');
                if ($inputPath !== $outputPath) {
                    copy($inputPath, $outputPath);
                }
                $result['success'] = true;
                return $result;
            }
            
            // Step 4: Generate anonymized replacements
            $this->log('debug', 'Generating anonymized replacements');
            $anonymized = $this->dataAnonymizer->anonymize($detections);
            $result['anonymizations'] = count($anonymized);
            
            // Step 5: Parse layout structure
            $this->log('debug', 'Parsing layout structure');
            $layout = $this->layoutParser->parseLayout($extractedData);
            
            // Step 6: Extract and preserve images (if enabled)
            $images = [];
            if ($this->config['preserve_images']) {
                $this->log('debug', 'Extracting images');
                $images = $this->imageExtractor->extractImages($inputPath);
                $images = $this->imageExtractor->validateImages($images);
            }
            
            // Step 7: Reconstruct PDF with anonymized content
            $this->log('debug', 'Reconstructing PDF');
            $reconstructed = $this->pdfReconstructor->reconstruct(
                $layout,
                $anonymized,
                $images,
                $outputPath
            );
            
            if (!$reconstructed) {
                throw new \RuntimeException("Failed to reconstruct PDF");
            }
            
            // Step 8: Validate output
            if ($this->config['validation']) {
                $this->validateOutput($outputPath, $detections);
            }
            
            // Step 9: Generate statistics
            $result['stats'] = $this->generateStats($detections, $layout, $images);
            
            $result['success'] = true;
            $this->log('info', "PDF cleaning completed successfully");
            
        } catch (\Exception $e) {
            $result['errors'][] = $e->getMessage();
            $this->log('error', "PDF cleaning failed: " . $e->getMessage());
        } finally {
            $this->cleanup();
        }
        
        return $result;
    }
    
    /**
     * Validate personal information removal
     */
    public function validateCleaning(string $cleanedPdfPath, array $originalDetections): array
    {
        try {
            // Extract text from cleaned PDF
            $cleanedData = $this->textExtractor->extract($cleanedPdfPath);
            $cleanedText = $cleanedData['text'];
            
            $validationResults = [
                'is_clean' => true,
                'remaining_pii' => [],
                'confidence' => 1.0,
                'warnings' => []
            ];
            
            // Check if any original PII still exists
            foreach ($originalDetections as $detection) {
                $originalText = $detection['text'];
                
                if (strpos($cleanedText, $originalText) !== false) {
                    $validationResults['is_clean'] = false;
                    $validationResults['remaining_pii'][] = [
                        'type' => $detection['type'],
                        'text' => $originalText,
                        'confidence' => $detection['confidence'] ?? 0.8
                    ];
                }
            }
            
            // Run detection on cleaned text to find any missed PII
            $cleanedDetections = $this->personalInfoDetector->detectAll($cleanedText);
            
            if (!empty($cleanedDetections)) {
                $validationResults['warnings'][] = 'New PII patterns detected in cleaned document';
                $validationResults['confidence'] *= 0.8;
            }
            
            $validationResults['confidence'] = max(0, min(1, $validationResults['confidence']));
            
            return $validationResults;
            
        } catch (\Exception $e) {
            return [
                'is_clean' => false,
                'remaining_pii' => [],
                'confidence' => 0.0,
                'warnings' => [],
                'error' => $e->getMessage()
            ];
        }
    }
    
    /**
     * Add custom detection pattern
     */
    public function addPattern(string $name, string $pattern): void
    {
        $this->personalInfoDetector->addPattern($name, $pattern);
        $this->config['custom_patterns'][$name] = $pattern;
    }
    
    /**
     * Remove detection pattern
     */
    public function removePattern(string $name): void
    {
        $this->personalInfoDetector->removePattern($name);
        unset($this->config['custom_patterns'][$name]);
    }
    
    /**
     * Get supported detection types
     */
    public function getSupportedTypes(): array
    {
        return $this->personalInfoDetector->getSupportedTypes();
    }
    
    /**
     * Configure anonymization level
     */
    public function setAnonymizationLevel(string $level): void
    {
        $validLevels = ['minimal', 'standard', 'aggressive'];
        
        if (!in_array($level, $validLevels)) {
            throw new \InvalidArgumentException("Invalid anonymization level: {$level}");
        }
        
        $this->config['anonymization_level'] = $level;
        $this->adjustPatternsForLevel($level);
    }
    
    /**
     * Initialize all components
     */
    private function initializeComponents(): void
    {
        $this->textExtractor = new TextExtractor();
        $this->personalInfoDetector = new PersonalInfoDetector();
        $this->dataAnonymizer = new DataAnonymizer();
        $this->layoutParser = new LayoutParser();
        $this->imageExtractor = new ImageExtractor($this->config['temp_dir']);
        $this->pdfReconstructor = new PDFReconstructor();
        
        // Apply custom patterns
        foreach ($this->config['custom_patterns'] as $name => $pattern) {
            $this->personalInfoDetector->addPattern($name, $pattern);
        }
        
        // Remove excluded types
        foreach ($this->config['excluded_types'] as $type) {
            $this->personalInfoDetector->removePattern($type);
        }
        
        $this->adjustPatternsForLevel($this->config['anonymization_level']);
    }
    
    /**
     * Adjust detection patterns based on anonymization level
     */
    private function adjustPatternsForLevel(string $level): void
    {
        switch ($level) {
            case 'minimal':
                // Only detect high-confidence patterns
                $this->personalInfoDetector->removePattern('name'); // Names are often false positives
                break;
                
            case 'aggressive':
                // Add more aggressive patterns
                $this->personalInfoDetector->addPattern(
                    'potential_id',
                    '/\b[A-Z]{2}\d{6,8}\b/' // State ID-like patterns
                );
                $this->personalInfoDetector->addPattern(
                    'numeric_sequence',
                    '/\b\d{6,12}\b/' // Long numeric sequences
                );
                break;
                
            case 'standard':
            default:
                // Use default patterns
                break;
        }
    }
    
    /**
     * Validate input parameters
     */
    private function validateInput(string $inputPath, string $outputPath): void
    {
        if (!file_exists($inputPath)) {
            throw new \InvalidArgumentException("Input PDF file not found: {$inputPath}");
        }
        
        if (!is_readable($inputPath)) {
            throw new \InvalidArgumentException("Input PDF file is not readable: {$inputPath}");
        }
        
        $outputDir = dirname($outputPath);
        if (!is_dir($outputDir)) {
            if (!mkdir($outputDir, 0755, true)) {
                throw new \InvalidArgumentException("Cannot create output directory: {$outputDir}");
            }
        }
        
        if (!is_writable($outputDir)) {
            throw new \InvalidArgumentException("Output directory is not writable: {$outputDir}");
        }
        
        // Check file extension
        $inputExt = strtolower(pathinfo($inputPath, PATHINFO_EXTENSION));
        if ($inputExt !== 'pdf') {
            throw new \InvalidArgumentException("Input file must be a PDF: {$inputPath}");
        }
    }
    
    /**
     * Create backup of original file
     */
    private function createBackup(string $inputPath): string
    {
        $backupPath = $inputPath . '.backup.' . date('Y-m-d_H-i-s');
        
        if (!copy($inputPath, $backupPath)) {
            throw new \RuntimeException("Failed to create backup: {$backupPath}");
        }
        
        return $backupPath;
    }
    
    /**
     * Validate output PDF
     */
    private function validateOutput(string $outputPath, array $originalDetections): void
    {
        if (!file_exists($outputPath)) {
            throw new \RuntimeException("Output PDF was not created: {$outputPath}");
        }
        
        if (filesize($outputPath) === 0) {
            throw new \RuntimeException("Output PDF is empty: {$outputPath}");
        }
        
        // Perform PII validation
        $validation = $this->validateCleaning($outputPath, $originalDetections);
        
        if (!$validation['is_clean']) {
            $remainingCount = count($validation['remaining_pii']);
            throw new \RuntimeException("Validation failed: {$remainingCount} PII items still present in output");
        }
    }
    
    /**
     * Generate processing statistics
     */
    private function generateStats(array $detections, array $layout, array $images): array
    {
        $typeCount = [];
        foreach ($detections as $detection) {
            $type = $detection['type'];
            $typeCount[$type] = ($typeCount[$type] ?? 0) + 1;
        }
        
        return [
            'total_detections' => count($detections),
            'detection_types' => $typeCount,
            'pages_processed' => count($layout['pages']),
            'images_preserved' => count($images),
            'processing_time' => microtime(true) - ($_SERVER['REQUEST_TIME_FLOAT'] ?? microtime(true))
        ];
    }
    
    /**
     * Sanitize detections for safe output (remove actual PII from logs)
     */
    private function sanitizeDetectionsForOutput(array $detections): array
    {
        $sanitized = [];
        
        foreach ($detections as $detection) {
            $sanitized[] = [
                'type' => $detection['type'],
                'page' => $detection['page'],
                'confidence' => $detection['confidence'] ?? 0.8,
                'text_length' => strlen($detection['text']),
                'position' => $detection['position'] ?? 0
                // Note: we don't include actual 'text' to prevent PII leakage in logs
            ];
        }
        
        return $sanitized;
    }
    
    /**
     * Clean up temporary files and resources
     */
    private function cleanup(): void
    {
        $this->imageExtractor->cleanup();
        $this->pdfReconstructor->cleanup();
    }
    
    /**
     * Log messages based on configured level
     */
    private function log(string $level, string $message): void
    {
        $levels = ['debug' => 0, 'info' => 1, 'warning' => 2, 'error' => 3];
        $currentLevel = $levels[$this->config['log_level']] ?? 3;
        $messageLevel = $levels[$level] ?? 0;
        
        if ($messageLevel >= $currentLevel) {
            $timestamp = date('Y-m-d H:i:s');
            error_log("[{$timestamp}] [{$level}] {$message}");
        }
    }
    
    /**
     * Get configuration
     */
    public function getConfig(): array
    {
        return $this->config;
    }
    
    /**
     * Update configuration
     */
    public function updateConfig(array $config): void
    {
        $this->config = array_merge($this->config, $config);
        
        // Re-initialize components if needed
        if (isset($config['custom_patterns']) || isset($config['excluded_types']) || isset($config['anonymization_level'])) {
            $this->initializeComponents();
        }
    }
}