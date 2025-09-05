<?php

namespace PDFPICleaner;

use TCPDF;

class PDFReconstructor
{
    private $tcpdf;
    private $config;
    
    public function __construct(array $config = [])
    {
        $this->config = array_merge([
            'orientation' => 'P',
            'unit' => 'pt',
            'format' => 'LETTER',
            'unicode' => true,
            'encoding' => 'UTF-8',
            'diskcache' => false,
            'pdfa' => false,
            'margin_top' => 50,
            'margin_bottom' => 50,
            'margin_left' => 50,
            'margin_right' => 50,
            'header_height' => 15,
            'footer_height' => 10
        ], $config);
        
        $this->initializeTCPDF();
    }
    
    /**
     * Reconstruct PDF with anonymized content
     */
    public function reconstruct(
        array $layoutData,
        array $anonymizedContent,
        array $images,
        string $outputPath
    ): bool {
        try {
            // Set document information
            $this->setDocumentInfo($layoutData['metadata'] ?? []);
            
            // Process each page
            foreach ($layoutData['pages'] as $pageIndex => $pageData) {
                $this->addPage($pageData);
                $this->renderPageContent($pageData, $anonymizedContent, $images, $pageIndex + 1);
            }
            
            // Output PDF
            return $this->outputPDF($outputPath);
            
        } catch (\Exception $e) {
            throw new \RuntimeException("PDF reconstruction failed: " . $e->getMessage());
        }
    }
    
    /**
     * Initialize TCPDF instance
     */
    private function initializeTCPDF(): void
    {
        $this->tcpdf = new TCPDF(
            $this->config['orientation'],
            $this->config['unit'],
            $this->config['format'],
            $this->config['unicode'],
            $this->config['encoding'],
            $this->config['diskcache'],
            $this->config['pdfa']
        );
        
        // Set margins
        $this->tcpdf->SetMargins(
            $this->config['margin_left'],
            $this->config['margin_top'],
            $this->config['margin_right']
        );
        
        $this->tcpdf->SetHeaderMargin($this->config['header_height']);
        $this->tcpdf->SetFooterMargin($this->config['footer_height']);
        
        // Disable header and footer
        $this->tcpdf->setPrintHeader(false);
        $this->tcpdf->setPrintFooter(false);
        
        // Set auto page breaks
        $this->tcpdf->SetAutoPageBreak(true, $this->config['margin_bottom']);
        
        // Set image scale factor
        $this->tcpdf->setImageScale(1.25);
        
        // Set some language-dependent strings
        $this->tcpdf->setLanguageArray([]);
    }
    
    /**
     * Set document information
     */
    private function setDocumentInfo(array $metadata): void
    {
        $this->tcpdf->SetCreator('PDF PI Cleaner');
        $this->tcpdf->SetAuthor('Anonymized');
        $this->tcpdf->SetTitle($metadata['title'] ? 'Anonymized Document' : 'Cleaned PDF');
        $this->tcpdf->SetSubject('Anonymized for AI Training');
        $this->tcpdf->SetKeywords('anonymized, cleaned, ai-training');
    }
    
    /**
     * Add a new page
     */
    private function addPage(array $pageData): void
    {
        $dimensions = $pageData['dimensions'] ?? [];
        
        $this->tcpdf->AddPage();
        
        // Set page format if dimensions are available
        if (!empty($dimensions)) {
            $this->tcpdf->setPageFormat([
                $dimensions['width'] ?? 612,
                $dimensions['height'] ?? 792
            ]);
        }
    }
    
    /**
     * Render content for a page
     */
    private function renderPageContent(
        array $pageData,
        array $anonymizedContent,
        array $images,
        int $pageNumber
    ): void {
        // Render images first (so text appears on top)
        $this->renderImages($images, $pageNumber);
        
        // Render anonymized text blocks
        $this->renderTextBlocks($pageData, $anonymizedContent, $pageNumber);
    }
    
    /**
     * Render images on the page
     */
    private function renderImages(array $images, int $pageNumber): void
    {
        foreach ($images as $image) {
            if (($image['page'] ?? 1) === $pageNumber && !empty($image['file_path'])) {
                try {
                    $this->tcpdf->Image(
                        $image['file_path'],
                        $image['x'] ?? 50,
                        $image['y'] ?? 50,
                        $image['width'] ?? 100,
                        $image['height'] ?? 100
                    );
                } catch (\Exception $e) {
                    // Skip problematic images
                    error_log("Failed to render image: " . $e->getMessage());
                }
            }
        }
    }
    
    /**
     * Render text blocks with anonymized content
     */
    private function renderTextBlocks(
        array $pageData,
        array $anonymizedContent,
        int $pageNumber
    ): void {
        $textBlocks = $pageData['text_blocks'] ?? [];
        
        foreach ($textBlocks as $block) {
            $anonymizedText = $this->getAnonymizedText($block['text'], $anonymizedContent);
            
            if ($anonymizedText !== null) {
                $this->renderTextBlock($block, $anonymizedText);
            }
        }
    }
    
