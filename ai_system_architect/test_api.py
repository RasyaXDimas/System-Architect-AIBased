#!/usr/bin/env python3
"""
Test script untuk memverifikasi API endpoint dan model.
Run: python test_api.py
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import requests
from utils.config import get_settings

def test_simple_api_call():
    """Test simple API call dengan timeout lebih pendek."""
    print("=" * 60)
    print("API CONNECTION TEST")
    print("=" * 60)
    
    settings = get_settings()
    
    # Check API key
    if not settings.OPENCODE_API_KEY:
        print("[X] ERROR: OPENCODE_API_KEY tidak di-set!")
        return False
    
    print(f"[OK] API Key: {settings.OPENCODE_API_KEY[:15]}...")
    print(f"[OK] Base URL: {settings.OPENCODE_BASE_URL}")
    print(f"[OK] Model: {settings.PRIMARY_MODEL}")
    print()
    
    # Simple test prompt
    url = f"{settings.OPENCODE_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.OPENCODE_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Test dengan prompt sederhana
    payload = {
        "model": settings.PRIMARY_MODEL,
        "messages": [
            {"role": "user", "content": "Say 'Hello, API is working!'"}
        ],
        "max_tokens": 50,
        "temperature": 0.5
    }
    
    print("[Testing] Sending simple request...")
    print(f"[URL] {url}")
    print(f"[Timeout] 30 seconds")
    print()
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        print(f"[Status Code] {response.status_code}")
        print()
        
        if response.status_code == 200:
            result = response.json()
            
            if "choices" in result and len(result["choices"]) > 0:
                message = result["choices"][0].get("message", {})
                content = message.get("content") or message.get("reasoning", "")
                
                print("[SUCCESS] API Response:")
                print(f"  {content}")
                print()
                print("[OK] API endpoint berfungsi dengan baik!")
                return True
            else:
                print("[X] ERROR: Response format tidak sesuai")
                print(f"  Response: {result}")
                return False
        
        elif response.status_code == 401:
            print("[X] ERROR: API Key invalid (401 Unauthorized)")
            print("  - Pastikan API key benar")
            print("  - Cek apakah API key sudah di-aktivasi")
            return False
        
        elif response.status_code == 404:
            print("[X] ERROR: Endpoint tidak ditemukan (404)")
            print(f"  - URL: {url}")
            print("  - Pastikan base URL benar")
            return False
        
        else:
            print(f"[X] ERROR: HTTP {response.status_code}")
            print(f"  Response: {response.text[:500]}")
            return False
            
    except requests.Timeout:
        print("[X] ERROR: Request timeout setelah 30 detik")
        print("  - Kemungkinan server lambat atau down")
        print("  - Coba lagi nanti")
        return False
    
    except requests.ConnectionError as e:
        print("[X] ERROR: Connection error")
        print(f"  Detail: {e}")
        print("  - Periksa koneksi internet")
        print("  - Cek firewall/proxy")
        return False
    
    except Exception as e:
        print(f"[X] ERROR: {type(e).__name__}")
        print(f"  Detail: {e}")
        return False

def test_model_list():
    """Coba lihat model yang tersedia (jika API support)."""
    print()
    print("=" * 60)
    print("MODEL INFO")
    print("=" * 60)
    
    settings = get_settings()
    print(f"[Config] Model yang digunakan: {settings.PRIMARY_MODEL}")
    print(f"[Config] Base URL: {settings.OPENCODE_BASE_URL}")
    print()
    print("[Note] Beberapa API tidak menyediakan endpoint /models")
    print("[Note] Jika test di atas berhasil, model sudah OK")

if __name__ == "__main__":
    success = test_simple_api_call()
    test_model_list()
    
    print()
    print("=" * 60)
    if success:
        print("[HASIL] API test BERHASIL!")
        print("[Saran] Anda bisa mencoba generate architecture")
        sys.exit(0)
    else:
        print("[HASIL] API test GAGAL!")
        print("[Saran] Periksa:")
        print("  1. API key benar")
        print("  2. Base URL benar")
        print("  3. Koneksi internet")
        print("  4. API service status")
        sys.exit(1)
