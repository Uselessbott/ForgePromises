#!/usr/bin/env python3
"""
Phase 2 – Remove the Category system from HabitsContext.tsx.

Each category-related element is removed individually:
- Import, KEYS, DEFAULT_CATEGORIES array, interface members,
- state, helper, CRUD functions,
- category loading in Promise.all and resetAllData,
- context provider values.

Idempotent, dry-run by default, --write support, timestamped backup.
"""
import sys, os, shutil, re
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "context", "HabitsContext.tsx")
WRITE = "--write" in sys.argv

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

def indent_of(line):
    return line[:len(line) - len(line.lstrip())]

def find_unique_anchor_or_none(lines, anchor_text):
    """Return (index, line) if exactly one line's stripped content matches anchor_text."""
    target = anchor_text.strip()
    matches = [(i, line) for i, line in enumerate(lines) if line.strip() == target]
    if len(matches) == 0:
        return None
    if len(matches) > 1:
        print(f"❌ Anchor '{anchor_text}' appears {len(matches)} times, expected exactly once.")
        sys.exit(1)
    return matches[0]

def find_block_end_by_delimiter(lines, start_idx, end_line_pattern, same_indent=False):
    """
    Find the next line after start_idx whose stripped content matches end_line_pattern.
    If same_indent is True, also require same indentation as start_idx.
    Returns index of that line.
    """
    base_indent = indent_of(lines[start_idx]) if same_indent else None
    for i in range(start_idx + 1, len(lines)):
        stripped = lines[i].strip()
        if stripped == end_line_pattern:
            if same_indent:
                if indent_of(lines[i]) == base_indent:
                    return i
            else:
                return i
    print(f"❌ Could not find closing delimiter '{end_line_pattern}' after line {start_idx}")
    sys.exit(1)

# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
lines = content.splitlines(True)      # keep endings
original = content

modifications = []   # (type, start, end_or_replacement_lines)

def record_delete(start, end=None):
    modifications.append(('delete', start, end, None))

def record_replace(start, end, new_lines):
    modifications.append(('replace', start, end, new_lines))

# --- 1. Import: remove `Category,` from the line that imports from './types' ---
# We'll locate the line containing "Habit, Category, HabitLog," and remove "Category, ".
for i, line in enumerate(lines):
    if "Habit, Category, HabitLog," in line and "from './types'" in line:
        new_line = line.replace("Category, ", "", 1)
        record_replace(i, i, [new_line])
        print("+ Will remove Category from import line.")
        break
else:
    # Already removed? check if Category not in any import
    if any("Category" in l for l in lines if l.strip().startswith("import")):
        print("❌ Could not find import line with Category.")
        sys.exit(1)

# --- 2. KEYS.CATEGORIES line ---
anchor = "CATEGORIES: '@fg:categories',"
res = find_unique_anchor_or_none(lines, anchor)
if res:
    record_delete(res[0])
    print("+ Will delete KEYS.CATEGORIES.")
else:
    print("KEYS.CATEGORIES already removed.")

# --- 3. DEFAULT_CATEGORIES array ---
anchor = "const DEFAULT_CATEGORIES: Category[] = ["
res = find_unique_anchor_or_none(lines, anchor)
if res:
    start_idx = res[0]
    end_idx = find_block_end_by_delimiter(lines, start_idx, "];", same_indent=True)
    record_delete(start_idx, end_idx)
    print("+ Will delete DEFAULT_CATEGORIES array.")
else:
    print("DEFAULT_CATEGORIES already removed.")

# --- 4. Interface members (single lines) ---
members = [
    "categories: Category[];",
    "createCategory: (data: Omit<Category, 'id' | 'order' | 'collapsed'>) => void;",
    "updateCategory: (id: string, updates: Partial<Category>) => void;",
    "deleteCategory: (id: string) => Promise<void>;",
    "reorderCategories: (orderedIds: string[]) => void;",
    "toggleCategoryCollapsed: (id: string) => void;",
]
for m in members:
    res = find_unique_anchor_or_none(lines, m)
    if res:
        record_delete(res[0])
        print(f"+ Will delete interface member: {m}")
    else:
        print(f"Interface member already removed: {m}")

