# JSON Parsing Error - Solusi Lengkap

## Masalah
Error: `Could not parse response as JSON: No JSON found in response`

## Penyebab
1. LLM tidak menghasilkan format JSON yang valid
2. LLM menambahkan markdown (```json) atau penjelasan
3. JSON terpotong karena max_tokens tercapai
4. Trailing commas atau syntax error

## Solusi yang Sudah Diimplementasikan

### 1. **Self-Repair System** (Otomatis)
Jika JSON parsing gagal, sistem akan:
1. Mencoba ekstrak JSON dari berbagai format
2. Menggunakan library json_repair
3. Mengirim kembali ke LLM untuk perbaikan
4. Fallback ke domain-specific template

### 2. **Improved System Prompt**
Prompt yang lebih ketat untuk memaksa JSON output:
```
You are a JSON generator. Your task is to output ONLY valid, parseable JSON.
CRITICAL RULES:
1. Output MUST start with '{' and end with '}'
2. NO markdown formatting
3. NO explanations before or after JSON
4. NO trailing commas
5. ALL strings must use double quotes
```

### 3. **Multiple Parsing Strategies**
Sistem mencoba beberapa strategi parsing:
- Direct JSON parse
- Extract dari antara { dan }
- Remove markdown blocks
- json_repair library

## Konfigurasi

### Aktifkan/Nonaktifkan JSON Repair
Edit `.env`:
```env
# Enable JSON self-repair (default: true)
ENABLE_JSON_REPAIR=true

# Maximum retries for JSON repair (default: 2)
MAX_JSON_REPAIR_RETRIES=2
```

### Mode Cepat (Kurang Detail, Lebih Cepat)
```env
FAST_MODE=true
MAX_TOKENS=2048
```

## Debugging

### Lihat Response Mentah
Tambahkan di kode untuk debug:
```python
# Di generate_architecture, sebelum parsing
print("Raw response:", content[:500])
```

### Test API Endpoint
```bash
python test_api.py
```

## Jika Masih Error

### Opsi 1: Gunakan Fast Mode
```python
output = agent.generate_architecture(request, fast_mode=True)
```

### Opsi 2: Kurangi Max Tokens
Edit `.env`:
```env
MAX_TOKENS=2048
```

### Opsi 3: Ganti Model
```env
PRIMARY_MODEL=kimi-k2-turbo-preview
```

### Opsi 4: Disable JSON Repair (tidak disarankan)
```env
ENABLE_JSON_REPAIR=false
```

## Struktur Response yang Diharapkan

```json
{
  "project_name": "Nama Project",
  "architecture_pattern": "microservices",
  "executive_summary": "Summary...",
  "components": [...],
  "data_flow": "...",
  "tech_stack": {...},
  "cost_estimates": [...],
  "total_monthly_cost": 1000.00,
  "security_measures": [...],
  "risks": [...],
  "roadmap": [...],
  "key_recommendations": "..."
}
```

## Tips

1. **Temperature**: Gunakan temperature rendah (0.1-0.3) untuk konsistensi
2. **Max Tokens**: Cukupi dengan nilai yang cukup (4096 untuk detail, 2048 untuk cepat)
3. **Prompt**: Jangan terlalu panjang, fokus pada kebutuhan utama
4. **Model**: kimi-k2-turbo-preview lebih cepat dan lebih murah

## Status

✅ Self-repair system aktif secara default
✅ Multiple parsing strategies
✅ Fallback ke domain-specific template
✅ Configurable via .env
