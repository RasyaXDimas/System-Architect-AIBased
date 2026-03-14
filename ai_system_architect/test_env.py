#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script untuk memverifikasi konfigurasi .env
Run: python test_env.py
"""

import sys
from pathlib import Path

# Add parent to path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from utils.config import get_settings, validate_critical_settings

def main():
    print("=" * 60)
    print("AI SYSTEM ARCHITECT - Environment Test")
    print("=" * 60)
    
    # Get settings
    settings = get_settings()
    
    print("\n[Konfigurasi yang terbaca dari .env]")
    print("-" * 60)
    
    # Check API Key
    if settings.OPENCODE_API_KEY:
        masked_key = settings.OPENCODE_API_KEY[:10] + "..." + settings.OPENCODE_API_KEY[-4:]
        print(f"[OK] OPENCODE_API_KEY: {masked_key}")
    else:
        print(f"[X] OPENCODE_API_KEY: BELUM DISET!")
    
    print(f"[OK] OPENCODE_BASE_URL: {settings.OPENCODE_BASE_URL}")
    print(f"[OK] PRIMARY_MODEL: {settings.PRIMARY_MODEL}")
    print(f"[OK] TEMPERATURE: {settings.TEMPERATURE}")
    print(f"[OK] MAX_TOKENS: {settings.MAX_TOKENS}")
    print(f"[OK] DEBUG: {settings.DEBUG}")
    print(f"[OK] LOG_LEVEL: {settings.LOG_LEVEL}")
    
    # Validate critical settings
    print("\n[Validasi Konfigurasi Kritis]")
    print("-" * 60)
    errors = validate_critical_settings()
    
    if errors:
        print("[X] ERRORS FOUND:")
        for error in errors:
            print(f"   - {error}")
        print("\n[!] Silakan edit file .env dan isi OPENCODE_API_KEY")
        return 1
    else:
        print("[OK] Semua konfigurasi valid!")
        print("\n[Aplikasi siap dijalankan!]")
        print("\nPerintah yang bisa digunakan:")
        print("   make run-api     # Jalankan API server")
        print("   make run-ui      # Jalankan Streamlit UI")
        print("   make run-cli     # Jalankan CLI")
        return 0

if __name__ == "__main__":
    sys.exit(main())
