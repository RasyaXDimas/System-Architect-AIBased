# 📖 Contoh Penggunaan API Key dari .env

## Cara Kerja

File `.env` otomatis dibaca oleh `utils/config.py` menggunakan `pydantic-settings`.

## Contoh 1: Menggunakan di Agent

```python
# File: core/agent.py
from utils.config import get_settings

class SystemArchitectAgent:
    def __init__(self):
        self.settings = get_settings()
        
        # Akses API key
        api_key = self.settings.OPENCODE_API_KEY
        base_url = self.settings.OPENCODE_BASE_URL
        
        print(f"API Key: {api_key[:10]}...")  # Output: sk-xxxxxx...
        print(f"Base URL: {base_url}")         # Output: https://opencode.ai/zen/go/v1
```

## Contoh 2: Menggunakan di API Endpoint

```python
# File: app/main.py
from utils.config import get_settings, validate_critical_settings

@app.post("/api/v1/architecture/generate")
async def generate_architecture(request: ArchitectureRequest):
    settings = get_settings()
    
    # Cek apakah API key tersedia
    if not settings.OPENCODE_API_KEY:
        raise HTTPException(status_code=500, detail="API key not configured")
    
    # Gunakan API key
    agent = SystemArchitectAgent()
    result = agent.generate_architecture(request)
    return result
```

## Contoh 3: Menggunakan di CLI

```python
# File: app/cli.py
from utils.config import validate_critical_settings, get_settings

@app.command()
def generate(project_name: str, description: str):
    # Validasi API key
    errors = validate_critical_settings()
    if errors:
        print("❌ Error:", errors[0])
        return
    
    settings = get_settings()
    print(f"Using model: {settings.PRIMARY_MODEL}")
    print(f"Temperature: {settings.TEMPERATURE}")
    
    # Generate architecture...
```

## Contoh 4: Menggunakan di Streamlit

```python
# File: app/streamlit_app.py
import streamlit as st
from utils.config import validate_critical_settings, get_settings

def initialize_agent():
    errors = validate_critical_settings()
    if errors:
        st.error("Configuration Error:")
        for error in errors:
            st.error(error)
        st.stop()
    
    settings = get_settings()
    st.sidebar.info(f"Model: {settings.PRIMARY_MODEL}")
    st.sidebar.info(f"Debug: {settings.DEBUG}")
    
    return SystemArchitectAgent()
```

## Daftar Semua Environment Variables

| Variable | Default | Keterangan |
|----------|---------|------------|
| `OPENCODE_API_KEY` | "" | **WAJIB** - API key dari opencode.ai |
| `OPENCODE_BASE_URL` | https://opencode.ai/zen/go/v1 | Base URL API |
| `PRIMARY_MODEL` | kimi-k2.5 | Model yang digunakan |
| `TEMPERATURE` | 0.6 | Kreativitas model (0.0-2.0) |
| `MAX_TOKENS` | 4096 | Maksimal token output |
| `DEBUG` | false | Mode debug (true/false) |
| `LOG_LEVEL` | INFO | Level logging |
| `API_BEARER_TOKEN` | "" | Token untuk API auth |

## Debug: Cek Apakah .env Terbaca

Buat file `test_env.py`:

```python
from utils.config import get_settings

settings = get_settings()

print("=== Konfigurasi Saat Ini ===")
print(f"API Key: {'✅ Terisi' if settings.OPENCODE_API_KEY else '❌ Kosong'}")
print(f"Model: {settings.PRIMARY_MODEL}")
print(f"Base URL: {settings.OPENCODE_BASE_URL}")
print(f"Debug: {settings.DEBUG}")
print(f"Log Level: {settings.LOG_LEVEL}")
```

Jalankan:
```bash
python test_env.py
```

## Troubleshooting

### Masalah: API key tidak terbaca
**Solusi:**
1. Pastikan file `.env` ada di folder `ai_system_architect/`
2. Pastikan format benar: `OPENCODE_API_KEY=sk-xxxxx` (tanpa spasi, tanpa quotes)
3. Restart aplikasi setelah mengubah .env

### Masalah: .env tidak ditemukan
**Solusi:**
```bash
cd ai_system_architect
cp .env.example .env
# Edit .env dan isi API key
```

### Masalah: Permission denied
**Solusi:**
Pastikan file `.env` memiliki permission read:
```bash
chmod 600 .env  # Linux/Mac
```
