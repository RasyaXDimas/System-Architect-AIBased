# Gitignore Guide

## File .gitignore di Project Ini

Ada **2 file .gitignore** di project ini:

1. **`.gitignore`** (root project) - Untuk file umum
2. **`ai_system_architect/.gitignore`** - Untuk file spesifik aplikasi

## Apa yang DI-IGNORE? (Tidak di-commit)

### 🔐 SECURITY (PENTING!)
```
.env                    ← API keys, secrets (SELALU di-ignore)
.env.local             ← Local environment
*.key                  ← Private keys
*.pem                  ← Certificates
secrets/               ← Folder secrets
```

### 🐍 Python
```
__pycache__/           ← Python cache
*.pyc                  ← Compiled Python
*.egg-info/            ← Package metadata
```

### 🏢 Virtual Environment
```
venv/                  ← Virtual environment
env/
.venv/
```

### 🗄️ Database
```
*.db                   ← SQLite databases
*.sqlite
*.sqlite3
data/*.db              ← Database di folder data
```

### 📝 Logs
```
*.log                  ← Log files
logs/                  ← Folder logs
```

### 🧪 Testing
```
.pytest_cache/         ← Pytest cache
.coverage              ← Coverage reports
htmlcov/               ← HTML coverage
```

### 💻 IDE
```
.vscode/               ← VS Code settings
.idea/                 ← PyCharm settings
*.swp                  ← Vim swap files
```

### 🏗️ Build
```
build/                 ← Build artifacts
dist/                  ← Distribution
*.egg                  ← Python eggs
```

## Apa yang TIDAK DI-IGNORE? (Di-commit)

### ✅ WAJIB di-commit:
```
.env.example           ← Template environment (contoh)
*.py                   ← Source code Python
requirements.txt       ← Dependencies
pyproject.toml         ← Project config
README.md              ← Dokumentasi
.gitignore             ← Gitignore itu sendiri
```

## Cara Cek Status Git

```bash
# Lihat file yang di-ignore
git check-ignore -v .env
git check-ignore -v *.pyc

# Lihat file yang akan di-commit
git status

# Lihat file yang di-ignore
git status --ignored
```

## Jika Ada File yang Seharusnya Di-ignore Tapi Tidak

```bash
# Tambahkan ke .gitignore
echo "nama_file.txt" >> .gitignore

# Remove dari git cache (jika sudah ter-commit)
git rm --cached nama_file.txt

# Commit perubahan
git add .gitignore
git commit -m "Update .gitignore"
```

## Jika File .env Ter-commit (Bahaya!)

```bash
# 1. Hapus dari git cache
git rm --cached .env

# 2. Pastikan .env di .gitignore
echo ".env" >> .gitignore

# 3. Commit
git add .gitignore
git commit -m "Remove .env from tracking"

# 4. Hapus dari history (jika sudah push) - HATI-HATI!
git filter-branch --force --index-filter 'git rm --cached --ignore-unmatch .env' HEAD
```

## Best Practices

1. **SELALU** ignore `.env` dan file yang mengandung secrets
2. **JANGAN PERNAH** commit API keys
3. **Gunakan** `.env.example` untuk template
4. **Review** sebelum commit dengan `git status`
5. **Test** .gitignore dengan `git check-ignore`

## Verify .gitignore Works

```powershell
# Windows PowerShell
# Cek apakah .env di-ignore
Test-Path .env -PathType Leaf  # File ada
git check-ignore .env          # Harus menunjukkan .env (berarti di-ignore)

# Cek apakah .env.example TIDAK di-ignore
git check-ignore .env.example  # Harus kosong (tidak di-ignore)
```

## Common Issues

### Issue: File masih ter-track meski sudah di .gitignore
**Solusi:**
```bash
git rm --cached nama_file
git add .
git commit -m "Stop tracking file"
```

### Issue: .env.example ikut di-ignore
**Solusi:**
Pastikan ada `!.env.example` di .gitignore

### Issue: Folder data tidak ter-track
**Solusi:**
Gunakan `.gitkeep` di folder kosong:
```bash
touch data/.gitkeep
```
