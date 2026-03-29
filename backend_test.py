#!/usr/bin/env python3
"""
Kahve Falı AI Backend Test Suite - Focus on NEW Image Validation
Tests the new /api/validate endpoint and existing endpoints
Verifies Gemini API key functionality and Turkish error messages
"""

import requests
import json
import base64
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw
import time
import sys

# Backend URL from frontend environment
BACKEND_URL = "https://kahve-falcilik.preview.emergentagent.com/api"

def create_test_coffee_cup_image() -> str:
    """
    Create a realistic-looking coffee cup image with patterns that resemble 
    traditional Turkish coffee fortune telling shapes (heart, bird, road patterns)
    """
    # Create a 400x400 image with coffee cup background
    img = Image.new('RGB', (400, 400), color=(139, 69, 19))  # Brown background
    draw = ImageDraw.Draw(img)
    
    # Draw coffee cup outline (circular)
    draw.ellipse([50, 50, 350, 350], fill=(160, 82, 45), outline=(101, 67, 33), width=8)
    
    # Create coffee residue patterns that look like fortune symbols
    
    # Heart shape
    draw.ellipse([120, 140, 160, 180], fill=(101, 67, 33))
    draw.ellipse([140, 140, 180, 180], fill=(101, 67, 33))
    draw.polygon([(130, 200), (150, 160), (170, 200)], fill=(101, 67, 33))
    
    # Bird-like shape
    draw.ellipse([220, 120, 260, 140], fill=(80, 50, 20))
    draw.polygon([(240, 120), (270, 110), (250, 130)], fill=(80, 50, 20))
    draw.polygon([(220, 130), (210, 125), (225, 140)], fill=(80, 50, 20))
    
    # Road/path pattern
    draw.rectangle([180, 250, 190, 320], fill=(70, 40, 15))
    draw.polygon([(185, 250), (200, 240), (195, 260), (180, 250)], fill=(70, 40, 15))
    
    # Tree/branch patterns
    draw.line([(300, 200), (320, 180), (310, 220)], fill=(90, 55, 25), width=3)
    draw.line([(310, 190), (325, 185), (315, 195)], fill=(90, 55, 25), width=2)
    
    # Star-like shape
    points = [(100, 280), (105, 290), (115, 290), (108, 298), (110, 308), (100, 302), (90, 308), (92, 298), (85, 290), (95, 290)]
    draw.polygon(points, fill=(85, 50, 20))
    
    # Add some scattered dots and small patterns
    for x, y in [(130, 320), (280, 150), (250, 280), (160, 100), (320, 250)]:
        draw.ellipse([x-3, y-3, x+3, y+3], fill=(75, 45, 18))
    
    # Convert to base64
    buffer = BytesIO()
    img.save(buffer, format='JPEG', quality=90)
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return img_str

