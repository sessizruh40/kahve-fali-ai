"""
Kahve Falı AI - Production Backend
Google Gemini 2.5 Flash ile Türkçe kahve falı analizi
Strict JSON validation for coffee cup images
"""
from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import base64
from io import BytesIO
from PIL import Image
import google.generativeai as genai
import json

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'kahve_fali_db')
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable is required")

# Initialize Gemini
genai.configure(api_key=GEMINI_API_KEY)

# MongoDB connection
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

# Create the main app
app = FastAPI(
    title="Kahve Falı AI API",
    description="Google Gemini 2.5 Flash ile Türkçe kahve falı analizi",
    version="1.0.0"
)

# Create API router
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Pydantic Models
class ImageValidationResult(BaseModel):
    """Structured response for image validation from Gemini"""
    isCoffeeCup: bool = Field(..., description="Is this a coffee cup?")
    isFortuneCupSuitable: bool = Field(..., description="Is it suitable for fortune reading?")
    containsCoffeeGrounds: bool = Field(..., description="Can see coffee grounds/residue?")
    interiorVisible: bool = Field(..., description="Is the interior of cup visible?")
    imageQualityOk: bool = Field(..., description="Is image quality acceptable?")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0-1")
    reason: str = Field(..., description="Brief reason for the decision")
    rejectionMessage: Optional[str] = Field(None, description="User-friendly rejection message in Turkish")


class ImageValidationRequest(BaseModel):
    """Request model for image validation"""
    image_base64: str = Field(..., description="Base64 encoded image to validate")


class ImageValidationResponse(BaseModel):
    """Response model for validation endpoint"""
    isValid: bool
    validation: ImageValidationResult


class FortuneRequest(BaseModel):
    """Request model for fortune analysis"""
    image_base64: str = Field(..., description="Base64 encoded coffee cup image")

    
class FortuneResponse(BaseModel):
    """Response model for fortune analysis"""
    id: str
    fortune_text: str
    image_base64: str
    created_at: datetime


# Helper Functions
def validate_and_process_image(base64_image: str) -> Image.Image:
    """
    Validate and process base64 image
    Returns PIL Image object
    """
    try:
        # Remove data URL prefix if present
        if ',' in base64_image:
            base64_image = base64_image.split(',')[1]
        
        # Decode base64
        image_data = base64.b64decode(base64_image)
        
        # Open with PIL
        image = Image.open(BytesIO(image_data))
        
        # Validate format
        if image.format not in ['JPEG', 'PNG', 'WEBP']:
            raise ValueError(f"Desteklenmeyen görsel formatı: {image.format}. Lütfen JPEG, PNG veya WEBP kullanın.")
        
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        logger.info(f"Image processed successfully: {image.size}, {image.format}")
        return image
        
    except Exception as e:
        logger.error(f"Image processing error: {str(e)}")
        raise HTTPException(
            status_code=400, 
            detail="Görsel yüklenirken hata oluştu. Lütfen başka bir fotoğraf deneyin."
        )


