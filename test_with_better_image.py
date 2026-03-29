#!/usr/bin/env python3
"""
Test with a more realistic coffee cup image to verify validation can accept valid images
"""

import requests
import json
import base64
from io import BytesIO
from PIL import Image, ImageDraw
import time

# Backend URL
BACKEND_URL = "https://kahve-falcilik.preview.emergentagent.com/api"

def create_realistic_coffee_cup_image():
    """Create a more realistic coffee cup image that might pass validation"""
    # Create a larger, more detailed image
    img = Image.new('RGB', (600, 600), color=(245, 245, 220))  # Beige background
    draw = ImageDraw.Draw(img)
    
    # Draw coffee cup outline (circular interior view)
    draw.ellipse([100, 100, 500, 500], fill=(222, 184, 135), outline=(139, 69, 19), width=15)
    
    # Draw coffee residue/grounds patterns that look more realistic
    
    # Multiple coffee ground spots
    for i in range(20):
        x = 150 + (i % 5) * 70
        y = 150 + (i // 5) * 70
        size = 10 + (i % 3) * 5
        draw.ellipse([x, y, x+size, y+size], fill=(101, 67, 33))
    
    # Heart-like pattern (traditional fortune symbol)
    draw.ellipse([250, 200, 290, 240], fill=(80, 50, 20))
    draw.ellipse([270, 200, 310, 240], fill=(80, 50, 20))
    draw.polygon([(280, 260), (260, 220), (300, 220)], fill=(80, 50, 20))
    
    # Bird-like shape (another fortune symbol)
    draw.ellipse([350, 180, 390, 200], fill=(70, 40, 15))
    draw.polygon([(370, 180), (400, 170), (380, 190)], fill=(70, 40, 15))
    draw.polygon([(350, 190), (340, 185), (355, 200)], fill=(70, 40, 15))
    
    # Path/road pattern
    draw.rectangle([300, 350, 320, 450], fill=(60, 35, 10))
    draw.polygon([(310, 350), (330, 340), (325, 360), (305, 350)], fill=(60, 35, 10))
    
    # Tree/branch patterns
    draw.line([(400, 300), (420, 280), (410, 320)], fill=(90, 55, 25), width=4)
    draw.line([(410, 290), (425, 285), (415, 295)], fill=(90, 55, 25), width=3)
    
    # Add more coffee residue texture
    for i in range(50):
        x = 120 + (i % 10) * 35
        y = 120 + (i // 10) * 35
        if 150 < x < 450 and 150 < y < 450:  # Keep within cup bounds
            draw.point((x, y), fill=(101, 67, 33))
    
    # Convert to base64
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return img_base64

def test_with_better_image():
    """Test validation and fortune with a better coffee cup image"""
    print("🔍 Testing with More Realistic Coffee Cup Image")
    print("=" * 60)
    
    # Create better test image
    test_image = create_realistic_coffee_cup_image()
    print("✅ Created realistic coffee cup image")
    
    # Test validation first
    print("\n1. Testing Validation...")
    payload = {"image_base64": test_image}
    
    try:
        response = requests.post(
            f"{BACKEND_URL}/validate",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Validation Response Received")
            print(f"   isValid: {data['isValid']}")
            
            validation = data['validation']
            print(f"   Validation Details:")
            print(f"     - isCoffeeCup: {validation.get('isCoffeeCup')}")
            print(f"     - isFortuneCupSuitable: {validation.get('isFortuneCupSuitable')}")
            print(f"     - containsCoffeeGrounds: {validation.get('containsCoffeeGrounds')}")
            print(f"     - interiorVisible: {validation.get('interiorVisible')}")
            print(f"     - imageQualityOk: {validation.get('imageQualityOk')}")
            print(f"     - confidence: {validation.get('confidence')}")
            print(f"     - reason: {validation.get('reason')}")
            
            if validation.get('rejectionMessage'):
                print(f"     - rejectionMessage: {validation['rejectionMessage']}")
            
            # Test fortune generation
            print("\n2. Testing Fortune Generation...")
            
            fortune_response = requests.post(
                f"{BACKEND_URL}/fortune",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60
            )
            
            if fortune_response.status_code == 200:
                fortune_data = fortune_response.json()
                print(f"✅ Fortune Generated Successfully!")
                print(f"   Fortune ID: {fortune_data.get('id')}")
                print(f"   Fortune Length: {len(fortune_data.get('fortune_text', ''))} characters")
                
                # Show first 200 characters of fortune
                fortune_text = fortune_data.get('fortune_text', '')
                print(f"   Fortune Preview: {fortune_text[:200]}...")
                
                # Check for Turkish content
                if any(char in fortune_text for char in 'şğıöüçŞĞIÖÜÇ'):
                    print(f"   ✅ Contains Turkish characters")
                
                # Check for emoji format
                if '🔮' in fortune_text:
                    print(f"   ✅ Uses structured emoji format")
                
            elif fortune_response.status_code == 400:
                error_data = fortune_response.json()
                print(f"⚠️  Fortune Rejected: {error_data.get('detail')}")
                print(f"   This is expected if validation failed")
            else:
                print(f"❌ Fortune Generation Failed: {fortune_response.status_code}")
                print(f"   Response: {fortune_response.text}")
        
        else:
            print(f"❌ Validation Failed: {response.status_code}")
            print(f"   Response: {response.text}")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_with_better_image()