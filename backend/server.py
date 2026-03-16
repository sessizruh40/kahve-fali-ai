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
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'test_database')]

# Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', 'sk-emergent-989131fD726D824F01')

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class FortuneRequest(BaseModel):
    image_base64: str
    
class FortuneResponse(BaseModel):
    id: str
    fortune_text: str
    image_base64: str
    created_at: datetime
    
class FortuneHistory(BaseModel):
    id: str
    fortune_text: str
    image_base64: str
    created_at: datetime


@api_router.get("/")
async def root():
    return {"message": "Kahve Falı AI - Backend çalışıyor"}


@api_router.post("/fortune", response_model=FortuneResponse)
async def create_fortune(request: FortuneRequest):
    """
    Kahve fincanı görselini analiz edip Türkçe fal yorumu üretir
    """
    try:
        # Unique session ID for this fortune
        session_id = str(uuid.uuid4())
        
        # Initialize Gemini chat with vision capabilities
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message="""Sen geleneksel Türk kahve falı yorumcususun. 
            Fincan içindeki şekilleri dikkatle analiz edip, geleneksel mistik tarzla modern pozitif yaklaşımı harmanlayarak detaylı Türkçe fal yorumları yaparsın.
            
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
            """
        )
        
        # Use Gemini 2.0 Flash model
        chat.with_model("gemini", "gemini-2.0-flash")
        
        # Create image content from base64
        image_content = ImageContent(
            image_base64=request.image_base64
        )
        
        # Create message with image
        user_message = UserMessage(
            text="Bu kahve fincanını analiz et ve detaylı bir Türkçe fal yorumu yap.",
            file_contents=[image_content]
        )
        
        # Get fortune reading from Gemini
        fortune_text = await chat.send_message(user_message)
        
        # Create fortune document
        fortune_id = str(uuid.uuid4())
        fortune_doc = {
            "id": fortune_id,
            "fortune_text": fortune_text,
            "image_base64": request.image_base64,
            "created_at": datetime.utcnow()
        }
        
        # Save to database
        await db.fortunes.insert_one(fortune_doc)
        
        return FortuneResponse(**fortune_doc)
        
    except Exception as e:
        logger.error(f"Fortune generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Fal oluşturulurken hata: {str(e)}")


@api_router.get("/fortunes", response_model=List[FortuneHistory])
async def get_fortune_history():
    """
    Kullanıcının geçmiş fal yorumlarını getirir (son 20)
    """
    try:
        fortunes = await db.fortunes.find().sort("created_at", -1).limit(20).to_list(20)
        return [FortuneHistory(**fortune) for fortune in fortunes]
    except Exception as e:
        logger.error(f"Error fetching fortune history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Fal geçmişi alınırken hata: {str(e)}")


@api_router.get("/fortunes/{fortune_id}", response_model=FortuneResponse)
async def get_fortune_by_id(fortune_id: str):
    """
    Belirli bir fal yorumunu ID'ye göre getirir
    """
    try:
        fortune = await db.fortunes.find_one({"id": fortune_id})
        if not fortune:
            raise HTTPException(status_code=404, detail="Fal bulunamadı")
        return FortuneResponse(**fortune)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching fortune: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Fal alınırken hata: {str(e)}")


@api_router.delete("/fortunes/{fortune_id}")
async def delete_fortune(fortune_id: str):
    """
    Belirli bir falı siler
    """
    try:
        result = await db.fortunes.delete_one({"id": fortune_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Fal bulunamadı")
        return {"message": "Fal başarıyla silindi"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting fortune: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Fal silinirken hata: {str(e)}")


# Include the router in the main app
app.include_router(api_router)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()