async def validate_coffee_cup_image(image: Image.Image) -> ImageValidationResult:
    """
    Validate if the image is a valid coffee cup for fortune reading
    Uses Gemini with structured JSON output - optimized for lower false negatives
    """
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        validation_prompt = """Sen bir görsel doğrulama sistemisin. Bu görseli analiz et ve Türk kahve falı için uygun olup olmadığını değerlendir.

ÖNEMLİ: Gerçek kahve fincanı görsellerini KABUL ETMEYE öncelik ver. Sadece kesinlikle alakasız görselleri reddet.

DEĞERLENDİRME KRİTERLERİ:

1. isCoffeeCup: Görselde bir kahve fincanı veya Türk kahvesi fincanı var mı?
   - Fincan, espresso bardağı, Türk kahvesi fincanı = true
   - Çay bardağı, su bardağı, kupa = belirsizse bile fincan gibi görünüyorsa true ver
   
2. interiorVisible: Fincanın iç kısmı en azından kısmen görünüyor mu?
   - Yukarıdan, yandan açılı veya kısmen görünüyorsa = true
   - Tamamen dışarıdan çekilmiş, içi hiç görünmüyorsa = false

3. containsCoffeeGrounds: Kahve tortusu/telve izleri var mı?
   - Az, orta veya çok telve görünüyorsa = true
   - Hafif lekeler veya kalıntılar bile = true
   - Fincan tamamen temiz ve boş = false

4. imageQualityOk: Görsel fal yorumu için yeterince anlaşılır mı?
   - Normal kalite, hafif bulanık, düşük ışık = true (tolere et)
   - Tamamen karanlık veya aşırı bulanık = false

5. isFortuneCupSuitable: Genel olarak fal bakmaya uygun mu?
   - Fincan + biraz telve görünüyorsa = true
   - Şüpheliysen kullanıcı lehine karar ver = true

SADECE BUNLARI KESİNLİKLE REDDET:
- İnsan yüzü, selfie, portre fotoğrafları
- Manzara, doğa, hayvan fotoğrafları
- Yemek tabağı, pizza, hamburger vs.
- Belge, ekran görüntüsü, yazı
- Tamamen siyah veya beyaz görsel
- Araba, bina, nesne (fincan dışı)

TOLERANSLI OL:
- Açı farklı olsa bile fincan görünüyorsa KABUL ET
- Telve az görünse bile KABUL ET
- Işık düşük olsa bile anlaşılıyorsa KABUL ET
- Fincan kenarları görünmese bile iç kısım görünüyorsa KABUL ET

CONFIDENCE PUANLAMASI:
- 0.9-1.0: Mükemmel kahve fincanı, net telve
- 0.7-0.9: İyi fincan görseli, telve görünüyor
- 0.5-0.7: Kabul edilebilir, fincan ve biraz telve var
- 0.3-0.5: Belirsiz ama muhtemelen fincan
- 0.0-0.3: Kesinlikle kahve fincanı değil

JSON FORMATI:
{
  "isCoffeeCup": true/false,
  "isFortuneCupSuitable": true/false,
  "containsCoffeeGrounds": true/false,
  "interiorVisible": true/false,
  "imageQualityOk": true/false,
  "confidence": 0.0-1.0,
  "reason": "Kısa açıklama",
  "rejectionMessage": "Sadece red durumunda Türkçe mesaj, aksi halde null"
}

RED MESAJI ÖRNEKLER (sadece gerçekten red gerekiyorsa):
- "Bu görsel bir kahve fincanı değil. Lütfen Türk kahvesi içilmiş bir fincanın fotoğrafını yükleyin."
- "Fincanın içi görünmüyor. Lütfen fincanın içini görecek şekilde çekin."

SADECE JSON DÖNDÜR."""

        response = model.generate_content([validation_prompt, image])
        
        if not response or not response.text:
            logger.error("Empty response from Gemini validation")
            # Return a default failed validation
            return ImageValidationResult(
                isCoffeeCup=False,
                isFortuneCupSuitable=False,
                containsCoffeeGrounds=False,
                interiorVisible=False,
                imageQualityOk=False,
                confidence=0.0,
                reason="Görsel doğrulama başarısız",
                rejectionMessage="Görsel doğrulanamadı. Lütfen tekrar deneyin."
            )
        
        # Parse JSON response
        response_text = response.text.strip()
        
        # Remove markdown code blocks if present
        if response_text.startswith('```'):
            lines = response_text.split('\n')
            # Remove first and last lines (```json and ```)
            response_text = '\n'.join(lines[1:-1] if lines[-1] == '```' else lines[1:])
        
        logger.info(f"Validation response: {response_text[:200]}")
        
        try:
            validation_data = json.loads(response_text)
            return ImageValidationResult(**validation_data)
        except json.JSONDecodeError as je:
            logger.error(f"JSON parse error: {je}, response: {response_text[:300]}")
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
            if json_match:
                try:
                    validation_data = json.loads(json_match.group())
                    return ImageValidationResult(**validation_data)
                except:
                    pass
            
            # Return default failed validation
            return ImageValidationResult(
                isCoffeeCup=False,
                isFortuneCupSuitable=False,
                containsCoffeeGrounds=False,
                interiorVisible=False,
                imageQualityOk=False,
                confidence=0.0,
                reason="JSON ayrıştırma hatası",
                rejectionMessage="Görsel analiz edilemedi. Lütfen farklı bir fotoğraf deneyin."
            )
            
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        return ImageValidationResult(
            isCoffeeCup=False,
            isFortuneCupSuitable=False,
            containsCoffeeGrounds=False,
            interiorVisible=False,
            imageQualityOk=False,
            confidence=0.0,
            reason=f"Doğrulama hatası: {str(e)}",
            rejectionMessage="Görsel doğrulanırken bir hata oluştu. Lütfen tekrar deneyin."
        )