    /**
     * Get anonymized version of text
     */
    private function getAnonymizedText(string $originalText, array $anonymizedContent): ?string
    {
        foreach ($anonymizedContent as $content) {
            $original = $content['original'];
            
            // Check if this text block contains the original text that was anonymized
            if ($original['original_text'] === $originalText) {
                return $content['anonymized_text'];
            }
            
            // Check if original text is contained within this block
            if (strpos($originalText, $original['text']) !== false) {
                return str_replace(
                    $original['text'],
                    $content['anonymized_text'],
                    $originalText
                );
            }
        }
        
        // Return original text if no anonymization needed
        return $originalText;
    }
    
    /**
     * Render individual text block
     */
    private function renderTextBlock(array $block, string $text): void
    {
        // Set position
        $this->tcpdf->SetXY($block['x'], $block['y']);
        
        // Set font
        $this->setFont($block);
        
        // Set text color (default black)
        $this->tcpdf->SetTextColor(0, 0, 0);
        
        // Handle text alignment
        $alignment = $this->mapAlignment($block['alignment'] ?? 'left');
        
        // Calculate cell dimensions
        $cellWidth = $block['width'] ?? 200;
        $cellHeight = $block['height'] ?? 14;
        
        // Render text
        try {
            $this->tcpdf->Cell(
                $cellWidth,
                $cellHeight,
                $text,
                0, // border
                0, // ln (line break)
                $alignment,
                false // fill
            );
        } catch (\Exception $e) {
            // Fallback to simple text output
            $this->tcpdf->Text($block['x'], $block['y'], $text);
        }
    }
    
    /**
     * Set font based on block properties
     */
    private function setFont(array $block): void
    {
        $fontSize = $block['font_size'] ?? 10;
        $styles = $block['style'] ?? [];
        
        // Determine font family
        $fontFamily = $this->mapFontFamily($block['font'] ?? 'arial');
        
        // Determine font style
        $fontStyle = '';
        if (in_array('bold', $styles)) {
            $fontStyle .= 'B';
        }
        if (in_array('italic', $styles)) {
            $fontStyle .= 'I';
        }
        if (in_array('underline', $styles)) {
            $fontStyle .= 'U';
        }
        
        $this->tcpdf->SetFont($fontFamily, $fontStyle, $fontSize);
    }
    
    /**
     * Map font family names to TCPDF compatible names
     */
    private function mapFontFamily(string $fontName): string
    {
        $fontName = strtolower($fontName);
        
        $fontMap = [
            'arial' => 'arial',
            'helvetica' => 'helvetica',
            'times' => 'times',
            'times-roman' => 'times',
            'courier' => 'courier',
            'symbol' => 'symbol',
            'zapfdingbats' => 'zapfdingbats'
        ];
        
        foreach ($fontMap as $pattern => $tcpdfFont) {
            if (strpos($fontName, $pattern) !== false) {
                return $tcpdfFont;
            }
        }
        
        // Default fallback
        return 'arial';
    }
    
    /**
     * Map text alignment to TCPDF alignment
     */
    private function mapAlignment(string $alignment): string
    {
        switch (strtolower($alignment)) {
            case 'center':
            case 'centre':
                return 'C';
            case 'right':
                return 'R';
            case 'justify':
                return 'J';
            case 'left':
            default:
                return 'L';
        }
    }
    
    /**
     * Output PDF to file
     */
    private function outputPDF(string $outputPath): bool
    {
        try {
            $this->tcpdf->Output($outputPath, 'F');
            return file_exists($outputPath);
        } catch (\Exception $e) {
            throw new \RuntimeException("Failed to save PDF: " . $e->getMessage());
        }
    }
    
    /**
     * Add custom fonts if needed
     */
    public function addCustomFont(string $fontPath, string $fontName): bool
    {
        try {
            return $this->tcpdf->AddTTFfont($fontPath, 'TrueTypeUnicode', '', 96) !== false;
        } catch (\Exception $e) {
            return false;
        }
    }
    
    /**
     * Set page orientation
     */
    public function setOrientation(string $orientation): void
    {
        $this->config['orientation'] = strtoupper($orientation) === 'LANDSCAPE' ? 'L' : 'P';
    }
    
    /**
     * Set page margins
     */
    public function setMargins(float $left, float $top, float $right = null, float $bottom = null): void
    {
        $this->config['margin_left'] = $left;
        $this->config['margin_top'] = $top;
        $this->config['margin_right'] = $right ?? $left;
        $this->config['margin_bottom'] = $bottom ?? $top;
        
        if ($this->tcpdf) {
            $this->tcpdf->SetMargins($left, $top, $this->config['margin_right']);
            $this->tcpdf->SetAutoPageBreak(true, $this->config['margin_bottom']);
        }
    }
    
    /**
     * Get PDF statistics
     */
    public function getStats(): array
    {
        if (!$this->tcpdf) {
            return [];
        }
        
        return [
            'pages' => $this->tcpdf->getNumPages(),
            'format' => $this->config['format'],
            'orientation' => $this->config['orientation'],
            'unit' => $this->config['unit']
        ];
    }
    
    /**
     * Clean up resources
     */
    public function cleanup(): void
    {
        if ($this->tcpdf) {
            // TCPDF handles its own cleanup
            $this->tcpdf = null;
        }
    }
}