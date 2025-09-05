<?php

namespace PDFPICleaner;

class DataAnonymizer
{
    private $firstNames;
    private $lastNames;
    private $companies;
    private $streets;
    private $cities;
    private $states;
    private $domains;
    
    public function __construct()
    {
        $this->initializeData();
    }
    
    /**
     * Anonymize detected personal information
     */
    public function anonymize(array $detections): array
    {
        $anonymized = [];
        
        foreach ($detections as $detection) {
            $replacement = $this->generateReplacement($detection);
            
            $anonymized[] = [
                'original' => $detection,
                'replacement' => $replacement,
                'anonymized_text' => $replacement['text']
            ];
        }
        
        return $anonymized;
    }
    
    /**
     * Generate appropriate replacement for detected information
     */
    public function generateReplacement(array $detection): array
    {
        $type = $detection['type'];
        $original = $detection['text'];
        
        switch ($type) {
            case 'email':
                return $this->generateEmail($original);
                
            case 'phone':
                return $this->generatePhone($original);
                
            case 'ssn':
                return $this->generateSSN($original);
                
            case 'name':
                return $this->generateName($original);
                
            case 'address':
                return $this->generateAddress($original);
                
            case 'zip_code':
                return $this->generateZipCode($original);
                
            case 'credit_card':
                return $this->generateCreditCard($original);
                
            case 'account_number':
                return $this->generateAccountNumber($original);
                
            case 'routing_number':
                return $this->generateRoutingNumber($original);
                
            case 'date_of_birth':
                return $this->generateDateOfBirth($original);
                
            case 'drivers_license':
                return $this->generateDriversLicense($original);
                
            case 'bank_account':
                return $this->generateBankAccount($original);
                
            case 'tax_id':
                return $this->generateTaxId($original);
                
            default:
                return $this->generateGeneric($original);
        }
    }
    