# --- 5. Categories state ---
state = "const [categories, setCategories] = useState<Category[]>([]);"
res = find_unique_anchor_or_none(lines, state)
if res:
    record_delete(res[0])
    print("+ Will delete categories state.")
else:
    print("Categories state already removed.")

# --- 6. setCatsAndSave helper ---
helper = "function setCatsAndSave(c: Category[]) { setCategories(c); save(KEYS.CATEGORIES, c); }"
res = find_unique_anchor_or_none(lines, helper)
if res:
    record_delete(res[0])
    print("+ Will delete setCatsAndSave.")
else:
    print("setCatsAndSave already removed.")

# --- 7. CRUD functions (blocks) ---
crud_sigs = [
    "function createCategory(data: Omit<Category, 'id' | 'order' | 'collapsed'>) {",
    "function updateCategory(id: string, updates: Partial<Category>) {",
    "async function deleteCategory(id: string) {",
    "function reorderCategories(orderedIds: string[]) {",
    "function toggleCategoryCollapsed(id: string) {",
]
for sig in crud_sigs:
    res = find_unique_anchor_or_none(lines, sig)
    if res:
        start_idx = res[0]
        # closing brace is '}' with same indent as the function signature line
        end_idx = find_block_end_by_delimiter(lines, start_idx, "}", same_indent=True)
        record_delete(start_idx, end_idx)
        print(f"+ Will delete function: {sig.strip()}")
    else:
        print(f"Function already removed: {sig.strip()}")

# --- 8. First useEffect category loading ---
# 8a. Delete line from Promise.all array: "AsyncStorage.getItem(KEYS.CATEGORIES),"
array_line = "AsyncStorage.getItem(KEYS.CATEGORIES),"
res = find_unique_anchor_or_none(lines, array_line)
if res:
    record_delete(res[0])
    print("+ Will delete AsyncStorage.getItem(KEYS.CATEGORIES) from Promise.all.")
else:
    print("KEYS.CATEGORIES line in Promise.all already removed.")

# 8b. Remove 'c, ' from destructuring: "const [h, c, l, s, f, tt] = await Promise.all(["
destr = "const [h, c, l, s, f, tt] = await Promise.all(["
res = find_unique_anchor_or_none(lines, destr)
if res:
    new_destr = destr.replace("c, ", "")  # becomes "const [h, l, s, f, tt] = ..."
    record_replace(res[0], res[0], [new_destr + nl])
    print("+ Will remove c from destructuring.")
else:
    print("Destructuring already updated or not found (maybe already modified).")

# 8c. Delete "const loadedCategories: ..."
loaded = "const loadedCategories: Category[] = c ? JSON.parse(c) : DEFAULT_CATEGORIES;"
res = find_unique_anchor_or_none(lines, loaded)
if res:
    record_delete(res[0])
    print("+ Will delete loadedCategories line.")
else:
    print("loadedCategories line already removed.")

# 8d. Delete "if (!c) save(KEYS.CATEGORIES, DEFAULT_CATEGORIES);"
save_cat = "if (!c) save(KEYS.CATEGORIES, DEFAULT_CATEGORIES);"
res = find_unique_anchor_or_none(lines, save_cat)
if res:
    record_delete(res[0])
    print("+ Will delete if (!c) save(...).")
else:
    print("if (!c) save already removed.")

# 8e. Delete "setCategories(loadedCategories);" inside the if block
set_loaded = "setCategories(loadedCategories);"
# This appears only once (inside useEffect). We'll find the first occurrence after the Promise block.
occurrences = [i for i, line in enumerate(lines) if line.strip() == set_loaded]
if len(occurrences) == 1:
    record_delete(occurrences[0])
    print("+ Will delete setCategories(loadedCategories) in useEffect.")
