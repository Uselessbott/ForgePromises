#!/usr/bin/env python3
"""
Step 1 – Migrate PromiseProgress model from maxStreak to maxKept.
Safe anchor‑based replacements, idempotent, compiles after writing.
"""
import sys, os, shutil, re, subprocess
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "context", "HabitsContext.tsx")
WRITE = "--write" in sys.argv

def read_file(path):
    with open(path, 'rb') as f:
        raw = f.read()
    nl = '\r\n' if b'\r\n' in raw else '\n'
    return raw.decode('utf-8'), nl

def write_file(path, text, nl):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{path}.{timestamp}.bak"
    shutil.copy2(path, backup)
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))
    print(f"✅ Wrote {path} (backup: {backup})")
    return backup

# --------------------------------------------------------------------
content, nl = read_file(FILE)
original = content

# 1. Replace maxStreak: number; in type PromiseProgress
content = content.replace(
    "  maxStreak: number;\n  unlockedLevel: number;\n  shownDialogs: number[];",
    "  maxKept: number;\n  unlockedLevel: number;\n  shownDialogs: number[];"
)

# 2. Replace maxStreak: 0, in state initializer
content = content.replace(
    "  maxStreak: 0,\n  unlockedLevel: 0,\n  shownDialogs: [],",
    "  maxKept: 0,\n  unlockedLevel: 0,\n  shownDialogs: [],"
)

# 3. Replace promiseProgress.maxStreak reference
content = content.replace(
    "promiseProgress.maxStreak",
    "promiseProgress.maxKept"
)

# 4. Update loader migration (the block inside if (pp) { ... })
old_loader = """          const parsed = JSON.parse(pp);
          setPromiseProgress(parsed);"""
new_loader = """          const parsed = JSON.parse(pp);
          setPromiseProgress({
            maxKept: parsed.maxKept ?? parsed.maxStreak ?? 0,
            unlockedLevel: parsed.unlockedLevel ?? 0,
            shownDialogs: parsed.shownDialogs ?? [],
          });"""
content = content.replace(old_loader, new_loader)

if content == original:
    print("ℹ️  No changes needed – already up to date.")
    sys.exit(0)

if WRITE:
    backup = write_file(FILE, content, nl)
    # Run TypeScript check
    print("🔨 Running tsc --noEmit...")
    result = subprocess.run(
        ["npx", "tsc", "--noEmit"],
        cwd=BASE,
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print("❌ TypeScript compilation failed:")
        print(result.stdout)
        print(result.stderr)
        # Restore original
        shutil.copy(backup, FILE)
        print(f"🔄 Restored original from {backup}")
        sys.exit(1)
    print("✅ TypeScript compilation successful!")
else:
    print("\n=== DRY RUN – no files modified. ===")
    print("Run with '--write' to apply changes.")
    import difflib
    diff = difflib.unified_diff(
        original.splitlines(True), content.splitlines(True),
        fromfile=FILE, tofile=FILE
    )
    for line in diff:
        sys.stdout.write(line)
