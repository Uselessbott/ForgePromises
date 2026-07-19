#!/usr/bin/env python3
"""
Phase 1 – Replace category grouping with priority grouping in app/(tabs)/habits.tsx

Changes:
  0. Rename showByCategory -> showByPriority (definition and usage)
  1. Remove category functions from useHabits destructuring
  2. Delete sortedCategories line
  3. Delete handleDeleteCategory function
  4. Remove category-form navigation button (robust anchor)
  5. Insert PRIORITY_ORDER constant after imports (module scope), idempotent
  6. Replace category grouping JSX with priority grouping

Idempotent, dry-run by default, --write support, timestamped backup.
"""
import sys, os, shutil
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "app", "(tabs)", "habits.tsx")
WRITE = "--write" in sys.argv

# --------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------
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
        print(f"❌ Anchor not found: '{anchor_text}' (stripped: '{target}')")
        sys.exit(1)
    if len(matches) > 1:
        print(f"❌ Anchor '{anchor_text}' appears {len(matches)} times, expected exactly once.")
        sys.exit(1)
    return matches[0]

def indent_of(line):
    return line[:len(line) - len(line.lstrip())]

def find_closing_brace(lines, start_idx):
    """Find the line index of the closing brace '}' that matches the function/block
    starting at start_idx. Assumes start_idx line contains the opening '{'."""
    brace_count = 1  # the opening brace on start line
    for i in range(start_idx + 1, len(lines)):
        for ch in lines[i]:
            if ch == '{':
                brace_count += 1
            elif ch == '}':
                brace_count -= 1
                if brace_count == 0:
                    return i
    print("❌ Could not find matching closing brace.")
    sys.exit(1)

def remove_lines(lines, start_idx, end_idx_inclusive):
    del lines[start_idx:end_idx_inclusive+1]

def line_contains_substring(lines, idx, substring):
    return substring in lines[idx]

# --------------------------------------------------------------------
# main
# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
lines = content.splitlines(True)  # keep line endings
original_content = content

# Change 0a: Rename showByCategory definition
anchor_show_def = "const showByCategory = !searchQuery.trim() && filter === 'all' && !showSearch;"
idx_show_def, _ = find_unique_anchor(lines, anchor_show_def)
indent = indent_of(lines[idx_show_def])
lines[idx_show_def] = indent + "const showByPriority = !searchQuery.trim() && filter === 'all' && !showSearch;" + nl
print("+ Renamed showByCategory to showByPriority (definition)")

# Change 0b: Rename usage in JSX (substring-based)
found_usage = False
for i, line in enumerate(lines):
    if "showByCategory ? (" in line:
        lines[i] = line.replace("showByCategory", "showByPriority", 1)
        found_usage = True
        print(f"+ Renamed showByCategory usage at line {i}")
        break
if not found_usage:
    print("❌ Could not find 'showByCategory ? (' usage in file.")
    sys.exit(1)

# Change 1: Remove category functions from useHabits destructuring
anchor1 = "toggleCategoryCollapsed, deleteCategory, updateCategory, getStreakData,"
idx1, line1 = find_unique_anchor(lines, anchor1)
new_line1 = indent_of(line1) + "getStreakData," + nl
lines[idx1] = new_line1

anchor_categories = "habits, categories, logs,"
idx_cat, _ = find_unique_anchor(lines, anchor_categories)
new_cat_line = indent_of(lines[idx_cat]) + "habits, logs," + nl
lines[idx_cat] = new_cat_line
print("+ Removed category functions from useHabits destructuring")

# Change 2: Delete sortedCategories line
anchor2 = "const sortedCategories = useMemo(() => [...categories].sort((a, b) => a.order - b.order), [categories]);"
idx2, _ = find_unique_anchor(lines, anchor2)
del lines[idx2]
print("+ Deleted sortedCategories line")

# Change 3: Delete handleDeleteCategory function
anchor3 = "function handleDeleteCategory(catId: string, catName: string) {"
idx3, _ = find_unique_anchor(lines, anchor3)
close3 = find_closing_brace(lines, idx3)
remove_lines(lines, idx3, close3)
print(f"+ Removed handleDeleteCategory function (lines {idx3}-{close3})")

# Change 4: Remove category-form navigation button (robust)
# Anchor: the exact line containing 'router.push('/category-form')'
anchor4_text = "router.push('/category-form')"
found4 = False
for i, line in enumerate(lines):
    if anchor4_text in line:
        # Verify this is inside a TouchableOpacity by scanning backward
        btn_start = i
        while btn_start > 0:
            stripped = lines[btn_start].strip()
            if stripped.startswith("<TouchableOpacity"):
                break
            btn_start -= 1
        else:
            print("❌ Could not find opening <TouchableOpacity for category-form button")
            sys.exit(1)
        # Scan forward for closing </TouchableOpacity>
        btn_end = i
        while btn_end < len(lines):
            if lines[btn_end].strip() == "</TouchableOpacity>":
                break
            btn_end += 1
        else:
            print("❌ Could not find closing </TouchableOpacity>")
            sys.exit(1)
        # Ensure uniqueness: there should be only one such router.push
        # We'll check that anchor4_text appears exactly once in the file
        count = sum(1 for l in lines if anchor4_text in l)
        if count != 1:
            print(f"❌ Found {count} occurrences of '{anchor4_text}', expected exactly 1.")
            sys.exit(1)
        remove_lines(lines, btn_start, btn_end)
        print(f"+ Removed category-form navigation button (lines {btn_start}-{btn_end})")
        found4 = True
        break
