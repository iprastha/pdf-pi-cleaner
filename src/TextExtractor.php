<?php

namespace PDFPICleaner;

use Smalot\PdfParser\Parser;
use Smalot\PdfParser\Document;

class TextExtractor
{
    private $parser;
    
    public function __construct()
    {
        $this->parser = new Parser();
    }
    
    /**
     * Extract text content and metadata from PDF
     */
    public function extract(string $pdfPath): array
    {
        if (!file_exists($pdfPath)) {
            throw new \InvalidArgumentException("PDF file not found: {$pdfPath}");
        }
        
        $pdf = $this->parser->parseFile($pdfPath);
        
        return [
            'text' => $this->extractText($pdf),
            'metadata' => $this->extractMetadata($pdf),
            'pages' => $this->extractPages($pdf),
            'fonts' => $this->extractFonts($pdf)
        ];
    }
    
    /**
     * Extract all text content from PDF
     */
    private function extractText(Document $pdf): string
    {
        try {
            return $pdf->getText();
        } catch (\Exception $e) {
            throw new \RuntimeException("Failed to extract text: " . $e->getMessage());
        }
    }
    
    /**
     * Extract metadata from PDF
     */
    private function extractMetadata(Document $pdf): array
    {
        $details = $pdf->getDetails();
        
        return [
            'title' => $details['Title'] ?? '',
            'author' => $details['Author'] ?? '',
            'subject' => $details['Subject'] ?? '',
            'keywords' => $details['Keywords'] ?? '',
            'creator' => $details['Creator'] ?? '',
            'producer' => $details['Producer'] ?? '',
            'creation_date' => $details['CreationDate'] ?? '',
            'mod_date' => $details['ModDate'] ?? '',
            'pages' => count($pdf->getPages())
        ];
    }
    
    /**
     * Extract individual pages with their content
     */
    private function extractPages(Document $pdf): array
    {
        $pages = [];
        $pdfPages = $pdf->getPages();
        
        foreach ($pdfPages as $pageNumber => $page) {
            try {
                $pages[] = [
                    'number' => $pageNumber + 1,
                    'text' => $page->getText(),
                    'fonts' => $page->getFonts(),
                    'details' => $page->getDetails()
                ];
            } catch (\Exception $e) {
                // Skip problematic pages but continue processing
                $pages[] = [
                    'number' => $pageNumber + 1,
                    'text' => '',
                    'fonts' => [],
                    'details' => [],
                    'error' => $e->getMessage()
                ];
            }
        }
        
        return $pages;
    }
    
    /**
     * Extract font information from PDF
     */
    private function extractFonts(Document $pdf): array
    {
        $fonts = [];
        
        try {
            $pdfFonts = $pdf->getFonts();
            foreach ($pdfFonts as $font) {
                $fonts[] = [
                    'name' => $font->getName(),
                    'type' => $font->getType(),
                    'details' => $font->getDetails()
                ];
            }
        } catch (\Exception $e) {
            // Font extraction failed, continue with empty array
        }
        
        return $fonts;
    }
    
    /**
     * Extract text with approximate positioning information
     * Note: smalot/pdfparser has limited positioning capabilities
     */
    public function extractWithPositions(string $pdfPath): array
    {
        $extracted = $this->extract($pdfPath);
        
        // Parse text into chunks with basic positioning estimates
        $positionedText = [];
        foreach ($extracted['pages'] as $page) {
            $lines = explode("\n", $page['text']);
            $yPosition = 0;
            
            foreach ($lines as $line) {
                if (trim($line)) {
                    $positionedText[] = [
                        'page' => $page['number'],
                        'text' => trim($line),
                        'x' => 0, // Approximate - would need more advanced PDF parsing
                        'y' => $yPosition,
                        'font_size' => 12 // Default estimate
                    ];
                }
                $yPosition += 15; // Approximate line height
            }
        }
        
        return [
            'metadata' => $extracted['metadata'],
            'fonts' => $extracted['fonts'],
            'positioned_text' => $positionedText
        ];
    }
}