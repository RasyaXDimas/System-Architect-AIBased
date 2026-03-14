#!/usr/bin/env python3
"""
Setup validation script untuk AI System Architect.
"""

import sys
from pathlib import Path

# Tambahkan parent directory (yang mengandung ai_system_architect) ke path
# Current: ai_system_architect/scripts/validate_setup.py
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent  # ai_system_architect/

# Add project root ke sys.path
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

print(f"Project root: {project_root}")
print(f"Python path: {sys.path[0]}")


def check_python_version():
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print("❌ Python 3.10+ required")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_dependencies():
    required = ["agno", "pydantic", "fastapi", "streamlit", "typer", "openai"]
    missing = []
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing: {', '.join(missing)}")
        return False
    print("✅ All packages installed")
    return True


def check_env_file():
    env_path = project_root / ".env"
    
    if not env_path.exists():
        print(f"⚠️  .env not found at {env_path}")
        return False
    
    with open(env_path) as f:
        content = f.read()
        if "your_moonshot_api_key" in content or "MOONSHOT_API_KEY=" not in content:
            print("⚠️  API key not configured")
            return False
    
    print("✅ .env configured")
    return True


def check_data_directory():
    data_dir = project_root / "data"
    if not data_dir.exists():
        data_dir.mkdir(parents=True)
        print("✅ Created data directory")
    else:
        print("✅ Data directory exists")
    return True


def test_imports():
    """Test imports dengan sys.path yang sudah di-set."""
    try:
        # Test import langsung dari folder
        from core.agent import SystemArchitectAgent
        from models.schemas import ArchitectureRequest
        from utils.config import get_settings
        
        # Test import sebagai package (jika pip install berhasil)
        try:
            import ai_system_architect
            print("✅ Core modules importable (package mode)")
        except ImportError:
            print("✅ Core modules importable (direct mode)")
        
        return True
    except Exception as e:
        print(f"❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("��� AI System Architect - Setup Validation\n")
    print("="*60)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Environment File", check_env_file),
        ("Data Directory", check_data_directory),
        ("Core Imports", test_imports)
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\n��� {name}...")
        try:
            result = check_func()
            results.append(result)
        except Exception as e:
            print(f"❌ Error: {e}")
            results.append(False)
    
    print("\n" + "="*60)
    
    if all(results):
        print("✅ All checks passed!")
        print("\n��� Run: python -m streamlit run app/streamlit_app.py")
        return 0
    else:
        print("⚠️  Some checks failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
