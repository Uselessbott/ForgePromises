#!/usr/bin/env python3
"""
Add Promise Progression calculation engine to HabitsContext.tsx (Step 2).

Fixes:
- PROMISE_UNLOCKS inserted after KEYS object closing, not inside it.
- Engine function insertion uses a single pre‑computed index.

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

# 1. Insert PROMISE_UNLOCKS after the closing }; of the KEYS object
keys_anchor = "const KEYS = {"
idx_keys = find_unique_anchor(lines, keys_anchor)
# find the closing };
close_keys = None
for i in range(idx_keys+1, len(lines)):
    if lines[i].strip() == '};' and lines[i].startswith('  '):   # rough indent match
        close_keys = i
        break
if close_keys is None:
    print("❌ Could not find closing '};' of KEYS object")
    sys.exit(1)

unlock_lines = [
    "",
    "const PROMISE_UNLOCKS = [",
    "  { streak: 0, limit: 3 },",
    "  { streak: 10, limit: 5 },",
    "  { streak: 30, limit: 10 },",
    "  { streak: 90, limit: Infinity },  // Infinity is for runtime only; never serialize directly",
    "];",
    "",
]
if not block_exists("const PROMISE_UNLOCKS = ["):
    for i, line in enumerate(unlock_lines):
        lines.insert(close_keys + 1 + i, line + nl)
    print("+ Inserted PROMISE_UNLOCKS constant after KEYS object")
else:
    print("- PROMISE_UNLOCKS already exists.")

# 2. Interface additions after getDailyPromise
iface_anchor = "getDailyPromise: () => Habit | undefined;"
new_iface = [
    "  hasCompletedAllPromisesOn: (date: string) => boolean;",
    "  getSuccessfulPromiseDayStreak: () => number;",
    "  getCurrentPromiseCount: () => number;",
    "  getPromiseLimit: () => number;",
    "  getNextPromiseUnlock: () => { streak: number; limit: number } | null;",
    "  hasUnlockedUnlimitedPromises: () => boolean;",
    "  canCreatePromise: () => boolean;",
    "  getPromiseProgress: () => {",
    "    currentStreak: number;",
    "    bestStreak: number;",
    "    unlockedLevel: number;",
    "    currentLimit: number;",
    "    currentPromiseCount: number;",
    "    nextUnlock: { streak: number; limit: number } | null;",
    "    progress: number;",
    "    daysRemaining: number;",
    "  };",
    "  getPromiseTierName: () => string;",
]
insert_lines_after(lines, iface_anchor, new_iface, nl, check_first_line="hasCompletedAllPromisesOn:")

# 3. Engine functions before updateSettings
update_anchor = "function updateSettings(updates: Partial<AppSettings>) {"
if block_exists("function hasCompletedAllPromisesOn(date: string): boolean {"):
    print("- Engine functions already exist.")
else:
    idx_update = find_unique_anchor(lines, update_anchor)
    engine_fns = [
        "",
        "  function hasCompletedAllPromisesOn(date: string): boolean {",
        "    const promises = getHabitsForDate(date).filter(h => h.priority === PROMISE_PRIORITY);",
        "    if (promises.length === 0) return false;",
        "    return promises.every(h => {",
        "      const log = getLogForHabit(h.id, date);",
        "      return log?.status === 'completed';",
        "    });",
        "  }",
        "",
        "  function getSuccessfulPromiseDayStreak(): number {",
        "    let streak = 0;",
        "    const today = getTodayStr();",
        "    let d = new Date(today + 'T00:00:00');",
        "    while (true) {",
        "      const ds = formatDate(d);",
        "      if (hasCompletedAllPromisesOn(ds)) {",
        "        streak++;",
        "        d.setDate(d.getDate() - 1);",
        "      } else {",
        "        break;",
        "      }",
        "    }",
        "    return streak;",
        "  }",
        "",
        "  function getCurrentPromiseCount(): number {",
        "    return habits.filter(h => h.priority === PROMISE_PRIORITY && !h.archived).length;",
        "  }",
        "",
        "  function getPromiseLimit(): number {",
        "    const currentLevel = PROMISE_UNLOCKS[promiseProgress.unlockedLevel];",
        "    return currentLevel ? currentLevel.limit : 3;",
        "  }",
        "",
        "  function getNextPromiseUnlock(): { streak: number; limit: number } | null {",
        "    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];",
        "    return next || null;",
        "  }",
        "",
        "  function hasUnlockedUnlimitedPromises(): boolean {",
        "    return promiseProgress.unlockedLevel >= PROMISE_UNLOCKS.length - 1;",
        "  }",
        "",
        "  function canCreatePromise(): boolean {",
        "    if (hasUnlockedUnlimitedPromises()) return true;",
        "    return getCurrentPromiseCount() < getPromiseLimit();",
        "  }",
        "",
        "  function getPromiseProgress(): {",
        "    currentStreak: number;",
        "    bestStreak: number;",
        "    unlockedLevel: number;",
        "    currentLimit: number;",
        "    currentPromiseCount: number;",
        "    nextUnlock: { streak: number; limit: number } | null;",
        "    progress: number;",
        "    daysRemaining: number;",
        "  } {",
        "    const currentStreak = getSuccessfulPromiseDayStreak();",
        "    const bestStreak = promiseProgress.maxStreak;",
        "    const unlockedLevel = promiseProgress.unlockedLevel;",
        "    const currentLimit = getPromiseLimit();",
        "    const currentPromiseCount = getCurrentPromiseCount();",
        "    const nextUnlock = getNextPromiseUnlock();",
        "    let progress = 100;",
        "    let daysRemaining = 0;",
        "    if (nextUnlock) {",
        "      progress = Math.min(100, Math.round((currentStreak / nextUnlock.streak) * 100));",
        "      daysRemaining = Math.max(0, nextUnlock.streak - currentStreak);",
        "    }",
        "    return {",
        "      currentStreak,",
        "      bestStreak,",
        "      unlockedLevel,",
        "      currentLimit,",
        "      currentPromiseCount,",
        "      nextUnlock,",
        "      progress,",
        "      daysRemaining,",
        "    };",
        "  }",
        "",
        "  function getPromiseTierName(): string {",
        "    switch (promiseProgress.unlockedLevel) {",
        "      case 0: return 'Beginner';",
        "      case 1: return 'Disciplined';",
        "      case 2: return 'Committed';",
        "      case 3: return 'Master';",
        "      default: return 'Beginner';",
        "    }",
        "  }",
        "",
    ]
    for i, line in enumerate(engine_fns):
        lines.insert(idx_update + i, line + nl)
    print("+ Inserted engine functions before updateSettings")

# 4. Context exposure after getPromiseHistory
provider_anchor = "getPromiseHistory,"
new_provider = [
    "        hasCompletedAllPromisesOn,",
    "        getSuccessfulPromiseDayStreak,",
    "        getCurrentPromiseCount,",
    "        getPromiseLimit,",
    "        getNextPromiseUnlock,",
    "        hasUnlockedUnlimitedPromises,",
    "        canCreatePromise,",
    "        getPromiseProgress,",
    "        getPromiseTierName,",
]
insert_lines_after(lines, provider_anchor, new_provider, nl, check_first_line="hasCompletedAllPromisesOn,")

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
