#!/usr/bin/env python3
"""
Phase 1 – Replace Category picker with Priority in app/habit-form.tsx

Modifies ONLY app/habit-form.tsx.
Removes categories, categoryId, sortedCats. Inserts priority state, UI, and style.
Idempotent, dry-run by default, --write support, timestamped backup.
"""
import sys, os, shutil
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "app", "habit-form.tsx")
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
    """Return (index, line) of the single line whose stripped content matches anchor_text (also stripped)."""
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

# --------------------------------------------------------------------
# main
# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
lines = content.splitlines(True)  # keep line endings
original_content = content

# ---------- Change 1: Remove `categories` from useHabits destructuring ----------
anchor1 = "const { habits, categories, createHabit, updateHabit } = useHabits();"
idx1, _ = find_unique_anchor(lines, anchor1)
new_line1 = "  const { habits, createHabit, updateHabit } = useHabits();" + nl
lines[idx1] = new_line1
print("+ Removed `categories` from useHabits destructuring")

# ---------- Change 2: Replace categoryId state with priority ----------
anchor2 = "const [categoryId, setCategoryId] = useState(existing?.categoryId ?? (categories[0]?.id ?? ''));"
idx2, _ = find_unique_anchor(lines, anchor2)
new_line2 = "  const [priority, setPriority] = useState<'promise' | 'important' | 'optional'>(existing?.priority ?? 'optional');" + nl
lines[idx2] = new_line2
print("+ Replaced categoryId state with priority")

# ---------- Change 3: Delete sortedCats line ----------
anchor3 = "const sortedCats = [...categories].sort((a, b) => a.order - b.order);"
idx3, _ = find_unique_anchor(lines, anchor3)
del lines[idx3]
print("+ Deleted sortedCats line")

# ---------- Change 4: Replace `categoryId,` with `priority,` in data object ----------
anchor4 = "categoryId,"
idx4, _ = find_unique_anchor(lines, anchor4)
indent = indent_of(lines[idx4])
new_line4 = indent + "priority," + nl
lines[idx4] = new_line4
print("+ Replaced categoryId with priority in save data")

# ---------- Change 5: Replace Category UI block with Priority picker ----------
anchor5 = "{/* Category */}"
idx5, _ = find_unique_anchor(lines, anchor5)
anchor_indent = indent_of(lines[idx5])
close_idx = None
for i in range(idx5 + 1, len(lines)):
    line = lines[i]
    if line.strip() == '':
        continue
    if indent_of(line) == anchor_indent and '</View>' in line:
        close_idx = i
        break
if close_idx is None:
    print("❌ Could not find closing </View> for Category block.")
    sys.exit(1)

priority_ui_lines = [
    anchor_indent + "{/* Priority */}" + nl,
    anchor_indent + "<View style={styles.field}>" + nl,
    anchor_indent + '  <Text style={[styles.label, { color: colors.mutedForeground }]}>Priority</Text>' + nl,
    anchor_indent + "  <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.chipScroll}>" + nl,
    anchor_indent + "    {(['promise', 'important', 'optional'] as const).map(p => (" + nl,
    anchor_indent + "      <TouchableOpacity" + nl,
    anchor_indent + "        key={p}" + nl,
    anchor_indent + "        onPress={() => setPriority(p)}" + nl,
    anchor_indent + "        style={[" + nl,
    anchor_indent + "          styles.catChip," + nl,
    anchor_indent + "          {" + nl,
    anchor_indent + "            backgroundColor: priority === p ? colors.primary : colors.card," + nl,
    anchor_indent + "            borderColor: priority === p ? colors.primary : colors.border," + nl,
    anchor_indent + "          }," + nl,
    anchor_indent + "        ]}" + nl,
    anchor_indent + "        activeOpacity={0.7}" + nl,
    anchor_indent + "      >" + nl,
    anchor_indent + "        <Text style={[styles.catChipText, { color: priority === p ? '#fff' : colors.foreground }]}>" + nl,
    anchor_indent + "          {p === 'promise' ? '❤️ Promise' : p === 'important' ? '⭐ Important' : '🌱 Optional'}" + nl,
    anchor_indent + "        </Text>" + nl,
    anchor_indent + "      </TouchableOpacity>" + nl,
    anchor_indent + "    ))}" + nl,
    anchor_indent + "  </ScrollView>" + nl,
    anchor_indent + "</View>" + nl,
]
lines[idx5:close_idx+1] = priority_ui_lines
print(f"+ Replaced Category UI block with Priority picker (lines {idx5}-{close_idx})")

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