if not found4:
    print(f"❌ Could not find '{anchor4_text}' in the file.")
    sys.exit(1)

# Change 5: Insert PRIORITY_ORDER constant after imports (idempotent)
constant_text = "const PRIORITY_ORDER = ['promise', 'important', 'optional'] as const;"
already_exists = any(line.strip() == constant_text for line in lines)
if already_exists:
    print("PRIORITY_ORDER constant already exists, skipping.")
else:
    # Find last import line
    last_import_idx = -1
    for i, line in enumerate(lines):
        if line.strip().startswith('import '):
            last_import_idx = i
    if last_import_idx == -1:
        print("❌ No import lines found")
        sys.exit(1)
    # Insert after the last import, with a blank line separator if needed
    if last_import_idx + 1 < len(lines) and lines[last_import_idx + 1].strip() == '':
        lines.insert(last_import_idx + 2, constant_text + nl)
    else:
        lines.insert(last_import_idx + 1, nl)
        lines.insert(last_import_idx + 2, constant_text + nl)
    print(f"+ Inserted PRIORITY_ORDER constant after imports")

# Change 6: Replace category grouping JSX with priority grouping
anchor6_text = "showByPriority ? ("
found6 = False
for i, line in enumerate(lines):
    if anchor6_text in line:
        # Find opening fragment '<>' after this line
        open_frag_idx = None
        for j in range(i+1, len(lines)):
            if lines[j].strip() == '<>':
                open_frag_idx = j
                break
        if open_frag_idx is None:
            print("❌ Could not find opening fragment '<>' after showByPriority")
            sys.exit(1)
        # Find closing '</>' with same indentation
        frag_indent = indent_of(lines[open_frag_idx])
        close_frag_idx = None
        for j in range(open_frag_idx+1, len(lines)):
            if lines[j].strip() == '</>' and indent_of(lines[j]) == frag_indent:
                close_frag_idx = j
                break
        if close_frag_idx is None:
            print("❌ Could not find closing fragment '</>'")
            sys.exit(1)

        # Replacement JSX fragment
        replacement = [
            frag_indent + "<>" + nl,
            frag_indent + "  {PRIORITY_ORDER.map(priority => {" + nl,
            frag_indent + "    const priorityHabits = activeHabits.filter(h => (h.priority || 'optional') === priority);" + nl,
            frag_indent + "    if (priorityHabits.length === 0) return null;" + nl,
            frag_indent + "    const emoji = priority === 'promise' ? '❤️' : priority === 'important' ? '⭐' : '🌱';" + nl,
            frag_indent + "    const label = priority.charAt(0).toUpperCase() + priority.slice(1);" + nl,
            frag_indent + "    return (" + nl,
            frag_indent + "      <View key={priority} style={styles.section}>" + nl,
            frag_indent + "        <Text style={[styles.sectionTitle, { color: colors.mutedForeground }]}>" + nl,
            frag_indent + "          {emoji} {label.toUpperCase()}" + nl,
            frag_indent + "        </Text>" + nl,
            frag_indent + "        {priorityHabits.map(habit => (" + nl,
            frag_indent + "          <HabitListItem" + nl,
            frag_indent + "            key={habit.id}" + nl,
            frag_indent + "            habit={habit}" + nl,
            frag_indent + "            colors={colors}" + nl,
            frag_indent + "            streakData={getStreakData(habit.id)}" + nl,
            frag_indent + "            todayLog={getLogForHabit(habit.id, today)}" + nl,
            frag_indent + "            onEdit={() => handleEdit(habit.id)}" + nl,
            frag_indent + "            onArchive={() => handleArchive(habit.id, habit.name)}" + nl,
            frag_indent + "            onDelete={() => handleDelete(habit.id, habit.name)}" + nl,
            frag_indent + "          />" + nl,
            frag_indent + "        ))}" + nl,
            frag_indent + "      </View>" + nl,
            frag_indent + "    );" + nl,
            frag_indent + "  })}" + nl,
            frag_indent + "</>" + nl,
        ]
        lines[open_frag_idx:close_frag_idx+1] = replacement
        print(f"+ Replaced category grouping JSX (lines {open_frag_idx}-{close_frag_idx})")
        found6 = True
        break
if not found6:
    print(f"❌ Could not find '{anchor6_text}' in the file.")
    sys.exit(1)

# ---------- Reassemble and output ----------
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
