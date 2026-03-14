#!/usr/bin/env python3
"""
Script untuk melihat log aplikasi dengan mudah.
Run: python view_logs.py [options]
"""

import sys
import os
from pathlib import Path
from datetime import datetime

def show_console_logs():
    """Instruksi untuk melihat log di console."""
    print("=" * 70)
    print("CARA MELIHAT LOG DI CONSOLE/TERMINAL")
    print("=" * 70)
    print()
    print("1. Jalankan aplikasi dan log akan muncul langsung di console:")
    print()
    print("   API Server:")
    print("   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
    print()
    print("   Streamlit UI:")
    print("   python -m streamlit run app.streamlit_app.py")
    print()
    print("   CLI:")
    print("   python -m app.cli generate \"Project Name\" \"Description...\"")
    print()
    print("2. Atau gunakan file batch:")
    print("   .\\run.bat api")
    print("   .\\run.bat ui")
    print()


def show_file_logs():
    """Cek dan tampilkan log file jika ada."""
    log_path = Path("./logs/app.log")
    
    print("=" * 70)
    print("LOG FILE")
    print("=" * 70)
    print()
    
    if not log_path.exists():
        print("[INFO] File log belum ada.")
        print()
        print("Untuk mengaktifkan file logging, edit .env:")
        print('  LOG_TO_FILE=true')
        print()
        print("Log file akan dibuat di: ./logs/app.log")
        print()
        return
    
    print(f"[OK] Log file ditemukan: {log_path.absolute()}")
    print(f"[OK] Size: {log_path.stat().st_size / 1024:.2f} KB")
    print()
    
    # Tampilkan 20 baris terakhir
    print("20 BARIS LOG TERAKHIR:")
    print("-" * 70)
    
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            last_lines = lines[-20:] if len(lines) > 20 else lines
            for line in last_lines:
                print(line.rstrip())
    except Exception as e:
        print(f"[ERROR] Gagal membaca log: {e}")
    
    print()


def show_log_levels():
    """Tampilkan penjelasan log levels."""
    print("=" * 70)
    print("LOG LEVELS")
    print("=" * 70)
    print()
    print("DEBUG   - Informasi detail untuk debugging")
    print("INFO    - Informasi umum (default)")
    print("WARNING - Peringatan, tapi bukan error")
    print("ERROR   - Error yang terjadi")
    print("CRITICAL- Error kritis")
    print()
    print("Ganti log level di .env:")
    print("  LOG_LEVEL=DEBUG   # Untuk development")
    print("  LOG_LEVEL=INFO    # Untuk production")
    print()


def show_examples():
    """Tampilkan contoh log output."""
    print("=" * 70)
    print("CONTOH LOG OUTPUT")
    print("=" * 70)
    print()
    print("[INFO] Starting architecture generation")
    print('       project="E-commerce Platform" domain="ecommerce"')
    print()
    print("[DEBUG] Building prompt")
    print('        prompt_length=2500 chars')
    print()
    print("[INFO] Sending API request")
    print('       model="kimi-k2.5" timeout=180s')
    print()
    print("[WARNING] JSON parsing failed, attempting repair")
    print()
    print("[INFO] Architecture generation completed")
    print('       duration_ms=45000 components_count=10')
    print()
    print("[ERROR] API request failed")
    print('        error="Request timeout"')
    print()


def main():
    print()
    print("=" * 70)
    print(" " * 25 + "LOG VIEWER TOOL")
    print("=" * 70)
    print()
    
    show_console_logs()
    show_file_logs()
    show_log_levels()
    show_examples()
    
    print("=" * 70)
    print("TIPS")
    print("=" * 70)
    print()
    print("1. Untuk development, gunakan LOG_LEVEL=DEBUG")
    print("2. Untuk production, gunakan LOG_LEVEL=INFO")
    print("3. Simpan log ke file dengan LOG_TO_FILE=true")
    print("4. Gunakan session_id untuk tracing request")
    print()
    print("File dokumentasi lengkap: LOGGING_GUIDE.md")
    print()


if __name__ == "__main__":
    main()