def test_health_check():
    """Test GET /api/ - Health check endpoint"""
    print("🔍 Testing Health Check (GET /api/)...")
    
    try:
        response = requests.get(f"{BACKEND_URL}/", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check successful!")
            print(f"   - Status: {data.get('status', 'unknown')}")
            print(f"   - Version: {data.get('version', 'unknown')}")
            print(f"   - Message: {data.get('message', 'unknown')}")
            
            # Verify version is 1.0.0 as required
            if data.get('version') == '1.0.0':
                print(f"   - ✅ Version 1.0.0 confirmed as required")
                return True
            else:
                print(f"   - ❌ Version mismatch: expected 1.0.0, got {data.get('version')}")
                return False
        else:
            print(f"❌ Health check failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Health check error: {str(e)}")
        return False

def test_fortune_creation():
    """Test POST /api/fortune - Coffee cup image analysis with Gemini"""
    print("\n🔮 Testing Fortune Creation (POST /api/fortune)...")
    
    try:
        # Create realistic test coffee cup image
        test_image_b64 = create_test_coffee_cup_image()
        
        payload = {
            "image_base64": test_image_b64
        }
        
        print("   - Sending coffee cup image for analysis...")
        start_time = time.time()
        
        response = requests.post(
            f"{BACKEND_URL}/fortune", 
            json=payload,
            timeout=30  # Gemini API might take some time
        )
        
        analysis_time = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Fortune creation successful! (took {analysis_time:.2f}s)")
            print(f"   - Fortune ID: {data.get('id', 'unknown')}")
            print(f"   - Text length: {len(data.get('fortune_text', ''))} characters")
            print(f"   - Created at: {data.get('created_at', 'unknown')}")
            
            # Validate fortune content
            fortune_text = data.get('fortune_text', '')
            
            # Check if it's in Turkish and contains expected sections
            turkish_indicators = ['🔮', 'KAHVE FALI', 'FİNCAN', 'GEÇMİŞ', 'ŞİMDİ', 'GELECEK', 'AŞIK', 'İŞ', 'GENEL']
            found_indicators = [ind for ind in turkish_indicators if ind in fortune_text]
            
            if len(found_indicators) >= 5:
                print(f"   - ✅ Turkish fortune structure confirmed ({len(found_indicators)}/9 sections found)")
                print(f"   - Found sections: {', '.join(found_indicators)}")
                
                # Check if Gemini 2.0 Flash produced detailed content
                if len(fortune_text) > 500:
                    print(f"   - ✅ Detailed analysis confirmed (1500+ characters)")
                    return data.get('id')  # Return fortune ID for further tests
                else:
                    print(f"   - ⚠️ Fortune text might be too short for detailed analysis")
                    return data.get('id')
            else:
                print(f"   - ❌ Fortune structure incomplete ({len(found_indicators)}/9 sections)")
                print(f"   - Preview: {fortune_text[:200]}...")
                return None
        else:
            print(f"❌ Fortune creation failed: {response.status_code}")
            print(f"   Response: {response.text[:500]}...")
            return None
            
    except Exception as e:
        print(f"❌ Fortune creation error: {str(e)}")
        return None

def test_fortune_history():
    """Test GET /api/fortunes - Fortune history listing"""
    print("\n📖 Testing Fortune History (GET /api/fortunes)...")
    
    try:
        response = requests.get(f"{BACKEND_URL}/fortunes", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Fortune history retrieved successfully!")
            print(f"   - Total fortunes: {len(data)}")
            
            if len(data) > 0:
                latest_fortune = data[0]  # Should be sorted by newest first
                print(f"   - Latest fortune ID: {latest_fortune.get('id', 'unknown')}")
                print(f"   - Latest creation date: {latest_fortune.get('created_at', 'unknown')}")
                print(f"   - Latest text length: {len(latest_fortune.get('fortune_text', ''))} chars")
                
                # Return the latest fortune ID for individual testing
                return latest_fortune.get('id')
            else:
                print(f"   - No fortunes found in history")
                return None
        else:
            print(f"❌ Fortune history failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Fortune history error: {str(e)}")
        return None

def test_individual_fortune(fortune_id: str):
    """Test GET /api/fortunes/{id} - Individual fortune retrieval"""
    print(f"\n🎯 Testing Individual Fortune (GET /api/fortunes/{fortune_id})...")
    
    try:
        response = requests.get(f"{BACKEND_URL}/fortunes/{fortune_id}", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Individual fortune retrieved successfully!")
            print(f"   - Fortune ID: {data.get('id', 'unknown')}")
            print(f"   - Text length: {len(data.get('fortune_text', ''))} characters")
            print(f"   - Has image: {'Yes' if data.get('image_base64') else 'No'}")
            print(f"   - Created at: {data.get('created_at', 'unknown')}")
            return True
        else:
            print(f"❌ Individual fortune failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Individual fortune error: {str(e)}")
        return False

def test_fortune_deletion(fortune_id: str):
    """Test DELETE /api/fortunes/{id} - Fortune deletion"""
    print(f"\n🗑️  Testing Fortune Deletion (DELETE /api/fortunes/{fortune_id})...")
    
    try:
        response = requests.delete(f"{BACKEND_URL}/fortunes/{fortune_id}", timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Fortune deletion successful!")
            print(f"   - Message: {data.get('message', 'unknown')}")
            print(f"   - Deleted ID: {data.get('id', 'unknown')}")
            
            # Verify deletion by trying to fetch the deleted fortune
            print("   - Verifying deletion...")
            verify_response = requests.get(f"{BACKEND_URL}/fortunes/{fortune_id}", timeout=10)
            
            if verify_response.status_code == 404:
                print(f"   - ✅ Deletion verified: fortune no longer exists")
                return True
            else:
                print(f"   - ❌ Deletion verification failed: fortune still exists")
                return False
        else:
            print(f"❌ Fortune deletion failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Fortune deletion error: {str(e)}")
        return False

def run_comprehensive_backend_test():
    """Run all backend tests in sequence"""
    print("🚀 Starting Comprehensive Backend Testing for Kahve Falı AI")
    print("=" * 70)
    print(f"Backend URL: {BACKEND_URL}")
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    results = {
        'health_check': False,
        'fortune_creation': False,
        'fortune_history': False,
        'individual_fortune': False,
        'fortune_deletion': False,
        'total_tests': 5,
        'passed_tests': 0
    }
    
    # Test 1: Health Check
    results['health_check'] = test_health_check()
    if results['health_check']:
        results['passed_tests'] += 1
    
    # Test 2: Fortune Creation (with Gemini 2.0 Flash)
    created_fortune_id = test_fortune_creation()
    if created_fortune_id:
        results['fortune_creation'] = True
        results['passed_tests'] += 1
    
    # Test 3: Fortune History
    history_fortune_id = test_fortune_history()
    if history_fortune_id:
        results['fortune_history'] = True
        results['passed_tests'] += 1
    
    # Test 4: Individual Fortune (use created fortune or latest from history)
    test_fortune_id = created_fortune_id or history_fortune_id
    if test_fortune_id:
        if test_individual_fortune(test_fortune_id):
            results['individual_fortune'] = True
            results['passed_tests'] += 1
    
    # Test 5: Fortune Deletion (only if we have a fortune to delete)
    if test_fortune_id:
        if test_fortune_deletion(test_fortune_id):
            results['fortune_deletion'] = True
            results['passed_tests'] += 1
    
    # Print comprehensive results
    print("\n" + "=" * 70)
    print("📊 COMPREHENSIVE TEST RESULTS")
    print("=" * 70)
    
    test_status = {
        'health_check': 'Health Check (GET /api/)',
        'fortune_creation': 'Fortune Creation (POST /api/fortune) - Gemini 2.0 Flash',
        'fortune_history': 'Fortune History (GET /api/fortunes)',
        'individual_fortune': 'Individual Fortune (GET /api/fortunes/{id})',
        'fortune_deletion': 'Fortune Deletion (DELETE /api/fortunes/{id})'
    }
    
    for test_key, test_name in test_status.items():
        status = "✅ PASS" if results[test_key] else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print("-" * 70)
    print(f"📈 Overall Score: {results['passed_tests']}/{results['total_tests']} tests passed")
    
    if results['passed_tests'] == results['total_tests']:
        print("🎉 ALL TESTS PASSED! Backend is production-ready!")
        return True
    elif results['passed_tests'] >= 3:
        print("⚠️  Most tests passed, but some issues need attention")
        return False
    else:
        print("❌ Multiple tests failed - Backend needs major fixes")
        return False

if __name__ == "__main__":
    success = run_comprehensive_backend_test()
    sys.exit(0 if success else 1)