    /**
     * Generate fake email address
     */
    private function generateEmail(string $original): array
    {
        $firstName = strtolower($this->getRandomFirstName());
        $lastName = strtolower($this->getRandomLastName());
        $domain = $this->getRandomDomain();
        
        $fakeEmail = $firstName . '.' . $lastName . '@' . $domain;
        
        return [
            'text' => $fakeEmail,
            'type' => 'email',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake phone number maintaining format
     */
    private function generatePhone(string $original): array
    {
        // Detect format and maintain it
        $format = $this->detectPhoneFormat($original);
        $areaCode = rand(200, 999);
        $exchange = rand(200, 999);
        $number = rand(1000, 9999);
        
        $fakePhone = $this->formatPhone($areaCode, $exchange, $number, $format);
        
        return [
            'text' => $fakePhone,
            'type' => 'phone',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake SSN maintaining format
     */
    private function generateSSN(string $original): array
    {
        $hasHyphens = strpos($original, '-') !== false;
        
        $area = rand(100, 899);
        $group = rand(10, 99);
        $serial = rand(1000, 9999);
        
        $fakeSSN = $hasHyphens ? 
            sprintf('%03d-%02d-%04d', $area, $group, $serial) :
            sprintf('%03d%02d%04d', $area, $group, $serial);
        
        return [
            'text' => $fakeSSN,
            'type' => 'ssn',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake name
     */
    private function generateName(string $original): array
    {
        $firstName = $this->getRandomFirstName();
        $lastName = $this->getRandomLastName();
        
        return [
            'text' => $firstName . ' ' . $lastName,
            'type' => 'name',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake address
     */
    private function generateAddress(string $original): array
    {
        $number = rand(100, 9999);
        $street = $this->getRandomStreet();
        $city = $this->getRandomCity();
        $state = $this->getRandomState();
        
        $fakeAddress = $number . ' ' . $street . ', ' . $city . ', ' . $state;
        
        return [
            'text' => $fakeAddress,
            'type' => 'address',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake ZIP code
     */
    private function generateZipCode(string $original): array
    {
        $hasExtension = strpos($original, '-') !== false;
        
        $zip = rand(10000, 99999);
        $extension = rand(1000, 9999);
        
        $fakeZip = $hasExtension ? $zip . '-' . $extension : (string)$zip;
        
        return [
            'text' => $fakeZip,
            'type' => 'zip_code',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake credit card number
     */
    private function generateCreditCard(string $original): array
    {
        $format = $this->detectCreditCardFormat($original);
        $fakeNumber = $this->generateValidCreditCardNumber();
        
        return [
            'text' => $this->formatCreditCard($fakeNumber, $format),
            'type' => 'credit_card',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake account number
     */
    private function generateAccountNumber(string $original): array
    {
        preg_match('/(\d+)/', $original, $matches);
        $length = strlen($matches[1] ?? '12345678');
        
        $fakeNumber = '';
        for ($i = 0; $i < $length; $i++) {
            $fakeNumber .= rand(0, 9);
        }
        
        $replacement = preg_replace('/\d+/', $fakeNumber, $original);
        
        return [
            'text' => $replacement,
            'type' => 'account_number',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake routing number
     */
    private function generateRoutingNumber(string $original): array
    {
        $fakeRouting = $this->generateValidRoutingNumber();
        $replacement = preg_replace('/\d{9}/', $fakeRouting, $original);
        
        return [
            'text' => $replacement,
            'type' => 'routing_number',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake date of birth
     */
    private function generateDateOfBirth(string $original): array
    {
        $format = $this->detectDateFormat($original);
        $year = rand(1950, 2000);
        $month = rand(1, 12);
        $day = rand(1, 28);
        
        $fakeDate = $this->formatDate($month, $day, $year, $format);
        
        return [
            'text' => $fakeDate,
            'type' => 'date_of_birth',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake driver's license
     */
    private function generateDriversLicense(string $original): array
    {
        $letters = substr(str_shuffle('ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 0, 2);
        $numbers = '';
        
        for ($i = 0; $i < 6; $i++) {
            $numbers .= rand(0, 9);
        }
        
        return [
            'text' => $letters . $numbers,
            'type' => 'drivers_license',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake bank account
     */
    private function generateBankAccount(string $original): array
    {
        preg_match('/(\d+)/', $original, $matches);
        $length = strlen($matches[1] ?? '123456789');
        
        $fakeNumber = '';
        for ($i = 0; $i < $length; $i++) {
            $fakeNumber .= rand(0, 9);
        }
        
        $replacement = preg_replace('/\d+/', $fakeNumber, $original);
        
        return [
            'text' => $replacement,
            'type' => 'bank_account',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate fake tax ID
     */
    private function generateTaxId(string $original): array
    {
        $fakeTaxId = rand(10, 99) . '-' . rand(1000000, 9999999);
        $replacement = preg_replace('/\d{2}-\d{7}/', $fakeTaxId, $original);
        
        return [
            'text' => $replacement,
            'type' => 'tax_id',
            'preserve_format' => true
        ];
    }
    
    /**
     * Generate generic replacement
     */
    private function generateGeneric(string $original): array
    {
        return [
            'text' => '[REDACTED]',
            'type' => 'generic',
            'preserve_format' => false
        ];
    }
    
    // Helper methods
    
    private function detectPhoneFormat(string $phone): string
    {
        if (preg_match('/\(\d{3}\)\s\d{3}-\d{4}/', $phone)) return '(xxx) xxx-xxxx';
        if (preg_match('/\d{3}-\d{3}-\d{4}/', $phone)) return 'xxx-xxx-xxxx';
        if (preg_match('/\d{3}\.\d{3}\.\d{4}/', $phone)) return 'xxx.xxx.xxxx';
        return 'xxxxxxxxxx';
    }
    
    private function formatPhone(int $area, int $exchange, int $number, string $format): string
    {
        switch ($format) {
            case '(xxx) xxx-xxxx':
                return sprintf('(%03d) %03d-%04d', $area, $exchange, $number);
            case 'xxx-xxx-xxxx':
                return sprintf('%03d-%03d-%04d', $area, $exchange, $number);
            case 'xxx.xxx.xxxx':
                return sprintf('%03d.%03d.%04d', $area, $exchange, $number);
            default:
                return sprintf('%03d%03d%04d', $area, $exchange, $number);
        }
    }
    
    private function detectCreditCardFormat(string $card): string
    {
        if (strpos($card, ' ') !== false) return 'spaced';
        if (strpos($card, '-') !== false) return 'hyphenated';
        return 'continuous';
    }
    
    private function formatCreditCard(string $number, string $format): string
    {
        switch ($format) {
            case 'spaced':
                return chunk_split($number, 4, ' ');
            case 'hyphenated':
                return chunk_split($number, 4, '-');
            default:
                return $number;
        }
    }
    
    private function generateValidCreditCardNumber(): string
    {
        $prefix = '4'; // Visa prefix
        $length = 16;
        
        $number = $prefix . str_pad(rand(0, pow(10, $length - 2) - 1), $length - 1, '0', STR_PAD_LEFT);
        
        // Apply Luhn algorithm
        $sum = 0;
        for ($i = 0; $i < $length - 1; $i++) {
            $digit = $number[$i];
            if ($i % 2 === 0) {
                $digit *= 2;
                if ($digit > 9) $digit -= 9;
            }
            $sum += $digit;
        }
        
        $checkDigit = (10 - ($sum % 10)) % 10;
        return substr($number, 0, -1) . $checkDigit;
    }
    
    private function generateValidRoutingNumber(): string
    {
        $routing = '0' . str_pad(rand(10000000, 99999999), 8, '0', STR_PAD_LEFT);
        
        // Apply routing number checksum algorithm
        $sum = 3 * ($routing[0] + $routing[3] + $routing[6]) +
               7 * ($routing[1] + $routing[4] + $routing[7]) +
               1 * ($routing[2] + $routing[5]);
               
        $checkDigit = (10 - ($sum % 10)) % 10;
        return substr($routing, 0, -1) . $checkDigit;
    }
    
    private function detectDateFormat(string $date): string
    {
        if (preg_match('/\d{1,2}\/\d{1,2}\/\d{4}/', $date)) return 'mm/dd/yyyy';
        if (preg_match('/\d{1,2}-\d{1,2}-\d{4}/', $date)) return 'mm-dd-yyyy';
        if (preg_match('/\d{4}\/\d{1,2}\/\d{1,2}/', $date)) return 'yyyy/mm/dd';
        if (preg_match('/\d{4}-\d{1,2}-\d{1,2}/', $date)) return 'yyyy-mm-dd';
        return 'mm/dd/yyyy';
    }
    
    private function formatDate(int $month, int $day, int $year, string $format): string
    {
        switch ($format) {
            case 'mm/dd/yyyy':
                return sprintf('%02d/%02d/%04d', $month, $day, $year);
            case 'mm-dd-yyyy':
                return sprintf('%02d-%02d-%04d', $month, $day, $year);
            case 'yyyy/mm/dd':
                return sprintf('%04d/%02d/%02d', $year, $month, $day);
            case 'yyyy-mm-dd':
                return sprintf('%04d-%02d-%02d', $year, $month, $day);
            default:
                return sprintf('%02d/%02d/%04d', $month, $day, $year);
        }
    }
    
    private function getRandomFirstName(): string
    {
        return $this->firstNames[array_rand($this->firstNames)];
    }
    
    private function getRandomLastName(): string
    {
        return $this->lastNames[array_rand($this->lastNames)];
    }
    
    private function getRandomStreet(): string
    {
        return $this->streets[array_rand($this->streets)];
    }
    
    private function getRandomCity(): string
    {
        return $this->cities[array_rand($this->cities)];
    }
    
    private function getRandomState(): string
    {
        return $this->states[array_rand($this->states)];
    }
    
    private function getRandomDomain(): string
    {
        return $this->domains[array_rand($this->domains)];
    }
    
    /**
     * Initialize fake data pools
     */
    private function initializeData(): void
    {
        $this->firstNames = [
            'James', 'Mary', 'John', 'Patricia', 'Robert', 'Jennifer', 'Michael', 'Linda',
            'David', 'Elizabeth', 'William', 'Barbara', 'Richard', 'Susan', 'Joseph', 'Jessica',
            'Thomas', 'Sarah', 'Christopher', 'Karen', 'Charles', 'Helen', 'Daniel', 'Nancy',
            'Matthew', 'Betty', 'Anthony', 'Dorothy', 'Mark', 'Lisa', 'Donald', 'Sandra',
            'Steven', 'Donna', 'Paul', 'Carol', 'Andrew', 'Ruth', 'Joshua', 'Sharon'
        ];
        
        $this->lastNames = [
            'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis',
            'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson',
            'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin', 'Lee', 'Perez', 'Thompson',
            'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson'
        ];
        
        $this->streets = [
            'Main St', 'Oak Ave', 'Pine Rd', 'Maple Dr', 'Cedar Ln', 'Elm St', 'Park Ave',
            'First St', 'Second St', 'Third St', 'Fourth St', 'Fifth St', 'Washington St',
            'Lincoln Ave', 'Jefferson Rd', 'Adams Dr', 'Madison Ln', 'Monroe St'
        ];
        
        $this->cities = [
            'Springfield', 'Franklin', 'Georgetown', 'Clinton', 'Fairview', 'Salem',
            'Madison', 'Washington', 'Oakland', 'Bristol', 'Riverside', 'Marion'
        ];
        
        $this->states = [
            'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI', 'ID',
            'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD', 'MA', 'MI', 'MN', 'MS',
            'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC', 'ND', 'OH', 'OK',
            'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY'
        ];
        
        $this->domains = [
            'example.com', 'test.org', 'sample.net', 'demo.com', 'fake.org',
            'placeholder.net', 'dummy.com', 'mock.org', 'bogus.net', 'temp.com'
        ];
    }
}