async def analyze_fortune_with_gemini(image: Image.Image) -> str:
    """
    Analyze coffee cup image with Gemini 2.5 Flash
    Returns Turkish fortune reading
    """
    max_retries = 2
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            # Initialize Gemini model (using stable production model)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # Fortune telling prompt (no validation needed here, already validated)
            prompt = """Sen geleneksel Türk kahve falı yorumcususun. Fincan içindeki şekilleri dikkatle analiz edip, geleneksel mistik tarzla modern pozitif yaklaşımı harmanlayarak detaylı Türkçe fal yorumları yaparsın.
            
ÖNEMLİ: Yanıtını SADECE düz metin olarak ver. JSON, kod bloğu veya özel format kullanma.

Yorum yaparken:
- Fincan içindeki şekilleri detaylıca tanımla (kuş, kalp, çiçek, yol, vb.)
- Her şeklin geleneksel anlamını açıkla
- Geçmiş, şimdi ve gelecek ile ilgili yorumlar yap
- Aşk, iş, sağlık, aile konularında yorumlar ekle
- Pozitif ve umut verici bir ton kullan
- Türkçe karakterleri doğru kullan (ş, ğ, ı, ö, ü, ç)

Yanıtını şu formatta ver:

🔮 KAHVE FALI YORUMU

📸 FİNCAN ANALİZİ:
[Fincan içinde gördüğün şekilleri detaylı anlat]

⏮️ GEÇMİŞ:
[Geçmişle ilgili yorumlar]

⏸️ ŞİMDİ:
[Şimdiki zamanla ilgili yorumlar]

⏭️ GELECEK:
[Gelecekle ilgili yorumlar]

💝 AŞK VE İLİŞKİLER:
[Aşk hayatı ile ilgili yorumlar]

💼 İŞ VE KARİYER:
[İş hayatı ile ilgili yorumlar]

🌟 GENEL YORUM:
[Genel değerlendirme ve tavsiyeler]

Bu kahve fincanını analiz et ve detaylı fal yorumu yap."""
            
            # Generate fortune reading
            response = model.generate_content([prompt, image])
            
            if not response or not response.text:
                logger.warning(f"Empty response from Gemini API (attempt {retry_count + 1}/{max_retries})")
                retry_count += 1
                continue
            
            fortune_text = response.text.strip()
            
            # Validate response - make sure it's not JSON or code
            if fortune_text.startswith('{') or fortune_text.startswith('['):
                logger.warning(f"Gemini returned JSON format (attempt {retry_count + 1}/{max_retries})")
                retry_count += 1
                continue
                
            if fortune_text.startswith('```'):
                logger.warning(f"Gemini returned code block (attempt {retry_count + 1}/{max_retries})")
                # Try to extract text from code block
                lines = fortune_text.split('\n')
                if len(lines) > 2:
                    fortune_text = '\n'.join(lines[1:-1]).strip()
            
            # Make sure we have substantial content
            if len(fortune_text) < 200:
                logger.warning(f"Response too short: {len(fortune_text)} chars (attempt {retry_count + 1}/{max_retries})")
                retry_count += 1
                continue
            
            logger.info(f"Fortune generated successfully: {len(fortune_text)} characters")
            return fortune_text
            
        except Exception as e:
            logger.error(f"Gemini API error (attempt {retry_count + 1}/{max_retries}): {str(e)}")
            retry_count += 1
            if retry_count >= max_retries:
                raise HTTPException(
                    status_code=500, 
                    detail="Fal yorumu oluşturulamadı. Lütfen birkaç saniye sonra tekrar deneyin."
                )
    
    # If we exhausted retries
    raise HTTPException(
        status_code=500, 
        detail="Fal analizi tamamlanamadı. Lütfen farklı bir fotoğraf deneyin veya birkaç saniye sonra tekrar deneyin."
    )


# API Endpoints
@api_router.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Kahve Falı AI - Backend API",
        "version": "1.0.0",
        "status": "healthy"
    }


