<?php

namespace PDFPICleaner;

class LayoutParser
{
    /**
     * Parse layout structure from extracted PDF data
     */
    public function parseLayout(array $extractedData): array
    {
        $layout = [
            'pages' => [],
            'fonts' => $this->analyzeFonts($extractedData['fonts'] ?? []),
            'metadata' => $extractedData['metadata'] ?? [],
            'estimated_dimensions' => $this->estimateDimensions($extractedData)
        ];
        
        foreach ($extractedData['pages'] as $page) {
            $layout['pages'][] = $this->parsePage($page);
        }
        
        return $layout;
    }
    
    /**
     * Parse individual page layout
     */
    private function parsePage(array $pageData): array
    {
        $text = $pageData['text'] ?? '';
        $pageNumber = $pageData['number'] ?? 1;
        
        return [
            'page_number' => $pageNumber,
            'text_blocks' => $this->extractTextBlocks($text),
            'estimated_layout' => $this->estimatePageLayout($text),
            'fonts' => $pageData['fonts'] ?? [],
            'dimensions' => $this->estimatePageDimensions($text)
        ];
    }
    
    /**
     * Extract text blocks with estimated positioning
     */
    private function extractTextBlocks(string $text): array
    {
        $blocks = [];
        $lines = explode("\n", $text);
        
        $currentY = 50; // Start from top margin
        $lineHeight = 14; // Default line height
        
        foreach ($lines as $lineIndex => $line) {
            $trimmed = trim($line);
            
            if (!empty($trimmed)) {
                $block = [
                    'text' => $trimmed,
                    'x' => $this->estimateXPosition($trimmed),
                    'y' => $currentY,
                    'width' => $this->estimateTextWidth($trimmed),
                    'height' => $lineHeight,
                    'font_size' => $this->estimateFontSize($trimmed),
                    'style' => $this->detectTextStyle($trimmed),
                    'alignment' => $this->detectAlignment($trimmed, $lineIndex)
                ];
                
                $blocks[] = $block;
            }
            
            $currentY += $lineHeight;
        }
        
        return $blocks;
    }
    
    /**
     * Estimate X position based on text content and context
     */
    private function estimateXPosition(string $text): float
    {
        // Basic heuristics for positioning
        if (preg_match('/^\s*[A-Z\s]+:/', $text)) {
            // Looks like a label - align left
            return 50;
        }
        
        if (preg_match('/^\s*\$[\d,]+\.?\d*/', $text)) {
            // Monetary amount - align right
            return 400;
        }
        
        if (preg_match('/^\s*\d{1,2}\/\d{1,2}\/\d{4}/', $text)) {
            // Date - often centered or right-aligned
            return 300;
        }
        
        if (strlen($text) < 20 && ctype_upper(str_replace([' ', ':', '-'], '', $text))) {
            // Short uppercase text - might be a header
            return 200;
        }
        
        // Default left alignment
        return 50;
    }
    
    /**
     * Estimate text width based on character count and font size
     */
    private function estimateTextWidth(string $text): float
    {
        $fontSize = $this->estimateFontSize($text);
        $avgCharWidth = $fontSize * 0.6; // Approximate character width
        
        return strlen($text) * $avgCharWidth;
    }
    
    /**
     * Estimate font size based on text content
     */
    private function estimateFontSize(string $text): float
    {
        // Headers and titles are usually larger
        if (ctype_upper(str_replace([' ', ':', '-', '.'], '', $text)) && strlen($text) < 50) {
            return 16;
        }
        
        // Short important text might be emphasized
        if (strlen($text) < 30 && preg_match('/^[A-Z]/', $text)) {
            return 14;
        }
        
        // Numbers and monetary amounts
        if (preg_match('/^\$[\d,]+\.?\d*$/', $text)) {
            return 12;
        }
        
        // Default body text
        return 10;
    }
    
    /**
     * Detect text style (bold, italic, etc.)
     */
    private function detectTextStyle(string $text): array
    {
        $styles = [];
        
        // All caps might indicate bold or emphasis
        if (ctype_upper(str_replace([' ', ':', '-', '.', ','], '', $text))) {
            $styles[] = 'bold';
        }
        
        // Headers and important labels
        if (preg_match('/^[A-Z][A-Z\s]+:$/', $text)) {
            $styles[] = 'bold';
        }
        
        // Monetary amounts are often emphasized
        if (preg_match('/^\$[\d,]+\.?\d*$/', $text)) {
            $styles[] = 'bold';
        }
        
        return $styles;
    }
    
    /**
     * Detect text alignment based on context
     */
    private function detectAlignment(string $text, int $lineIndex): string
    {
        // Monetary amounts and numbers often right-aligned
        if (preg_match('/^\$[\d,]+\.?\d*$/', $text) || preg_match('/^\d+\.?\d*$/', $text)) {
            return 'right';
        }
        
        // Dates might be centered or right-aligned
        if (preg_match('/^\d{1,2}\/\d{1,2}\/\d{4}$/', $text)) {
            return 'right';
        }
        
        // Headers might be centered
        if (strlen($text) < 50 && ctype_upper(str_replace([' ', ':', '-'], '', $text))) {
            return 'center';
        }
        
        // Default left alignment
        return 'left';
    }
    
