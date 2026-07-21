#!/usr/bin/env python3

import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path.home() / "ForgePromises" / "artifacts" / "mobile"
FILE = ROOT / "context" / "HabitsContext.tsx"

text = FILE.read_text(encoding="utf-8")

marker = "const PROMISE_UNLOCKS = ["

first = text.find(marker)
if first == -1:
    print("❌ No PROMISE_UNLOCKS found.")
    sys.exit(1)

second = text.find(marker, first + 1)
if second == -1:
    print("✅ No duplicate PROMISE_UNLOCKS found.")
    sys.exit(0)

end = text.find("];", second)
if end == -1:
    print("❌ Could not find end of duplicate block.")
    sys.exit(1)

end += 2

backup = FILE.with_suffix(
    FILE.suffix + "." +
    datetime.now().strftime("%Y%m%d_%H%M%S") +
    ".bak"
)
shutil.copy2(FILE, backup)

new_text = text[:second] + text[end:]

FILE.write_text(new_text, encoding="utf-8")

print(f"✅ Removed duplicate PROMISE_UNLOCKS")
print(f"📦 Backup: {backup}")

print("🔨 Running TypeScript compiler...")

result = subprocess.run(
    ["npx", "tsc", "--noEmit"],
    cwd=ROOT,
    text=True
)

if result.returncode != 0:
    print("❌ TypeScript compilation failed.")
    shutil.copy2(backup, FILE)
    print("🔄 Restored original file.")
    sys.exit(result.returncode)

print("✅ TypeScript compilation successful.")
print("🎉 Phase 1 repair completed.")
