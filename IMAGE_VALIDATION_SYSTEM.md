# 🎯 GÖRSEL DOĞRULAMA SİSTEMİ - Implementation Guide

## Backend Implementation (Yapılacak)

### 1. Validation Function
```python
async def validate_coffee_cup_image(image: Image.Image) -> ImageValidationResponse:
    """
    Validates if image is suitable for coffee fortune reading
    Uses Gemini with structured JSON output
    """
    try:
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        prompt = """Analyze this image for coffee fortune reading suitability.

You MUST return ONLY valid JSON in this EXACT format:
{
  "isCoffeeCup": boolean,
  "isFortuneCupSuitable": boolean,
  "containsCoffeeGrounds": boolean,
  "interiorVisible": boolean,
  "imageQualityOk": boolean,
  "confidence": number (0.0-1.0),
  "reason": "brief English reason",
  "rejectionMessage": "Turkish user message or null"
}

STRICT RULES:
1. isCoffeeCup: true ONLY if there's an actual coffee/tea cup
2. isFortuneCupSuitable: true ONLY if interior is visible AND suitable for fortune reading
3. containsCoffeeGrounds: true ONLY if coffee residue/grounds clearly visible
4. interiorVisible: true ONLY if cup interior is clearly visible
5. imageQualityOk: true ONLY if image is sharp, well-lit, focused
6. confidence: your confidence level 0.0-1.0
7. rejectionMessage: Turkish message explaining why rejected, or null if accepted

REJECT these:
- Selfies, people, animals
- Food, meals, plates (unless coffee cup)
- Landscapes, buildings, cars
- Screenshots, documents, text
- Empty cups with no grounds
- Cups photographed from outside only
- Blurry or dark images

ACCEPT only:
- Turkish coffee cup interior visible
- Clear coffee grounds/residue visible
- Good lighting and focus
- Suitable angle showing interior

Return ONLY the JSON, no extra text."""

        response = model.generate_content(
            [prompt, image],
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json"
            )
        )
        
        # Parse JSON response
        result = json.loads(response.text)
        
        # Create validated response
        validation = ImageValidationResponse(**result)
        
        logger.info(f"Image validation: {validation.dict()}")
        return validation
        
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        # Return safe defaults on error
        return ImageValidationResponse(
            isCoffeeCup=False,
            isFortuneCupSuitable=False,
            containsCoffeeGrounds=False,
            interiorVisible=False,
            imageQualityOk=False,
            confidence=0.0,
            reason="Validation error occurred",
            rejectionMessage="Görsel doğrulanamadı. Lütfen başka bir fotoğraf deneyin."
        )
```

### 2. Validation Endpoint
```python
@api_router.post("/validate-image", response_model=ImageValidationResponse)
async def validate_image(request: ImageValidationRequest):
    """
    Validate if image is suitable for coffee fortune reading
    
    Returns structured validation result with confidence score
    """
    try:
        logger.info("Image validation request received")
        
        # Process image
        image = validate_and_process_image(request.image_base64)
        
        # Validate with Gemini
        validation = await validate_coffee_cup_image(image)
        
        # Check confidence threshold
        if validation.confidence < 0.70:
            validation.isFortuneCupSuitable = False
            validation.rejectionMessage = "Görsel kalitesi yeterli değil. Lütfen daha net bir fotoğraf yükleyin."
        
        return validation
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Validation endpoint error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Görsel doğrulama sırasında hata oluştu."
        )
```

---

## Frontend Implementation (Yapılacak)

### 1. Validation Service
```typescript
// services/ImageValidationService.ts
export interface ValidationResult {
  isCoffeeCup: boolean;
  isFortuneCupSuitable: boolean;
  containsCoffeeGrounds: boolean;
  interiorVisible: boolean;
  imageQualityOk: boolean;
  confidence: number;
  reason: string;
  rejectionMessage?: string;
}

export const validateImage = async (
  base64Image: string,
  backendUrl: string
): Promise<ValidationResult> => {
  const response = await fetch(`${backendUrl}/api/validate-image`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ image_base64: base64Image }),
  });

  if (!response.ok) {
    throw new Error('Validation failed');
  }

  return await response.json();
};
```