    /**
     * Estimate page layout structure
     */
    private function estimatePageLayout(string $text): array
    {
        $lines = explode("\n", $text);
        $structure = [
            'header' => [],
            'body' => [],
            'footer' => []
        ];
        
        $totalLines = count($lines);
        $headerEnd = min(5, $totalLines * 0.1);
        $footerStart = max($totalLines - 5, $totalLines * 0.9);
        
        foreach ($lines as $index => $line) {
            $trimmed = trim($line);
            if (!empty($trimmed)) {
                if ($index <= $headerEnd) {
                    $structure['header'][] = $trimmed;
                } elseif ($index >= $footerStart) {
                    $structure['footer'][] = $trimmed;
                } else {
                    $structure['body'][] = $trimmed;
                }
            }
        }
        
        return $structure;
    }
    
    /**
     * Estimate page dimensions based on content
     */
    private function estimatePageDimensions(string $text): array
    {
        $lines = explode("\n", $text);
        $maxLineLength = 0;
        
        foreach ($lines as $line) {
            $maxLineLength = max($maxLineLength, strlen(trim($line)));
        }
        
        // Estimate based on typical document proportions
        $estimatedWidth = max(612, $maxLineLength * 6); // Points (8.5" = 612pt)
        $estimatedHeight = max(792, count($lines) * 14 + 100); // Points (11" = 792pt)
        
        return [
            'width' => $estimatedWidth,
            'height' => $estimatedHeight,
            'margins' => [
                'top' => 50,
                'bottom' => 50,
                'left' => 50,
                'right' => 50
            ]
        ];
    }
    
    /**
     * Analyze font information
     */
    private function analyzeFonts(array $fonts): array
    {
        $analyzed = [];
        
        foreach ($fonts as $font) {
            $analyzed[] = [
                'name' => $font['name'] ?? 'Unknown',
                'type' => $font['type'] ?? 'TrueType',
                'size' => $this->detectFontSize($font),
                'style' => $this->detectFontStyle($font),
                'encoding' => $font['details']['Encoding'] ?? 'WinAnsiEncoding'
            ];
        }
        
        // Add fallback fonts if none detected
        if (empty($analyzed)) {
            $analyzed[] = [
                'name' => 'Arial',
                'type' => 'TrueType',
                'size' => 10,
                'style' => 'normal',
                'encoding' => 'WinAnsiEncoding'
            ];
        }
        
        return $analyzed;
    }
    
    /**
     * Detect font size from font data
     */
    private function detectFontSize(array $font): float
    {
        // Try to extract size from font details
        $details = $font['details'] ?? [];
        
        if (isset($details['FontBBox'])) {
            // Estimate from bounding box
            return 10; // Default fallback
        }
        
        return 10; // Default font size
    }
    
    /**
     * Detect font style from font data
     */
    private function detectFontStyle(array $font): string
    {
        $name = strtolower($font['name'] ?? '');
        
        if (strpos($name, 'bold') !== false) {
            return 'bold';
        }
        
        if (strpos($name, 'italic') !== false) {
            return 'italic';
        }
        
        return 'normal';
    }
    
    /**
     * Estimate overall document dimensions
     */
    private function estimateDimensions(array $extractedData): array
    {
        $pages = $extractedData['pages'] ?? [];
        
        if (empty($pages)) {
            return [
                'width' => 612, // Standard letter width
                'height' => 792, // Standard letter height
                'orientation' => 'portrait'
            ];
        }
        
        // Analyze first page to estimate dimensions
        $firstPage = $pages[0];
        $text = $firstPage['text'] ?? '';
        $lines = explode("\n", $text);
        
        $maxLineLength = 0;
        foreach ($lines as $line) {
            $maxLineLength = max($maxLineLength, strlen(trim($line)));
        }
        
        $estimatedWidth = max(612, $maxLineLength * 6);
        $estimatedHeight = max(792, count($lines) * 14 + 100);
        
        return [
            'width' => $estimatedWidth,
            'height' => $estimatedHeight,
            'orientation' => $estimatedWidth > $estimatedHeight ? 'landscape' : 'portrait'
        ];
    }
    
    /**
     * Calculate text positioning for anonymized content
     */
    public function calculateReplacementPositions(array $detections, array $layout): array
    {
        $positions = [];
        
        foreach ($detections as $detection) {
            $page = $detection['page'];
            $originalText = $detection['original_text'];
            
            // Find matching text block in layout
            $pageLayout = $layout['pages'][$page - 1] ?? null;
            if (!$pageLayout) continue;
            
            foreach ($pageLayout['text_blocks'] as $block) {
                if (strpos($block['text'], $originalText) !== false) {
                    // Calculate position for replacement text
                    $positions[] = [
                        'detection' => $detection,
                        'x' => $block['x'],
                        'y' => $block['y'],
                        'width' => $block['width'],
                        'height' => $block['height'],
                        'font_size' => $block['font_size'],
                        'alignment' => $block['alignment'],
                        'page' => $page
                    ];
                    break;
                }
            }
        }
        
        return $positions;
    }
}