elif len(occurrences) == 0:
    print("setCategories(loadedCategories) already removed.")
else:
    print("❌ Too many occurrences of setCategories(loadedCategories).")
    sys.exit(1)

# 8f. Delete "setCategories(DEFAULT_CATEGORIES);" in catch block (there are two total, one in catch, one in resetAllData).
set_def = "setCategories(DEFAULT_CATEGORIES);"
occurrences = [i for i, line in enumerate(lines) if line.strip() == set_def]
# Expect exactly two: one in catch, one in resetAllData.
if len(occurrences) == 2:
    for idx in occurrences:
        record_delete(idx)
    print("+ Will delete both setCategories(DEFAULT_CATEGORIES) occurrences.")
elif len(occurrences) == 0:
    print("setCategories(DEFAULT_CATEGORIES) already removed everywhere.")
else:
    print(f"❌ Unexpected number ({len(occurrences)}) of setCategories(DEFAULT_CATEGORIES).")
    sys.exit(1)

# --- 9. resetAllData modifications ---
# 9a. Delete "AsyncStorage.removeItem(KEYS.CATEGORIES)," from the Promise.all inside resetAllData.
# Search for that exact line after the resetAllData function signature.
reset_sig = "async function resetAllData(): Promise<void> {"
res_r = find_unique_anchor_or_none(lines, reset_sig)
if res_r:
    start_r = res_r[0]
    # Find the line with "AsyncStorage.removeItem(KEYS.CATEGORIES)," between start_r and end of function.
    for i in range(start_r, len(lines)):
        if lines[i].strip() == "AsyncStorage.removeItem(KEYS.CATEGORIES),":
            record_delete(i)
            print("+ Will delete AsyncStorage.removeItem(KEYS.CATEGORIES) from resetAllData.")
            break
    else:
        print("AsyncStorage.removeItem(KEYS.CATEGORIES) in resetAllData already removed.")
    # 9b. Delete "save(KEYS.CATEGORIES, DEFAULT_CATEGORIES);" in resetAllData
    save_reset = "save(KEYS.CATEGORIES, DEFAULT_CATEGORIES);"
    for i in range(start_r, len(lines)):
        if lines[i].strip() == save_reset:
            record_delete(i)
            print("+ Will delete save(KEYS.CATEGORIES, ...) from resetAllData.")
            break
    else:
        print("save(KEYS.CATEGORIES,...) already removed from resetAllData.")
else:
    print("resetAllData signature not found – maybe already modified.")

# --- 10. Provider value object ---
# Remove `categories,` from the line with "habits, categories, logs, freezes, settings,"
val_line = "habits, categories, logs, freezes, settings,"
res = find_unique_anchor_or_none(lines, val_line)
if res:
    new_val = val_line.replace("categories, ", "")  # -> "habits, logs, freezes, settings,"
    record_replace(res[0], res[0], [new_val + nl])
    print("+ Will remove categories from Provider value line.")
else:
    print("categories already removed from Provider value line.")

# Remove the line with category functions: "createCategory, updateCategory, deleteCategory, reorderCategories, toggleCategoryCollapsed,"
func_val = "createCategory, updateCategory, deleteCategory, reorderCategories, toggleCategoryCollapsed,"
res = find_unique_anchor_or_none(lines, func_val)
if res:
    record_delete(res[0])
    print("+ Will delete category functions from Provider value.")
else:
    print("Category functions already removed from Provider value.")

# --- Apply modifications in reverse order to preserve indices ---
modifications.sort(key=lambda x: x[1], reverse=True)
for mod in modifications:
    typ, start, end, new_lines = mod
    if typ == 'delete':
        if end is None:
            del lines[start]
        else:
            del lines[start:end+1]
    elif typ == 'replace':
        del lines[start:end+1]
        for i, line in enumerate(new_lines):
            lines.insert(start + i, line)

new_content = ''.join(lines)

if new_content == original:
    print("ℹ️  No changes needed – file already up to date.")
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
