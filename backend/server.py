"""
Kahve Falı AI - Production Backend
Google Gemini 2.0 Flash ile Türkçe kahve falı analizi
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
    description="Google Gemini 2.0 Flash ile Türkçe kahve falı analizi",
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
class ImageValidationRequest(BaseModel):
    """Request model for image validation"""
    image_base64: str = Field(..., description="Base64 encoded image to validate")


class ImageValidationResponse(BaseModel):
    """Structured response for image validation"""
    isCoffeeCup: bool = Field(..., description="Is this a coffee cup?")
    isFortuneCupSuitable: bool = Field(..., description="Is it suitable for fortune reading?")
    containsCoffeeGrounds: bool = Field(..., description="Can see coffee grounds/residue?")
    interiorVisible: bool = Field(..., description="Is the interior of cup visible?")
    imageQualityOk: bool = Field(..., description="Is image quality acceptable?")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0-1")
    reason: str = Field(..., description="Brief reason for the decision")
    rejectionMessage: Optional[str] = Field(None, description="User-friendly rejection message in Turkish")


class FortuneRequest(BaseModel):
    """Request model for fortune analysis"""
    image_base64: str = Field(..., description="Base64 encoded coffee cup image")

    
class FortuneResponse(BaseModel):
    """Response model for fortune analysis"""
    id: str
    fortune_text: str
    image_base64: str
    created_at: datetime
    
    
class FortuneHistory(BaseModel):
    """Fortune history model"""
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
            
            # System prompt with coffee cup validation
            prompt = """Sen geleneksel Türk kahve falı yorumcususun. 
            
            ⚠️ ÇOK ÖNEMLİ - ÖNCE GÖRSEL KONTROLÜ YAP:
            1. Bu görselde bir KAHVE FINCANI var mı kontrol et
            2. Fincan içinde kahve tortusu/kalıntısı var mı kontrol et
            3. Eğer görsel kahve fincanı DEĞİLSE, kesinlikle şu cevabı ver:
               "NOT_COFFEE_CUP: Bu görsel bir kahve fincanı değil. Lütfen kahve fincanınızın fotoğrafını yükleyin."
            4. Eğer fincan içi boşsa veya kahve tortusu yoksa, şu cevabı ver:
               "EMPTY_CUP: Fincan içinde kahve tortusu görünmüyor. Lütfen kahve içilmiş ve tortusu kalmış bir fincan fotoğrafı yükleyin."
            5. SADECE gerçek bir kahve fincanı görseli ise fal yorumu yap.
            
            Fincan içindeki şekilleri dikkatle analiz edip, geleneksel mistik tarzla modern pozitif yaklaşımı harmanlayarak detaylı Türkçe fal yorumları yaparsın.
            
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
            
            💝 AŞIK VE İLİŞKİLER:
            [Aşk hayatı ile ilgili yorumlar]
            
            💼 İŞ VE KARİYER:
            [İş hayatı ile ilgili yorumlar]
            
            🌟 GENEL YORUM:
            [Genel değerlendirme ve tavsiyeler]
            
            Bu görseli analiz et. Önce kahve fincanı olup olmadığını kontrol et, sonra fal yorumu yap."""
            
            # Generate fortune reading
            response = model.generate_content([prompt, image])
            
            if not response or not response.text:
                logger.warning(f"Empty response from Gemini API (attempt {retry_count + 1}/{max_retries})")
                retry_count += 1
                continue
            
            fortune_text = response.text.strip()
            
            # Check if image is not a coffee cup
            if "NOT_COFFEE_CUP:" in fortune_text:
                logger.warning("Image is not a coffee cup")
                raise HTTPException(
                    status_code=400,
                    detail="Bu görsel bir kahve fincanı değil. Lütfen kahve fincanınızın fotoğrafını yükleyin."
                )
            
            # Check if cup is empty
            if "EMPTY_CUP:" in fortune_text:
                logger.warning("Coffee cup is empty")
                raise HTTPException(
                    status_code=400,
                    detail="Fincan içinde kahve tortusu görünmüyor. Lütfen kahve içilmiş ve tortusu kalmış bir fincan fotoğrafı yükleyin."
                )
            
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
            
            # Make sure we have substantial content (skip check if it's a validation error)
            if len(fortune_text) < 200 and "NOT_COFFEE_CUP:" not in fortune_text and "EMPTY_CUP:" not in fortune_text:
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


@api_router.post("/fortune", response_model=FortuneResponse)
async def create_fortune(request: FortuneRequest):
    """
    Analyze coffee cup image and generate Turkish fortune reading
    
    - **image_base64**: Base64 encoded coffee cup image (JPEG/PNG/WEBP)
    
    Returns fortune reading with ID and timestamp
    """
    try:
        logger.info("Fortune analysis request received")
        
        # Validate and process image
        image = validate_and_process_image(request.image_base64)
        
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


@api_router.get("/fortunes", response_model=List[FortuneHistory])
async def get_fortune_history():
    """
    Get fortune history (last 20 readings)
    
    Returns list of fortune readings sorted by date (newest first)
    """
    try:
        fortunes = await db.fortunes.find().sort("created_at", -1).limit(20).to_list(20)
        logger.info(f"Fortune history retrieved: {len(fortunes)} items")
        return [FortuneHistory(**fortune) for fortune in fortunes]
        
    except Exception as e:
        logger.error(f"Error fetching fortune history: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Fal geçmişi alınırken hata: {str(e)}"
        )


@api_router.get("/fortunes/{fortune_id}", response_model=FortuneResponse)
async def get_fortune_by_id(fortune_id: str):
    """
    Get specific fortune reading by ID
    
    - **fortune_id**: UUID of the fortune reading
    """
    try:
        fortune = await db.fortunes.find_one({"id": fortune_id})
        if not fortune:
            raise HTTPException(status_code=404, detail="Fal bulunamadı")
        
        logger.info(f"Fortune retrieved: {fortune_id}")
        return FortuneResponse(**fortune)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching fortune: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Fal alınırken hata: {str(e)}"
        )


@api_router.delete("/fortunes/{fortune_id}")
async def delete_fortune(fortune_id: str):
    """
    Delete specific fortune reading
    
    - **fortune_id**: UUID of the fortune reading to delete
    """
    try:
        result = await db.fortunes.delete_one({"id": fortune_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Fal bulunamadı")
        
        logger.info(f"Fortune deleted: {fortune_id}")
        return {"message": "Fal başarıyla silindi", "id": fortune_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting fortune: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Fal silinirken hata: {str(e)}"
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