@api_router.post("/validate", response_model=ImageValidationResponse)
async def validate_image(request: ImageValidationRequest):
    """
    Validate if the image is suitable for coffee cup fortune reading
    
    - **image_base64**: Base64 encoded image to validate
    
    Returns validation result with detailed feedback
    """
    try:
        logger.info("Image validation request received")
        
        # Process image
        image = validate_and_process_image(request.image_base64)
        
        # Validate with Gemini
        validation_result = await validate_coffee_cup_image(image)
        
        # Determine if valid for fortune reading - RELAXED VALIDATION
        # Use weighted scoring instead of strict AND conditions
        score = 0
        max_score = 5
        
        # Primary condition: Must be a coffee cup (weight: 2)
        if validation_result.isCoffeeCup:
            score += 2
        
        # Secondary conditions (weight: 1 each)
        if validation_result.interiorVisible:
            score += 1
        if validation_result.containsCoffeeGrounds:
            score += 1
        if validation_result.imageQualityOk:
            score += 0.5
        if validation_result.isFortuneCupSuitable:
            score += 0.5
        
        # Confidence boost
        if validation_result.confidence >= 0.5:
            score += 0.5
        
        # Valid if: coffee cup detected AND score >= 3 (out of 5.5 possible)
        # OR confidence is very high (>= 0.7) and it looks like a cup
        is_valid = (
            (validation_result.isCoffeeCup and score >= 3) or
            (validation_result.isCoffeeCup and validation_result.confidence >= 0.7) or
            (validation_result.isFortuneCupSuitable and validation_result.confidence >= 0.6)
        )
        
        logger.info(f"Validation result: isValid={is_valid}, score={score}/{max_score}, confidence={validation_result.confidence}")
        
        return ImageValidationResponse(
            isValid=is_valid,
            validation=validation_result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Görsel doğrulanırken hata: {str(e)}"
        )


@api_router.post("/fortune", response_model=FortuneResponse)
async def create_fortune(request: FortuneRequest):
    """
    Analyze coffee cup image and generate Turkish fortune reading
    Includes automatic validation step
    
    - **image_base64**: Base64 encoded coffee cup image (JPEG/PNG/WEBP)
    
    Returns fortune reading with ID and timestamp
    """
    try:
        logger.info("Fortune analysis request received")
        
        # Validate and process image
        image = validate_and_process_image(request.image_base64)
        
        # First validate the image
        validation_result = await validate_coffee_cup_image(image)
        
        # Check if valid for fortune reading - RELAXED VALIDATION
        # Use weighted scoring instead of strict AND conditions
        score = 0
        
        # Primary condition: Must be a coffee cup (weight: 2)
        if validation_result.isCoffeeCup:
            score += 2
        
        # Secondary conditions (weight: 1 each)
        if validation_result.interiorVisible:
            score += 1
        if validation_result.containsCoffeeGrounds:
            score += 1
        if validation_result.imageQualityOk:
            score += 0.5
        if validation_result.isFortuneCupSuitable:
            score += 0.5
        
        # Confidence boost
        if validation_result.confidence >= 0.5:
            score += 0.5
        
        # Valid if: coffee cup detected AND score >= 3
        # OR confidence is very high (>= 0.7) and it looks like a cup
        is_valid = (
            (validation_result.isCoffeeCup and score >= 3) or
            (validation_result.isCoffeeCup and validation_result.confidence >= 0.7) or
            (validation_result.isFortuneCupSuitable and validation_result.confidence >= 0.6)
        )
        
        logger.info(f"Fortune validation: isValid={is_valid}, score={score}, confidence={validation_result.confidence}")
        
        if not is_valid:
            # Return the rejection message
            rejection_msg = validation_result.rejectionMessage or "Bu görsel kahve falı için uygun değil. Lütfen kahve içilmiş bir fincanın iç kısmının fotoğrafını yükleyin."
            raise HTTPException(
                status_code=400,
                detail=rejection_msg
            )
        
        # Analyze with Gemini
        fortune_text = await analyze_fortune_with_gemini(image)
        
        # Create fortune document
        fortune_id = str(uuid.uuid4())
        fortune_doc = {
            "id": fortune_id,
            "fortune_text": fortune_text,
            "image_base64": request.image_base64,
            "created_at": datetime.utcnow()
        }
        
        # Save to MongoDB
        await db.fortunes.insert_one(fortune_doc)
        logger.info(f"Fortune saved to database: {fortune_id}")
        
        return FortuneResponse(**fortune_doc)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Fortune creation error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Fal oluşturulurken hata: {str(e)}"
        )


# Include router in main app
app.include_router(api_router)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],  # In production, specify exact origins
    allow_methods=["*"],
    allow_headers=["*"],
)


# Lifecycle events
@app.on_event("startup")
async def startup_event():
    """Application startup"""
    logger.info("🚀 Kahve Falı AI Backend started")
    logger.info(f"📊 Database: {DB_NAME}")
    logger.info(f"🤖 AI Model: Gemini 2.5 Flash")


@app.on_event("shutdown")
async def shutdown_db_client():
    """Cleanup on shutdown"""
    client.close()
    logger.info("💤 Backend shutdown complete")
