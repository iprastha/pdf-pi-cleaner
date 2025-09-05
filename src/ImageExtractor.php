<?php

namespace PDFPICleaner;

use Smalot\PdfParser\Parser;

class ImageExtractor
{
    private $tempDir;
    
    public function __construct(string $tempDir = null)
    {
        $this->tempDir = $tempDir ?: sys_get_temp_dir() . '/pdf-cleaner-images';
        $this->ensureTempDirectory();
    }
    
    /**
     * Extract images from PDF for preservation
     * Note: smalot/pdfparser has limited image extraction capabilities
     */
    public function extractImages(string $pdfPath): array
    {
        $images = [];
        
        try {
            $parser = new Parser();
            $pdf = $parser->parseFile($pdfPath);
            
            // Try to extract images using available methods
            $images = $this->extractFromObjects($pdf);
            
            if (empty($images)) {
                // Fallback: analyze PDF structure for image references
                $images = $this->extractImageReferences($pdf);
            }
            
        } catch (\Exception $e) {
            // Log error but continue processing
            error_log("Image extraction failed: " . $e->getMessage());
        }
        
        return $images;
    }
    
    /**
     * Extract images from PDF objects
     */
    private function extractFromObjects($pdf): array
    {
        $images = [];
        
        try {
            // Get PDF objects
            $objects = $pdf->getObjects();
            
            foreach ($objects as $object) {
                if ($this->isImageObject($object)) {
                    $imageData = $this->extractImageData($object);
                    if ($imageData) {
                        $images[] = $imageData;
                    }
                }
            }
            
        } catch (\Exception $e) {
            // smalot/pdfparser doesn't provide direct image extraction
            // This is expected for this library
        }
        
        return $images;
    }
    
    /**
     * Extract image references from PDF structure
     */
    private function extractImageReferences($pdf): array
    {
        $references = [];
        
        try {
            $pages = $pdf->getPages();
            
            foreach ($pages as $pageIndex => $page) {
                $pageReferences = $this->findImageReferencesInPage($page, $pageIndex + 1);
                $references = array_merge($references, $pageReferences);
            }
            
        } catch (\Exception $e) {
            // Continue without image references
        }
        
        return $references;
    }
    
    /**
     * Find image references in a page
     */
    private function findImageReferencesInPage($page, int $pageNumber): array
    {
        $references = [];
        
        try {
            // Analyze page content for image markers
            $content = $page->getDataTm();
            
            // Look for common PDF image operators
            if (preg_match_all('/\/Im(\d+)\s+Do/', $content, $matches)) {
                foreach ($matches[1] as $imageId) {
                    $references[] = [
                        'type' => 'reference',
                        'page' => $pageNumber,
                        'id' => 'Im' . $imageId,
                        'x' => 0, // Would need more advanced parsing
                        'y' => 0,
                        'width' => 100,
                        'height' => 100,
                        'data' => null
                    ];
                }
            }
            
        } catch (\Exception $e) {
            // Page analysis failed
        }
        
        return $references;
    }
    
    /**
     * Check if PDF object is an image
     */
    private function isImageObject($object): bool
    {
        try {
            $details = $object->getDetails();
            $type = $details['Type'] ?? '';
            $subtype = $details['Subtype'] ?? '';
            
            return $type === 'XObject' && $subtype === 'Image';
            
        } catch (\Exception $e) {
            return false;
        }
    }
    
    /**
     * Extract image data from PDF object
     */
    private function extractImageData($object): ?array
    {
        try {
            $details = $object->getDetails();
            
            return [
                'type' => 'embedded',
                'width' => $details['Width'] ?? 0,
                'height' => $details['Height'] ?? 0,
                'colorspace' => $details['ColorSpace'] ?? 'RGB',
                'bits_per_component' => $details['BitsPerComponent'] ?? 8,
                'filter' => $details['Filter'] ?? 'DCTDecode',
                'data' => $object->getContent(),
                'file_path' => null
            ];
            
        } catch (\Exception $e) {
            return null;
        }
    }
    
    /**
     * Save extracted image to temporary file
     */
    private function saveImageToTemp(array $imageData, string $prefix = 'img'): ?string
    {
        if (!$imageData['data']) {
            return null;
        }
        
        $extension = $this->getImageExtension($imageData['filter'] ?? '');
        $filename = $prefix . '_' . uniqid() . '.' . $extension;
        $filepath = $this->tempDir . '/' . $filename;
        
        if (file_put_contents($filepath, $imageData['data'])) {
            return $filepath;
        }
        
        return null;
    }
    
    /**
     * Get image file extension based on PDF filter
     */
    private function getImageExtension(string $filter): string
    {
        switch ($filter) {
            case 'DCTDecode':
                return 'jpg';
            case 'CCITTFaxDecode':
                return 'tif';
            case 'JBIG2Decode':
                return 'jbig2';
            case 'JPXDecode':
                return 'jp2';
            default:
                return 'png';
        }
    }
    
