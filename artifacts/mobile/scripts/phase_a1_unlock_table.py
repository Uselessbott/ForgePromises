#!/usr/bin/env python3
"""
Phase A1 – Replace PROMISE_UNLOCKS, update getPromiseLimit and getNextPromiseUnlock.
No other functions modified. Idempotent, dry‑run by default, --write applies.
"""
import sys, os, shutil, subprocess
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

content, nl = read_file(FILE)
original = content

# 1. Replace PROMISE_UNLOCKS
old_unlocks = """const PROMISE_UNLOCKS = [
  { streak: 0, limit: 3 },
  { streak: 10, limit: 5 },
  { streak: 30, limit: 10 },
  { streak: 90, limit: Infinity },
];"""
new_unlocks = """const PROMISE_UNLOCKS = [
  { kept: 0, limit: 3 },
  { kept: 20, limit: 4 },
  { kept: 50, limit: 5 },
  { kept: 100, limit: 6 },
  { kept: 200, limit: 7 },
  { kept: 400, limit: null },  // null = unlimited
];"""
if old_unlocks in content:
    content = content.replace(old_unlocks, new_unlocks, 1)
    print("+ Replaced PROMISE_UNLOCKS")
elif new_unlocks in content:
    print("- PROMISE_UNLOCKS already updated")
else:
    print("❌ Could not find PROMISE_UNLOCKS block")
    sys.exit(1)

# 2. Update getPromiseLimit
old_limit = """  function getPromiseLimit(): number {
    const currentLevel = PROMISE_UNLOCKS[promiseProgress.unlockedLevel];
    return currentLevel ? currentLevel.limit : 3;
  }"""
new_limit = """  function getPromiseLimit(): number {
    const tier = PROMISE_UNLOCKS[promiseProgress.unlockedLevel];
    return tier ? (tier.limit ?? Infinity) : 3;
  }"""
if old_limit in content:
    content = content.replace(old_limit, new_limit, 1)
    print("+ Updated getPromiseLimit")
elif new_limit in content:
    print("- getPromiseLimit already updated")
else:
    print("❌ Could not find getPromiseLimit implementation")
    sys.exit(1)

# 3. Update getNextPromiseUnlock (keep return type, map internally)
old_next = """  function getNextPromiseUnlock(): { streak: number; limit: number } | null {
    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];
    return next || null;
  }"""
new_next = """  function getNextPromiseUnlock(): { streak: number; limit: number } | null {
    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];
    if (!next) return null;
    return { streak: next.kept, limit: next.limit ?? Infinity };
  }"""
if old_next in content:
    content = content.replace(old_next, new_next, 1)
    print("+ Updated getNextPromiseUnlock (internal mapping)")
elif new_next in content:
    print("- getNextPromiseUnlock already updated")
else:
    print("❌ Could not find getNextPromiseUnlock implementation")
    sys.exit(1)

if content == original:
    print("ℹ️  No changes needed – already up to date.")
    sys.exit(0)

if WRITE:
    backup = write_file(FILE, content, nl)
    print("🔨 Running tsc --noEmit...")
    result = subprocess.run(["npx", "tsc", "--noEmit"], cwd=BASE, capture_output=True, text=True)
    if result.returncode != 0:
        print("❌ TypeScript compilation failed:")
        print(result.stdout)
        print(result.stderr)
        shutil.copy2(backup, FILE)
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
