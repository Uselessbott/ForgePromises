#!/usr/bin/env python3
"""
Phase 1 – Add priority support to HabitsContext.tsx (simple deterministic patcher)

Modifies ONLY context/HabitsContext.tsx:
  1. In createHabit, after "...data," insert "priority: data.priority || 'optional',"
  2. In refreshWidget, after "name: hb.name," insert "priority: hb.priority || 'optional',"

Uses unique anchors, verifies each occurs exactly once, searches forward within
a bounded window (current function), aborts on ambiguity.
Idempotent, dry-run by default, timestamped backup.
"""
import sys, os, shutil
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "context", "HabitsContext.tsx")
WRITE = "--write" in sys.argv

# --------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------
def read_file(path):
    with open(path, 'rb') as f:
        raw = f.read()
    # Detect line ending
    if b'\r\n' in raw:
        nl = '\r\n'
    else:
        nl = '\n'
    text = raw.decode('utf-8')
    return text, nl

def write_file(path, text, nl):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{path}.{timestamp}.bak"
    shutil.copy2(path, backup)
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))
    print(f"✅ Wrote {path} (backup: {backup})")

def find_unique_anchor(lines, anchor_text):
    """Return (index, line) of the single line whose stripped content matches anchor_text.
    Abort if zero or multiple."""
    matches = [(i, line) for i, line in enumerate(lines) if line.strip() == anchor_text]
    if len(matches) == 0:
        print(f"❌ Anchor not found: '{anchor_text}'")
        sys.exit(1)
    if len(matches) > 1:
        print(f"❌ Anchor '{anchor_text}' appears {len(matches)} times, expected exactly once.")
        sys.exit(1)
    return matches[0]

def find_target_in_window(lines, start_idx, target_text, window=100):
    """Find first line after start_idx (within `window` lines) whose stripped content
    equals target_text. Return (idx, line). Abort if not found within window."""
    for i in range(start_idx + 1, min(start_idx + window + 1, len(lines))):
        if lines[i].strip() == target_text:
            return i, lines[i]
    print(f"❌ After anchor at line {start_idx}, could not find line '{target_text}' within {window} lines.")
    sys.exit(1)

def indent_of(line):
    return line[:len(line) - len(line.lstrip())]

def line_already_exists(lines, after_idx, text_to_check):
    """Check if the line immediately after after_idx, when stripped, equals text_to_check."""
    next_idx = after_idx + 1
    if next_idx < len(lines) and lines[next_idx].strip() == text_to_check:
        return True
    return False

# --------------------------------------------------------------------
# main
# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
# Split preserving line endings (splitlines(True) keeps them)
lines = content.splitlines(True)
original_content = content  # for final comparison

# 1. Insert after ...data, in createHabit
anchor1 = "const h: Habit = {"
target1 = "...data,"
insert1 = "priority: data.priority || 'optional',"

idx_anchor1, _ = find_unique_anchor(lines, anchor1)
idx_target1, target_line1 = find_target_in_window(lines, idx_anchor1, target1, window=100)

if line_already_exists(lines, idx_target1, insert1):
    print("createHabit: priority line already present, skipping.")
else:
    indent = indent_of(target_line1)
    new_line = indent + insert1 + nl
    lines.insert(idx_target1 + 1, new_line)
    print(f"+ createHabit: inserted '{insert1}' after line {idx_target1}")

# 2. Insert after name: hb.name, in refreshWidget
anchor2 = "const habitList = scheduled.map(hb => ({"
target2 = "name: hb.name,"
insert2 = "priority: hb.priority || 'optional',"

idx_anchor2, _ = find_unique_anchor(lines, anchor2)
idx_target2, target_line2 = find_target_in_window(lines, idx_anchor2, target2, window=100)

if line_already_exists(lines, idx_target2, insert2):
    print("refreshWidget: priority line already present, skipping.")
else:
    indent = indent_of(target_line2)
    new_line = indent + insert2 + nl
    lines.insert(idx_target2 + 1, new_line)
    print(f"+ refreshWidget: inserted '{insert2}' after line {idx_target2}")

# Reassemble
new_content = ''.join(lines)

if new_content == original_content:
    print("ℹ️  No changes needed – file already up to date.")
    sys.exit(0)

if WRITE:
    write_file(FILE, new_content, nl)
else:
    print("\n=== DRY RUN – no files modified. ===")
    print("Run with '--write' to apply changes.")
    import difflib
    diff = difflib.unified_diff(
        original_content.splitlines(True), new_content.splitlines(True),
        fromfile=FILE, tofile=FILE
    )
    for line in diff:
        sys.stdout.write(line)
