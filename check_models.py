#!/usr/bin/env python3
import os
import google.generativeai as genai
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent / 'backend'
load_dotenv(ROOT_DIR / '.env')

GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
print(f"API Key loaded: {GEMINI_API_KEY[:20]}...")

genai.configure(api_key=GEMINI_API_KEY)

print("Available Gemini models:")
print("=" * 50)

try:
    models = genai.list_models()
    for model in models:
        print(f"- {model.name}")
        if hasattr(model, 'supported_generation_methods'):
            methods = getattr(model, 'supported_generation_methods', [])
            if 'generateContent' in methods:
                print(f"  ✅ Supports generateContent")
            else:
                print(f"  ❌ Does not support generateContent")
        print()
except Exception as e:
    print(f"Error listing models: {e}")