    /**
     * Create placeholder images for references that couldn't be extracted
     */
    public function createPlaceholders(array $imageReferences): array
    {
        $placeholders = [];
        
        foreach ($imageReferences as $reference) {
            if ($reference['type'] === 'reference') {
                $placeholders[] = $this->createPlaceholderImage(
                    $reference['width'],
                    $reference['height'],
                    "Image {$reference['id']}"
                );
            }
        }
        
        return $placeholders;
    }
    
    /**
     * Create a placeholder image
     */
    private function createPlaceholderImage(int $width, int $height, string $text): array
    {
        // Create a simple placeholder using GD if available
        if (extension_loaded('gd')) {
            return $this->createGDPlaceholder($width, $height, $text);
        }
        
        // Fallback: return image metadata without actual image
        return [
            'type' => 'placeholder',
            'width' => $width,
            'height' => $height,
            'text' => $text,
            'file_path' => null,
            'data' => null
        ];
    }
    
    /**
     * Create placeholder using GD library
     */
    private function createGDPlaceholder(int $width, int $height, string $text): array
    {
        $width = max(100, min($width, 800));
        $height = max(50, min($height, 600));
        
        $image = imagecreate($width, $height);
        $bgColor = imagecolorallocate($image, 240, 240, 240);
        $textColor = imagecolorallocate($image, 100, 100, 100);
        $borderColor = imagecolorallocate($image, 180, 180, 180);
        
        // Fill background
        imagefill($image, 0, 0, $bgColor);
        
        // Draw border
        imagerectangle($image, 0, 0, $width - 1, $height - 1, $borderColor);
        
        // Add text
        $fontSize = min(12, $width / 20);
        $textX = ($width - strlen($text) * $fontSize * 0.6) / 2;
        $textY = $height / 2;
        
        imagestring($image, $fontSize, (int)$textX, (int)$textY, $text, $textColor);
        
        // Save to temp file
        $filename = 'placeholder_' . uniqid() . '.png';
        $filepath = $this->tempDir . '/' . $filename;
        
        if (imagepng($image, $filepath)) {
            imagedestroy($image);
            
            return [
                'type' => 'placeholder',
                'width' => $width,
                'height' => $height,
                'file_path' => $filepath,
                'data' => file_get_contents($filepath)
            ];
        }
        
        imagedestroy($image);
        
        return [
            'type' => 'placeholder',
            'width' => $width,
            'height' => $height,
            'file_path' => null,
            'data' => null
        ];
    }
    
    /**
     * Clean up temporary files
     */
    public function cleanup(): void
    {
        if (is_dir($this->tempDir)) {
            $files = glob($this->tempDir . '/*');
            foreach ($files as $file) {
                if (is_file($file)) {
                    unlink($file);
                }
            }
        }
    }
    
    /**
     * Ensure temporary directory exists
     */
    private function ensureTempDirectory(): void
    {
        if (!is_dir($this->tempDir)) {
            mkdir($this->tempDir, 0755, true);
        }
    }
    
    /**
     * Get image positioning information
     */
    public function getImagePositions(array $extractedImages, array $layoutData): array
    {
        $positions = [];
        
        foreach ($extractedImages as $index => $image) {
            // Estimate position based on page layout
            $page = $image['page'] ?? 1;
            $pageLayout = $layoutData['pages'][$page - 1] ?? null;
            
            if ($pageLayout) {
                $dimensions = $pageLayout['dimensions'];
                
                $positions[] = [
                    'image_index' => $index,
                    'page' => $page,
                    'x' => $image['x'] ?? ($dimensions['width'] * 0.1),
                    'y' => $image['y'] ?? ($dimensions['height'] * 0.2),
                    'width' => $image['width'] ?? 100,
                    'height' => $image['height'] ?? 100,
                    'original_data' => $image
                ];
            }
        }
        
        return $positions;
    }
    
    /**
     * Validate extracted images
     */
    public function validateImages(array $images): array
    {
        $validated = [];
        
        foreach ($images as $image) {
            if ($this->isValidImage($image)) {
                $validated[] = $image;
            }
        }
        
        return $validated;
    }
    
    /**
     * Check if image data is valid
     */
    private function isValidImage(array $image): bool
    {
        // Check if image has required data
        if (empty($image['data']) && empty($image['file_path'])) {
            return false;
        }
        
        // Check dimensions
        if (isset($image['width']) && isset($image['height'])) {
            if ($image['width'] <= 0 || $image['height'] <= 0) {
                return false;
            }
        }
        
        return true;
    }
    
    /**
     * Get temporary directory path
     */
    public function getTempDirectory(): string
    {
        return $this->tempDir;
    }
}