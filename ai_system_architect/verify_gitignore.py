#!/usr/bin/env python3
"""
Verify .gitignore configuration
Run: python verify_gitignore.py
"""

import os
import subprocess
from pathlib import Path

def run_git_check_ignore(filepath):
    """Check if file is ignored by git."""
    try:
        result = subprocess.run(
            ['git', 'check-ignore', filepath],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent
        )
        return result.returncode == 0  # 0 means ignored
    except Exception:
        return None

def main():
    print("=" * 70)
    print("GITIGNORE VERIFICATION")
    print("=" * 70)
    print()
    
    # Files that SHOULD be ignored
    should_ignore = [
        ".env",
        ".env.local",
        "__pycache__",
        "*.pyc",
        "*.log",
        "venv",
        ".idea",
        ".vscode",
        "*.db",
        "*.sqlite",
    ]
    
    # Files that should NOT be ignored
    should_not_ignore = [
        ".env.example",
        "README.md",
        "requirements.txt",
        "pyproject.toml",
        "app/main.py",
        "core/agent.py",
    ]
    
    print("[CHECKING FILES THAT SHOULD BE IGNORED]")
    print("-" * 70)
    
    all_good = True
    
    for pattern in should_ignore:
        result = run_git_check_ignore(pattern)
        if result is True:
            print(f"  [OK] {pattern} is ignored")
        elif result is False:
            print(f"  [WARNING] {pattern} is NOT ignored!")
            all_good = False
        else:
            print(f"  [SKIP] Cannot check {pattern}")
    
    print()
    print("[CHECKING FILES THAT SHOULD NOT BE IGNORED]")
    print("-" * 70)
    
    for pattern in should_not_ignore:
        result = run_git_check_ignore(pattern)
        if result is False:
            print(f"  [OK] {pattern} is NOT ignored")
        elif result is True:
            print(f"  [ERROR] {pattern} is ignored! (Should not be)")
            all_good = False
        else:
            print(f"  [SKIP] Cannot check {pattern}")
    
    print()
    print("=" * 70)
    
    if all_good:
        print("[RESULT] All checks passed!")
        print()
        print("Summary:")
        print("  - Sensitive files are properly ignored")
        print("  - Source files are tracked")
        print("  - Safe to commit!")
    else:
        print("[RESULT] Some issues found!")
        print()
        print("Please review the warnings above.")
        print("Edit .gitignore if needed.")
    
    print("=" * 70)
    
    return 0 if all_good else 1

if __name__ == "__main__":
    exit(main())
