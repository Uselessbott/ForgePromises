#!/usr/bin/env python3
"""
Phase A2 – Finish migration to kept‑based progression (structural edits).
Locates functions by signature, uses brace counting to replace bodies.
Idempotent, dry‑run by default, --write applies changes, backup + tsc check.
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

def find_function(lines, signature):
    """Return start index of the line that starts (after strip) with `signature`."""
    for i, line in enumerate(lines):
        if line.strip().startswith(signature):
            return i
    return None

def find_closing_brace(lines, start):
    """Find index of the matching '}' for the opening brace in lines[start].
    Assumes the opening brace is on the same line as the function signature.
    """
    # find the column of the opening brace in lines[start]
    line = lines[start]
    brace_col = line.index('{')
    # count braces
    count = 1
    i = start + 1
    while i < len(lines):
        for j, ch in enumerate(lines[i]):
            if ch == '{':
                count += 1
            elif ch == '}':
                count -= 1
                if count == 0:
                    # check if it's at the same indentation level as the function signature
                    # (the signature line's leading whitespace)
                    if lines[i][:brace_col].isspace() and j == brace_col:
                        return i
        i += 1
    return None

def replace_function_body(lines, signature, new_body_lines):
    """Replace the body of the function starting with `signature` with new body.
    Returns True if replacement was made.
    """
    idx = find_function(lines, signature)
    if idx is None:
        return False
    end = find_closing_brace(lines, idx)
    if end is None:
        return False
    # Replace from idx to end inclusive with new body
    # new_body_lines should include the function signature line and the closing brace
    lines[idx:end+1] = new_body_lines
    return True

def remove_function(lines, signature):
    """Remove the entire function declaration and its body."""
    idx = find_function(lines, signature)
    if idx is None:
        return False
    end = find_closing_brace(lines, idx)
    if end is None:
        return False
    del lines[idx:end+1]
    return True

def replace_interface_block(lines, key_line_prefix, new_block_lines):
    """Find the line starting with `key_line_prefix` (e.g., '  getPromiseProgress: () => {')
    and replace the block from that line to the matching closing '};' at the same indentation.
    """
    idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith(key_line_prefix):
            idx = i
            break
    if idx is None:
        return False
    # Find the closing '};' with the same indentation as the start line
    start_indent = len(lines[idx]) - len(lines[idx].lstrip())
    for i in range(idx+1, len(lines)):
        if lines[i].strip() == '};' and (len(lines[i]) - len(lines[i].lstrip())) == start_indent:
            end = i
            break
    else:
        return False
    lines[idx:end+1] = new_block_lines
    return True

def remove_interface_line(lines, exact_line):
    """Remove a single line that matches `exact_line` after stripping."""
    for i, line in enumerate(lines):
        if line.strip() == exact_line.strip():
            del lines[i]
            return True
    return False

def remove_provider_line(lines, exact_line):
    """Remove a single line from the provider value."""
    return remove_interface_line(lines, exact_line)

# ------------------------------------------------------------
content, nl = read_file(FILE)
lines = content.splitlines(True)
original = content

# 1. Replace getNextPromiseUnlock body
new_next = [
    "  function getNextPromiseUnlock(): { kept: number; limit: number | null } | null {\n",
    "    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];\n",
    "    if (!next) return null;\n",
    "    return { kept: next.kept, limit: next.limit };\n",
    "  }\n"
]
if replace_function_body(lines, "function getNextPromiseUnlock():", new_next):
    print("+ Replaced getNextPromiseUnlock (structural)")
else:
    print("❌ Could not find getNextPromiseUnlock")
    sys.exit(1)

# 2. Replace getPromiseProgress body
new_prog = [
    "  function getPromiseProgress(): {\n",
    "    currentKept: number;\n",
    "    bestKept: number;\n",
    "    unlockedLevel: number;\n",
    "    currentLimit: number;\n",
    "    currentPromiseCount: number;\n",
    "    nextUnlock: { kept: number; limit: number | null } | null;\n",
    "    progress: number;\n",
    "    remainingKept: number;\n",
    "  } {\n",
    "    const currentKept = getPromisesKept();\n",
    "    const bestKept = promiseProgress.maxKept;\n",
    "    const unlockedLevel = promiseProgress.unlockedLevel;\n",
    "    const currentLimit = getPromiseLimit();\n",
    "    const currentPromiseCount = getCurrentPromiseCount();\n",
    "    const nextUnlock = getNextPromiseUnlock();\n",
    "\n",
    "    const currentTier = PROMISE_UNLOCKS[unlockedLevel] ?? PROMISE_UNLOCKS[0];\n",
    "    const milestoneStart = currentTier.kept;\n",
    "\n",
    "    let progress = 100;\n",
    "    let remainingKept = 0;\n",
    "    if (nextUnlock) {\n",
    "      const milestoneEnd = nextUnlock.kept;\n",
    "      progress = milestoneEnd > milestoneStart\n",
    "        ? Math.min(100, Math.round(((currentKept - milestoneStart) / (milestoneEnd - milestoneStart)) * 100))\n",
    "        : 100;\n",
    "      remainingKept = Math.max(0, milestoneEnd - currentKept);\n",
    "    }\n",
    "    return {\n",
    "      currentKept,\n",
    "      bestKept,\n",
    "      unlockedLevel,\n",
    "      currentLimit,\n",
    "      currentPromiseCount,\n",
    "      nextUnlock,\n",
    "      progress,\n",
    "      remainingKept,\n",
    "    };\n",
    "  }\n"
]
if replace_function_body(lines, "function getPromiseProgress():", new_prog):
    print("+ Replaced getPromiseProgress (structural)")
else:
    print("❌ Could not find getPromiseProgress")
    sys.exit(1)

# 3. Remove getSuccessfulPromiseDayStreak
if remove_function(lines, "function getSuccessfulPromiseDayStreak():"):
    print("+ Removed getSuccessfulPromiseDayStreak (structural)")
else:
    print("- getSuccessfulPromiseDayStreak not found (already removed?)")

# 4. Interface updates
# getNextPromiseUnlock interface line
iface_next_old = "getNextPromiseUnlock: () => { streak: number; limit: number } | null;"
iface_next_new = "  getNextPromiseUnlock: () => { kept: number; limit: number | null } | null;"
for i, line in enumerate(lines):
    if line.strip() == iface_next_old:
        lines[i] = iface_next_new + nl
        print("+ Updated interface getNextPromiseUnlock")
        break
else:
    print("- Interface getNextPromiseUnlock already updated or not found")

# getPromiseProgress block
if replace_interface_block(lines, "getPromiseProgress: () => {", [
    "  getPromiseProgress: () => {\n",
    "    currentKept: number;\n",
    "    bestKept: number;\n",
    "    unlockedLevel: number;\n",
    "    currentLimit: number;\n",
    "    currentPromiseCount: number;\n",
    "    nextUnlock: { kept: number; limit: number | null } | null;\n",
    "    progress: number;\n",
    "    remainingKept: number;\n",
    "  };\n"
]):
    print("+ Updated interface getPromiseProgress (structural)")
else:
    print("- Interface getPromiseProgress already updated or not found")

# Remove getSuccessfulPromiseDayStreak from interface
remove_interface_line(lines, "getSuccessfulPromiseDayStreak: () => number;")
print("+ Removed getSuccessfulPromiseDayStreak from interface (if present)")

# 5. Remove from provider
provider_line = "getSuccessfulPromiseDayStreak,"
for i, line in enumerate(lines):
    if line.strip() == provider_line:
        del lines[i]
        print("+ Removed getSuccessfulPromiseDayStreak from provider")
        break
else:
    print("- getSuccessfulPromiseDayStreak provider already removed")

new_content = ''.join(lines)

if new_content == original:
    print("ℹ️  No changes needed – already up to date.")
    sys.exit(0)

if WRITE:
    backup = write_file(FILE, new_content, nl)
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
        original.splitlines(True), new_content.splitlines(True),
        fromfile=FILE, tofile=FILE
    )
    for line in diff:
        sys.stdout.write(line)
