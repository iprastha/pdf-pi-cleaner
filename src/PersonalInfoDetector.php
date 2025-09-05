<?php

namespace PDFPICleaner;

class PersonalInfoDetector
{
    private $patterns;
    
    public function __construct()
    {
        $this->initializePatterns();
    }
    
    /**
     * Detect all personal information in text
     */
    public function detectAll(string $text): array
    {
        $detections = [];
        
        foreach ($this->patterns as $type => $pattern) {
            $matches = $this->detectPattern($text, $pattern, $type);
            if (!empty($matches)) {
                $detections[$type] = $matches;
            }
        }
        
        return $detections;
    }
    
    /**
     * Detect personal information in positioned text array
     */
    public function detectInPositionedText(array $positionedText): array
    {
        $detections = [];
        
        foreach ($positionedText as $index => $textData) {
            $textMatches = $this->detectAll($textData['text']);
            
            if (!empty($textMatches)) {
                foreach ($textMatches as $type => $matches) {
                    foreach ($matches as $match) {
                        $detections[] = [
                            'index' => $index,
                            'type' => $type,
                            'text' => $match['text'],
                            'position' => $match['position'],
                            'page' => $textData['page'],
                            'x' => $textData['x'],
                            'y' => $textData['y'],
                            'original_text' => $textData['text']
                        ];
                    }
                }
            }
        }
        
        return $detections;
    }
    
    /**
     * Initialize detection patterns
     */
    private function initializePatterns(): void
    {
        $this->patterns = [
            'email' => '/\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/',
            
            'phone' => '/(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}/',
            
            'ssn' => '/\b\d{3}-\d{2}-\d{4}\b|\b\d{9}\b/',
            
            'name' => '/\b[A-Z][a-z]+ [A-Z][a-z]+\b/', // Basic first/last name pattern
            
            'address' => '/\b\d{1,5}\s+[A-Za-z0-9\s.,#-]+(?:Street|St|Avenue|Ave|Boulevard|Blvd|Road|Rd|Lane|Ln|Drive|Dr|Court|Ct|Circle|Cir|Place|Pl)\b/i',
            
            'zip_code' => '/\b\d{5}(?:-\d{4})?\b/',
            
            'credit_card' => '/\b(?:\d{4}[-\s]?){3}\d{4}\b/',
            
            'account_number' => '/\b(?:Account|Acct)[\s#:]*(\d{6,12})\b/i',
            
            'routing_number' => '/\b(?:Routing|ABA)[\s#:]*(\d{9})\b/i',
            
            'date_of_birth' => '/\b(?:\d{1,2}[\/\-]\d{1,2}[\/\-]\d{4}|\d{4}[\/\-]\d{1,2}[\/\-]\d{1,2})\b/',
            
            'drivers_license' => '/\b[A-Z]{1,2}\d{6,8}\b/',
            
            'bank_account' => '/\b(?:Checking|Savings)[\s#:]*(\d{8,12})\b/i',
            
            'tax_id' => '/\b(?:EIN|Tax ID)[\s#:]*(\d{2}-\d{7})\b/i'
        ];
    }
    
    /**
     * Detect specific pattern in text
     */
    private function detectPattern(string $text, string $pattern, string $type): array
    {
        $matches = [];
        
        if (preg_match_all($pattern, $text, $found, PREG_OFFSET_CAPTURE)) {
            foreach ($found[0] as $match) {
                // Additional validation for specific types
                if ($this->validateMatch($match[0], $type)) {
                    $matches[] = [
                        'text' => $match[0],
                        'position' => $match[1],
                        'length' => strlen($match[0]),
                        'type' => $type,
                        'confidence' => $this->calculateConfidence($match[0], $type)
                    ];
                }
            }
        }
        
        return $matches;
    }
    
    /**
     * Validate detected matches to reduce false positives
     */
    private function validateMatch(string $match, string $type): bool
    {
        switch ($type) {
            case 'email':
                return filter_var($match, FILTER_VALIDATE_EMAIL) !== false;
                
            case 'phone':
                // Remove non-digits and check length
                $digits = preg_replace('/\D/', '', $match);
                return strlen($digits) >= 10 && strlen($digits) <= 11;
                
            case 'ssn':
                $digits = preg_replace('/\D/', '', $match);
                return strlen($digits) === 9 && !in_array($digits, ['000000000', '111111111']);
                
            case 'credit_card':
                return $this->isValidCreditCard($match);
                
            case 'zip_code':
                $digits = preg_replace('/\D/', '', $match);
                return strlen($digits) === 5 || strlen($digits) === 9;
                
            case 'name':
                // Exclude common non-name patterns
                $exclude = ['LLC', 'Inc', 'Corp', 'Ltd', 'Co', 'Company'];
                foreach ($exclude as $term) {
                    if (stripos($match, $term) !== false) {
                        return false;
                    }
                }
                return true;
                
            default:
                return true;
        }
    }
    
    /**
     * Calculate confidence score for a match
     */
    private function calculateConfidence(string $match, string $type): float
    {
        $baseConfidence = 0.8;
        
        switch ($type) {
            case 'email':
                return filter_var($match, FILTER_VALIDATE_EMAIL) ? 0.95 : 0.6;
                
            case 'phone':
                $digits = preg_replace('/\D/', '', $match);
                return strlen($digits) === 10 ? 0.9 : 0.7;
                
            case 'ssn':
                return 0.95;
                
            case 'credit_card':
                return $this->isValidCreditCard($match) ? 0.9 : 0.6;
                
            case 'name':
                // Higher confidence for proper case names
                return preg_match('/^[A-Z][a-z]+ [A-Z][a-z]+$/', $match) ? 0.8 : 0.6;
                
            default:
                return $baseConfidence;
        }
    }
    
    /**
     * Validate credit card using Luhn algorithm
     */
    private function isValidCreditCard(string $number): bool
    {
        $number = preg_replace('/\D/', '', $number);
        
        if (strlen($number) < 13 || strlen($number) > 19) {
            return false;
        }
        
        $sum = 0;
        $alternate = false;
        
        for ($i = strlen($number) - 1; $i >= 0; $i--) {
            $digit = intval($number[$i]);
            
            if ($alternate) {
                $digit *= 2;
                if ($digit > 9) {
                    $digit = ($digit % 10) + 1;
                }
            }
            
            $sum += $digit;
            $alternate = !$alternate;
        }
        
        return ($sum % 10) === 0;
    }
    
    /**
     * Get list of supported detection types
     */
    public function getSupportedTypes(): array
    {
        return array_keys($this->patterns);
    }
    
    /**
     * Add custom pattern
     */
    public function addPattern(string $name, string $pattern): void
    {
        $this->patterns[$name] = $pattern;
    }
    
    /**
     * Remove pattern
     */
    public function removePattern(string $name): void
    {
        unset($this->patterns[$name]);
    }
}