### 2. Update index.tsx Flow
```typescript
// New state
const [validating, setValidating] = useState(false);
const [validationError, setValidationError] = useState<string | null>(null);

// After image selection
const handleImageSelected = async (base64Image: string) => {
  setValidating(true);
  setValidationError(null);
  
  try {
    // Validate image first
    const validation = await validateImage(base64Image, BACKEND_URL);
    
    // Check if suitable
    if (!validation.isFortuneCupSuitable) {
      // Show rejection message
      Alert.alert(
        'Uygun Görsel Değil',
        validation.rejectionMessage || 'Lütfen kahve fincanının iç kısmını gösteren bir fotoğraf yükleyin.',
        [{ text: 'Tamam', onPress: () => setSelectedImage(null) }]
      );
      return;
    }
    
    // Check specific reasons
    if (!validation.containsCoffeeGrounds) {
      Alert.alert(
        'Kahve Tortusu Yok',
        'Fincan içinde kahve tortusu görünmüyor. Lütfen kahve içilmiş bir fincan fotoğrafı yükleyin.'
      );
      return;
    }
    
    if (!validation.interiorVisible) {
      Alert.alert(
        'Fincan İçi Görünmüyor',
        'Fincanın iç kısmı net görünmüyor. Lütfen fincanı yukarıdan çekerek iç kısmını gösterin.'
      );
      return;
    }
    
    if (!validation.imageQualityOk) {
      Alert.alert(
        'Görsel Kalitesi Düşük',
        'Fotoğraf bulanık veya karanlık. Lütfen daha aydınlık ve net bir fotoğraf çekin.'
      );
      return;
    }
    
    // All checks passed - proceed with fortune
    setSelectedImage(base64Image);
    
  } catch (error) {
    Alert.alert('Hata', 'Görsel kontrol edilirken bir hata oluştu.');
  } finally {
    setValidating(false);
  }
};
```

### 3. UI States
```typescript
// Validating state
{validating && (
  <View style={styles.validatingContainer}>
    <ActivityIndicator size="large" color="#8B4513" />
    <Text style={styles.validatingText}>Görsel kontrol ediliyor...</Text>
    <Text style={styles.validatingSubtext}>
      Fotoğrafın kahve falı için uygun olup olmadığı kontrol ediliyor
    </Text>
  </View>
)}

// Validation error
{validationError && (
  <View style={styles.errorContainer}>
    <Ionicons name="alert-circle" size={48} color="#FF6B6B" />
    <Text style={styles.errorText}>{validationError}</Text>
    <TouchableOpacity 
      style={styles.retryButton}
      onPress={() => {
        setValidationError(null);
        setSelectedImage(null);
      }}
    >
      <Text style={styles.retryButtonText}>Yeni Fotoğraf Yükle</Text>
    </TouchableOpacity>
  </View>
)}
```

---

## Decision Tree

```
User uploads image
    ↓
Optimize/resize (processImage)
    ↓
POST /api/validate-image
    ↓
Gemini analyzes → Returns JSON
    ↓
confidence < 0.70? 
    YES → Reject with quality message
    NO  → Continue
    ↓
isCoffeeCup = false?
    YES → Reject: "Bu kahve fincanı değil"
    NO  → Continue
    ↓
isFortuneCupSuitable = false?
    YES → Reject: "Fal için uygun değil"
    NO  → Continue
    ↓
containsCoffeeGrounds = false?
    YES → Reject: "Kahve tortusu yok"
    NO  → Continue
    ↓
interiorVisible = false?
    YES → Reject: "Fincan içi görünmüyor"
    NO  → Continue
    ↓
imageQualityOk = false?
    YES → Reject: "Görsel kalitesi düşük"
    NO  → Continue
    ↓
✅ ALL PASSED
    ↓
Proceed to fortune analysis
```

---

## Rejection Messages (Turkish)

```typescript
const REJECTION_MESSAGES = {
  notCoffeeCup: "Bu bir kahve fincanı değil. Lütfen kahve fincanınızın fotoğrafını yükleyin.",
  notSuitable: "Bu görsel fal bakmak için uygun değil. Lütfen fincanın iç kısmını gösteren bir fotoğraf yükleyin.",
  noGrounds: "Fincan içinde kahve tortusu görünmüyor. Lütfen kahve içilmiş bir fincan fotoğrafı yükleyin.",
  interiorNotVisible: "Fincanın iç kısmı net görünmüyor. Lütfen fincanı yukarıdan çekerek iç kısmını gösterin.",
  poorQuality: "Fotoğraf bulanık veya karanlık. Lütfen daha aydınlık ve net bir fotoğraf çekin.",
  lowConfidence: "Görsel kalitesi yeterli değil. Lütfen daha net bir fotoğraf yükleyin."
};
```

---

## Testing Scenarios

1. ✅ Valid coffee cup with grounds → ACCEPT
2. ❌ Empty coffee cup → REJECT (no grounds)
3. ❌ Coffee cup from outside → REJECT (interior not visible)
4. ❌ Selfie → REJECT (not coffee cup)
5. ❌ Food photo → REJECT (not coffee cup)
6. ❌ Blurry image → REJECT (quality)
7. ❌ Dark image → REJECT (quality)
8. ❌ Screenshot → REJECT (not real photo)

---

DEVAM EDİYORUM...
