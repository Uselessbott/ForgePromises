#!/usr/bin/env python3
"""
Step 1 of 3 – Add Promise Progress storage and state (no business logic).

Adds:
- KEYS.PROMISE_PROGRESS
- promiseProgress state
- Load on startup

Idempotent, dry-run by default, --write applies changes.
"""
import sys, os, shutil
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

def find_unique_anchor(lines, anchor_text):
    target = anchor_text.strip()
    matches = [(i, line) for i, line in enumerate(lines) if line.strip() == target]
    if len(matches) == 0:
        print(f"❌ Anchor not found: '{anchor_text}'")
        sys.exit(1)
    if len(matches) > 1:
        print(f"❌ Anchor '{anchor_text}' appears {len(matches)} times, expected exactly once.")
        sys.exit(1)
    return matches[0][0]

def block_exists(text: str):
    return text in ''.join(lines)

def insert_lines_after(lines, anchor_text, new_lines, nl, check_first_line=None):
    idx = find_unique_anchor(lines, anchor_text)
    if check_first_line is None:
        check_first_line = new_lines[0].strip()
    if block_exists(check_first_line):
        print(f"  - Block already exists ('{check_first_line[:30]}...'), skipping.")
        return
    for i, line in enumerate(new_lines):
        lines.insert(idx + 1 + i, line + nl)
    print(f"  + Inserted {len(new_lines)} lines after '{anchor_text}'")

# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
lines = content.splitlines(True)
original = content

# 1. Add PROMISE_PROGRESS key after DAILY_PROMISE
key_anchor = "  DAILY_PROMISE: '@fg:daily_promise',"
insert_lines_after(lines, key_anchor, ["  PROMISE_PROGRESS: '@fg:promise_progress',"], nl,
                   check_first_line="PROMISE_PROGRESS:")

# 2. Add state after dailyPromise state
state_anchor = "const [dailyPromise, setDailyPromise] = useState<{ habitId: string; date: string; selectedAt: string } | null>(null);"
new_state = [
    "  const [promiseProgress, setPromiseProgress] = useState<{ maxStreak: number; unlockedLevel: number; shownDialogs: number[] }>({ maxStreak: 0, unlockedLevel: 0, shownDialogs: [] });",
]
insert_lines_after(lines, state_anchor, new_state, nl, check_first_line="const [promiseProgress")

# 3. Load promise progress on startup (before reset check)
reset_anchor = "        if (!resetRanRef.current) {"
idx_reset = find_unique_anchor(lines, reset_anchor)
load_lines = [
    "        const pp = await AsyncStorage.getItem(KEYS.PROMISE_PROGRESS);",
    "        if (pp) {",
    "          const parsed = JSON.parse(pp);",
    "          setPromiseProgress(parsed);",
    "        }",
    "",
]
for i, line in enumerate(load_lines):
    lines.insert(idx_reset + i, line + nl)
print("+ Added promise progress loading before reset check")

new_content = ''.join(lines)

if new_content == original:
    print("ℹ️  No changes needed – already up to date.")
    sys.exit(0)

if WRITE:
    write_file(FILE, new_content, nl)
else:
    print("\n=== DRY RUN – no files modified. ===")
    print("Run with '--write' to apply changes.")
    import difflib
    diff = difflib.unified_diff(
        original.splitlines(True), new_content.splitlines(True),
        fromfile=FILE, tofile=FILE
    )
    for line in diff:
        sys.stdout.write(line)
