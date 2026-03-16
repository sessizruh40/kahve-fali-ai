#!/usr/bin/env python3
"""
Backend API Test Suite for Turkish Coffee Fortune Telling App
Tests Gemini 2.0 Flash integration, MongoDB operations, and all API endpoints
"""

import asyncio
import aiohttp
import base64
import json
import sys
import os
from datetime import datetime
from typing import Dict, Any, List
import uuid
import io
from PIL import Image, ImageDraw

# Backend URL from environment
BACKEND_URL = "https://kahve-falcilik.preview.emergentagent.com/api"


def create_coffee_cup_image() -> str:
    """
    Creates a realistic coffee cup image with grounds for testing
    Returns base64 encoded JPEG image
    """
    # Create a 400x400 image with white background (coffee cup)
    img = Image.new('RGB', (400, 400), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw cup outline (circle)
    draw.ellipse([50, 50, 350, 350], outline='brown', width=8)
    
    # Draw coffee grounds patterns (realistic shapes for fortune telling)
    # Heart shape
    draw.polygon([(180, 150), (160, 130), (140, 140), (130, 160), (140, 180), 
                  (160, 200), (180, 220), (200, 200), (220, 180), (230, 160), 
                  (220, 140), (200, 130)], fill='#654321')
    
    # Bird-like shape
    draw.ellipse([250, 200, 290, 230], fill='#8B4513')
    draw.polygon([(290, 215), (310, 210), (305, 225)], fill='#8B4513')  # beak
    
    # Path/road shape
    draw.polygon([(120, 250), (140, 270), (160, 290), (180, 310), (200, 320), 
                  (190, 330), (170, 320), (150, 300), (130, 280), (110, 260)], 
                 fill='#8B7355')
    
    # Some random dots and small shapes
    for i in range(15):
        x = 100 + (i * 12) % 200
        y = 270 + (i * 7) % 50
        draw.ellipse([x, y, x+5, y+5], fill='#8B4513')
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    img_bytes = buffer.getvalue()
    
    return base64.b64encode(img_bytes).decode('utf-8')


class BackendTester:
    def __init__(self):
        self.session = None
        self.test_results = []
        self.created_fortune_id = None
        
    async def setup(self):
        """Setup test session"""
        self.session = aiohttp.ClientSession()
        print("🔧 Backend test session başlatıldı")
        
    async def cleanup(self):
        """Cleanup test session"""
        if self.session:
            await self.session.close()
        print("🧹 Test session temizlendi")
        
    def log_result(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        status = "✅ BAŞARILI" if success else "❌ BAŞARISIZ"
        print(f"{status} {test_name}: {details}")
        
        self.test_results.append({
            'test': test_name,
            'success': success,
            'details': details,
            'response_data': response_data,
            'timestamp': datetime.now().isoformat()
        })
        
    async def test_health_check(self):
        """Test 1: Health check endpoint"""
        try:
            async with self.session.get(f"{BACKEND_URL}/") as response:
                if response.status == 200:
                    data = await response.json()
                    if "Kahve Falı AI" in data.get("message", ""):
                        self.log_result("Health Check", True, 
                                      f"Backend çalışıyor - {data['message']}", data)
                        return True
                    else:
                        self.log_result("Health Check", False, 
                                      f"Beklenmeyen mesaj: {data}")
                        return False
                else:
                    self.log_result("Health Check", False, 
                                  f"HTTP {response.status}")
                    return False
                    
        except Exception as e:
            self.log_result("Health Check", False, f"Hata: {str(e)}")
            return False
            
    async def test_fortune_creation(self):
        """Test 2: Create fortune with real coffee cup image"""
        try:
            # Create test image
            test_image_b64 = create_coffee_cup_image()
            
            payload = {
                "image_base64": test_image_b64
            }
            
            print("📸 Kahve fincanı görseli oluşturuldu, Gemini AI'a gönderiliyor...")
            
            async with self.session.post(f"{BACKEND_URL}/fortune", 
                                       json=payload,
                                       timeout=aiohttp.ClientTimeout(total=60)) as response:
                
                if response.status == 200:
                    data = await response.json()
                    
                    # Validate response structure
                    required_fields = ['id', 'fortune_text', 'image_base64', 'created_at']
                    missing_fields = [field for field in required_fields if field not in data]
                    
                    if missing_fields:
                        self.log_result("Fortune Creation", False, 
                                      f"Eksik alanlar: {missing_fields}")
                        return False
                    
                    # Store the ID for further testing
                    self.created_fortune_id = data['id']
                    
                    # Check if fortune text is in Turkish and detailed
                    fortune_text = data['fortune_text']
                    turkish_indicators = ['fal', 'fincan', 'geçmiş', 'gelecek', 'aşk', 'iş', 'kariye', 'şekil']
                    has_turkish = any(indicator in fortune_text.lower() for indicator in turkish_indicators)
                    
                    # Check for emoji structure indicators
                    has_structure = '🔮' in fortune_text or '📸' in fortune_text
                    
                    if has_turkish and len(fortune_text) > 100:
                        self.log_result("Fortune Creation", True, 
                                      f"Gemini AI Türkçe fal üretti (ID: {data['id']}, uzunluk: {len(fortune_text)} karakter)",
                                      {
                                          'fortune_preview': fortune_text[:200] + '...',
                                          'full_response': data
                                      })
                        return True
                    else:
                        self.log_result("Fortune Creation", False, 
                                      f"Fal metni yetersiz - Türkçe: {has_turkish}, Uzunluk: {len(fortune_text)}")
                        return False
                        
                else:
                    error_text = await response.text()
                    self.log_result("Fortune Creation", False, 
                                  f"HTTP {response.status}: {error_text}")
                    return False
                    
        except asyncio.TimeoutError:
            self.log_result("Fortune Creation", False, "Gemini AI isteği zaman aşımına uğradı (60s)")
            return False
        except Exception as e:
            self.log_result("Fortune Creation", False, f"Hata: {str(e)}")
            return False
            
    async def test_fortune_list(self):
        """Test 3: Get fortune history"""
        try:
            async with self.session.get(f"{BACKEND_URL}/fortunes") as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if isinstance(data, list):
                        if len(data) > 0 and self.created_fortune_id:
                            # Check if our created fortune is in the list
                            fortune_found = any(f['id'] == self.created_fortune_id for f in data)
                            
                            if fortune_found:
                                self.log_result("Fortune List", True, 
                                              f"{len(data)} fal listelendi, yeni oluşturulan fal bulundu",
                                              {'count': len(data), 'sample': data[0] if data else None})
                                return True
                            else:
                                self.log_result("Fortune List", False, 
                                              f"{len(data)} fal listelendi ama yeni fal bulunamadı")
                                return False
                        else:
                            self.log_result("Fortune List", True, 
                                          f"Boş liste döndü (beklenen davranış)", 
                                          {'count': 0})
                            return True
                    else:
                        self.log_result("Fortune List", False, 
                                      f"Beklenen list formatı değil: {type(data)}")
                        return False
                        
                else:
                    error_text = await response.text()
                    self.log_result("Fortune List", False, 
                                  f"HTTP {response.status}: {error_text}")
                    return False
                    
        except Exception as e:
            self.log_result("Fortune List", False, f"Hata: {str(e)}")
            return False
            
    async def test_fortune_get_by_id(self):
        """Test 4: Get specific fortune by ID"""
        if not self.created_fortune_id:
            self.log_result("Fortune Get by ID", False, 
                          "Test edilecek fortune ID bulunamadı")
            return False
            
        try:
            async with self.session.get(f"{BACKEND_URL}/fortunes/{self.created_fortune_id}") as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data['id'] == self.created_fortune_id:
                        self.log_result("Fortune Get by ID", True, 
                                      f"Fal başarıyla getirildi (ID: {data['id']})",
                                      data)
                        return True
                    else:
                        self.log_result("Fortune Get by ID", False, 
                                      f"Yanlış ID döndü: {data['id']}")
                        return False
                        
                elif response.status == 404:
                    self.log_result("Fortune Get by ID", False, 
                                  "Fal bulunamadı (404)")
                    return False
                else:
                    error_text = await response.text()
                    self.log_result("Fortune Get by ID", False, 
                                  f"HTTP {response.status}: {error_text}")
                    return False
                    
        except Exception as e:
            self.log_result("Fortune Get by ID", False, f"Hata: {str(e)}")
            return False
            
    async def test_fortune_delete(self):
        """Test 5: Delete fortune"""
        if not self.created_fortune_id:
            self.log_result("Fortune Delete", False, 
                          "Silinecek fortune ID bulunamadı")
            return False
            
        try:
            async with self.session.delete(f"{BACKEND_URL}/fortunes/{self.created_fortune_id}") as response:
                if response.status == 200:
                    data = await response.json()
                    if "başarıyla silindi" in data.get("message", ""):
                        self.log_result("Fortune Delete", True, 
                                      f"Fal silindi (ID: {self.created_fortune_id})",
                                      data)
                        return True
                    else:
                        self.log_result("Fortune Delete", False, 
                                      f"Beklenmeyen mesaj: {data}")
                        return False
                        
                elif response.status == 404:
                    self.log_result("Fortune Delete", False, 
                                  "Fal bulunamadı (404)")
                    return False
                else:
                    error_text = await response.text()
                    self.log_result("Fortune Delete", False, 
                                  f"HTTP {response.status}: {error_text}")
                    return False
                    
        except Exception as e:
            self.log_result("Fortune Delete", False, f"Hata: {str(e)}")
            return False
            
    async def test_fortune_delete_verification(self):
        """Test 6: Verify fortune was deleted"""
        if not self.created_fortune_id:
            self.log_result("Delete Verification", False, 
                          "Test edilecek fortune ID bulunamadı")
            return False
            
        try:
            async with self.session.get(f"{BACKEND_URL}/fortunes/{self.created_fortune_id}") as response:
                if response.status == 404:
                    self.log_result("Delete Verification", True, 
                                  "Fal başarıyla silindiği doğrulandı (404 döndü)")
                    return True
                elif response.status == 200:
                    self.log_result("Delete Verification", False, 
                                  "Fal hala mevcut, silme işlemi başarısız")
                    return False
                else:
                    error_text = await response.text()
                    self.log_result("Delete Verification", False, 
                                  f"Beklenmeyen durum HTTP {response.status}: {error_text}")
                    return False
                    
        except Exception as e:
            self.log_result("Delete Verification", False, f"Hata: {str(e)}")
            return False
            
    async def run_all_tests(self):
        """Run all backend tests in sequence"""
        print("🚀 Kahve Falı Backend API Testleri Başlatılıyor...")
        print(f"🌐 Backend URL: {BACKEND_URL}")
        print("=" * 60)
        
        await self.setup()
        
        try:
            # Test sequence
            tests = [
                self.test_health_check,
                self.test_fortune_creation, 
                self.test_fortune_list,
                self.test_fortune_get_by_id,
                self.test_fortune_delete,
                self.test_fortune_delete_verification
            ]
            
            results = []
            for test_func in tests:
                result = await test_func()
                results.append(result)
                print("-" * 40)
                
            # Summary
            passed = sum(results)
            total = len(results)
            
            print("=" * 60)
            print("📊 TEST SONUÇLARI:")
            print(f"✅ Geçen: {passed}")
            print(f"❌ Başarısız: {total - passed}")  
            print(f"📈 Başarı Oranı: {(passed/total)*100:.1f}%")
            print("=" * 60)
            
            # Detailed results
            print("\n📋 DETAYLI SONUÇLAR:")
            for result in self.test_results:
                status = "✅" if result['success'] else "❌"
                print(f"{status} {result['test']}: {result['details']}")
                
            return passed == total
            
        finally:
            await self.cleanup()


async def main():
    """Main test runner"""
    tester = BackendTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n🎉 TÜM TESTLER BAŞARILI! Backend API'ler çalışıyor.")
        sys.exit(0)
    else:
        print("\n⚠️  BAZI TESTLER BAŞARISIZ! Lütfen hataları kontrol edin.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())