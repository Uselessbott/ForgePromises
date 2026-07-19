#!/usr/bin/env python3
"""
Add Priority type and priority? field to context/types.ts.
Resilient to formatting, idempotent, preserves indentation, timestamped backup.
"""
import sys, os, shutil, re
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "context", "types.ts")
WRITE = "--write" in sys.argv

if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

with open(FILE, 'r') as f:
    content = f.read()

changes = 0

# --- 1. Add Priority type after HabitFrequency ---
pattern_freq = r"(export type HabitFrequency[\s\S]*?;\r?\n)"
match_freq = re.search(pattern_freq, content)
if not match_freq:
    print("❌ Could not find HabitFrequency declaration (export type HabitFrequency ... ;)")
    sys.exit(1)

existing_priority = re.search(r"^\s*export\s+type\s+Priority\b", content, re.MULTILINE)
if existing_priority:
    print("Priority type already exists, skipping.")
else:
    priority_type = "export type Priority = 'promise' | 'important' | 'optional';\n"
    insert_pos = match_freq.end()
    if content[insert_pos:insert_pos+1] == "\n":
        content = content[:insert_pos+1] + priority_type + content[insert_pos+1:]
    else:
        content = content[:insert_pos] + "\n" + priority_type + content[insert_pos:]
    print("+ Added Priority type after HabitFrequency.")
    changes += 1

# --- 2. Add priority? field after categoryId ---
pattern_cat = r"^(\s*)categoryId\s*:\s*string;\r?\n"
match_cat = re.search(pattern_cat, content, re.MULTILINE)
if not match_cat:
    print("❌ Could not find 'categoryId: string;' line (any whitespace, any line ending).")
    sys.exit(1)

existing_priority_field = re.search(
    r"^\s*priority\?\s*:\s*Priority\b",
    content,
    re.MULTILINE,
)
if existing_priority_field:
    print("priority? field already exists, skipping.")
else:
    indent = match_cat.group(1)
    new_field = f"{indent}priority?: Priority; // defaults to optional\n"
    insert_pos = match_cat.end()
    content = content[:insert_pos] + new_field + content[insert_pos:]
    print(f"+ Added priority? field with indent '{indent}'")
    changes += 1

if changes == 0:
    print("ℹ️  No changes needed – file already up to date.")
    sys.exit(0)

if WRITE:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{FILE}.{timestamp}.bak"
    shutil.copy2(FILE, backup)
    with open(FILE, 'w') as f:
        f.write(content)
    print(f"✅ Changes written to {FILE} (backup: {backup})")
else:
    print("\n=== DRY RUN – no files modified. ===")
    print("Run with '--write' to apply changes.")
    import difflib
    with open(FILE, 'r') as f:
        orig = f.read()
    diff = difflib.unified_diff(orig.splitlines(True), content.splitlines(True),
                                fromfile=FILE, tofile=FILE)
    for line in diff:
        sys.stdout.write(line)
