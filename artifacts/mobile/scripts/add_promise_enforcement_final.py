#!/usr/bin/env python3
"""
Step 3 – Promise Progression enforcement & unlock engine (FINAL).

Fixes:
- stale closure in dismissPromiseUnlock (local variable)
- useEffect persistence guarded by didInitRef
- no manual ref sync
- functional updates for state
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

def insert_lines_before(lines, anchor_text, new_lines, nl, check_first_line=None):
    idx = find_unique_anchor(lines, anchor_text)
    if check_first_line is None:
        check_first_line = new_lines[0].strip()
    if block_exists(check_first_line):
        print(f"  - Block already exists ('{check_first_line[:30]}...'), skipping.")
        return
    for i, line in enumerate(new_lines):
        lines.insert(idx + i, line + nl)
    print(f"  + Inserted {len(new_lines)} lines before '{anchor_text}'")

# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
lines = content.splitlines(True)
original = content

# 1. Add states and refs after promiseProgress closing
state_anchor = "const [promiseProgress, setPromiseProgress] = useState<PromiseProgress>({"
idx_state = find_unique_anchor(lines, state_anchor)
close_state = None
for i in range(idx_state, len(lines)):
    if lines[i].strip() == '});':
        close_state = i
        break
if close_state is None:
    print("❌ Could not find closing of promiseProgress useState")
    sys.exit(1)

new_items = [
    "  const [pendingPromiseUnlock, setPendingPromiseUnlock] = useState<{ level: number; streak: number; limit: number } | null>(null);",
    "  const [promiseLimitError, setPromiseLimitError] = useState<{ currentLimit: number; currentCount: number } | null>(null);",
    "  const prevUnlockLevelRef = useRef(promiseProgress.unlockedLevel);",
    "  const didInitRef = useRef(false);",
]
for i, line in enumerate(new_items):
    if not block_exists(line.strip()):
        lines.insert(close_state + 1 + i, line + nl)
    else:
        print(f"  - Already exists: {line.strip()}")
print("+ Added enforcement states and refs")

# 1b. Add guarded persistence effect after the refs (before resetRanRef)
ref_anchor = "  const resetRanRef = useRef(false);"
effect_lines = [
    "  // Persist promiseProgress (skip initial mount to avoid overwriting stored value)",
    "  useEffect(() => {",
    "    if (didInitRef.current) {",
    "      save(KEYS.PROMISE_PROGRESS, promiseProgress);",
    "    } else {",
    "      didInitRef.current = true;",
    "    }",
    "  }, [promiseProgress]);",
]
insert_lines_before(lines, ref_anchor, effect_lines, nl, check_first_line="// Persist promiseProgress")

# 2. Interface additions after getPromiseTierName
tier_anchor = "getPromiseTierName: () => string;"
new_iface = [
    "  pendingPromiseUnlock: { level: number; streak: number; limit: number } | null;",
    "  dismissPromiseUnlock: () => void;",
    "  checkPromiseProgress: () => void;",
    "  promiseLimitError: { currentLimit: number; currentCount: number } | null;",
    "  clearPromiseLimitError: () => void;",
]
insert_lines_after(lines, tier_anchor, new_iface, nl, check_first_line="pendingPromiseUnlock:")

# 3. Enforcement functions before updateSettings
update_anchor = "function updateSettings(updates: Partial<AppSettings>) {"
idx_update = find_unique_anchor(lines, update_anchor)

if not block_exists("function clearPromiseLimitError()"):
    functions = [
        "",
        "  function clearPromiseLimitError() {",
        "    setPromiseLimitError(null);",
        "  }",
        "",
        "  function dismissPromiseUnlock() {",
        "    const unlock = pendingPromiseUnlock;",
        "    setPendingPromiseUnlock(null);",
        "    setPromiseProgress(prev => {",
        "      if (unlock && !prev.shownDialogs.includes(unlock.level)) {",
        "        return {",
        "          ...prev,",
        "          shownDialogs: [...prev.shownDialogs, unlock.level],",
        "        };",
        "      }",
        "      return prev;",
        "    });",
        "  }",
        "",
        "  function checkPromiseProgress() {",
        "    const today = getTodayStr();",
        "    if (!hasCompletedAllPromisesOn(today)) return;",
        "",
        "    const currentStreak = getSuccessfulPromiseDayStreak();",
        "",
        "    setPromiseProgress(prev => {",
        "      const newMaxStreak = Math.max(prev.maxStreak, currentStreak);",
        "      let newLevel = prev.unlockedLevel;",
        "      for (let i = prev.unlockedLevel + 1; i < PROMISE_UNLOCKS.length; i++) {",
        "        if (newMaxStreak >= PROMISE_UNLOCKS[i].streak) {",
        "          newLevel = i;",
        "        } else {",
        "          break;",
        "        }",
        "      }",
        "      if (newLevel > prev.unlockedLevel) {",
        "        return {",
        "          maxStreak: newMaxStreak,",
        "          unlockedLevel: newLevel,",
        "          shownDialogs: prev.shownDialogs,",
        "        };",
        "      } else if (newMaxStreak > prev.maxStreak) {",
        "        return { ...prev, maxStreak: newMaxStreak };",
        "      }",
        "      return prev;",
        "    });",
        "  }",
        "",
        "  // Trigger unlock dialog when level increases",
        "  useEffect(() => {",
        "    if (promiseProgress.unlockedLevel > prevUnlockLevelRef.current) {",
        "      const newLevel = promiseProgress.unlockedLevel;",
        "      if (!promiseProgress.shownDialogs.includes(newLevel)) {",
        "        const tier = PROMISE_UNLOCKS[newLevel];",
        "        setPendingPromiseUnlock({",
        "          level: newLevel,",
        "          streak: tier.streak,",
        "          limit: tier.limit,",
        "        });",
        "      }",
        "      prevUnlockLevelRef.current = newLevel;",
        "    }",
        "  }, [promiseProgress.unlockedLevel, promiseProgress.shownDialogs]);",
        "",
    ]
    for i, line in enumerate(functions):
        lines.insert(idx_update + i, line + nl)
    print("+ Inserted enforcement functions")
else:
    print("- Enforcement functions already present")

# 4. Limit enforcement in createHabit and updateHabit
create_obj_anchor = "  const h: Habit = {"
enforce_create = [
    "    if ((data.priority || 'optional') === 'promise' && !canCreatePromise()) {",
    "      setPromiseLimitError({ currentLimit: getPromiseLimit(), currentCount: getCurrentPromiseCount() });",
    "      return;",
    "    }",
]
insert_lines_before(lines, create_obj_anchor, enforce_create, nl,
                    check_first_line="if ((data.priority || 'optional') === 'promise' && !canCreatePromise())")

merged_anchor = "    const merged = updatedHabit ? { ...updatedHabit, ...updates } : null;"
enforce_update = [
    "    if (updates.priority === 'promise' && (!updatedHabit || updatedHabit.priority !== 'promise') && !canCreatePromise()) {",
    "      setPromiseLimitError({ currentLimit: getPromiseLimit(), currentCount: getCurrentPromiseCount() });",
    "      return;",
    "    }",
]
insert_lines_after(lines, merged_anchor, enforce_update, nl,
                   check_first_line="if (updates.priority === 'promise'")

# 5. Call checkPromiseProgress after completions and daily reset
cancel_anchor = "      await cancelHabitReminders(habitId);"
close_else = None
for i in range(find_unique_anchor(lines, cancel_anchor)+1, len(lines)):
    if lines[i].strip() == '}' and lines[i].startswith('    '):
        close_else = i
        break
if close_else:
    insert_lines_after(lines, lines[close_else].strip(), ["    checkPromiseProgress();"], nl,
                       check_first_line="checkPromiseProgress();")

finished_anchor = "    const finished = completed.length === habit.subtasks.length;"
idx_sub_save = None
for i in range(find_unique_anchor(lines, finished_anchor), len(lines)):
    if lines[i].strip() == 'await setLogsAndSave(newLogs);':
        idx_sub_save = i
        break
if idx_sub_save:
    insert_lines_after(lines, lines[idx_sub_save].strip(), ["    checkPromiseProgress();"], nl,
                       check_first_line="checkPromiseProgress();")

widget_anchor = "          await refreshWidget("
insert_lines_after(lines, widget_anchor, ["          checkPromiseProgress();"], nl,
                   check_first_line="checkPromiseProgress();")

# 6. Expose context values
provider_anchor = "getPromiseTierName,"
new_provider = [
    "        pendingPromiseUnlock,",
    "        dismissPromiseUnlock,",
    "        checkPromiseProgress,",
    "        promiseLimitError,",
    "        clearPromiseLimitError,",
]
insert_lines_after(lines, provider_anchor, new_provider, nl, check_first_line="pendingPromiseUnlock,")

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
