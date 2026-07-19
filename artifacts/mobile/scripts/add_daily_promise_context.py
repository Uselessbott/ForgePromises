#!/usr/bin/env python3
"""
Add Daily Promise system to HabitsContext.tsx – final spec.

All Promise logic inside context. Idempotent.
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
    matches = [
        (i, line)
        for i, line in enumerate(lines)
        if line.strip() == target
    ]
    if len(matches) == 0:
        print(f"❌ Anchor not found: '{anchor_text}'")
        sys.exit(1)
    if len(matches) > 1:
        print(f"❌ Anchor '{anchor_text}' appears {len(matches)} times, expected exactly once.")
        sys.exit(1)
    return matches[0][0]

def block_exists(text: str):
    return text in ''.join(lines)

def insert_lines_if_missing(lines, after_anchor, new_lines, nl, check_first_line=None):
    idx = find_unique_anchor(lines, after_anchor)
    if check_first_line is None:
        check_first_line = new_lines[0].strip()
    if block_exists(check_first_line):
        print(f"  - Block already exists (contains '{check_first_line[:30]}...'), skipping.")
        return
    for i, line in enumerate(new_lines):
        lines.insert(idx + 1 + i, line + nl)
    print(f"  + Inserted {len(new_lines)} lines after '{after_anchor}'")

# --------------------------------------------------------------------
if not os.path.exists(FILE):
    print(f"❌ File not found: {FILE}")
    sys.exit(1)

content, nl = read_file(FILE)
lines = content.splitlines(True)
original = content

# 1. Add DAILY_PROMISE key
insert_lines_if_missing(lines, "TODAY_TASKS: '@fg:today_tasks',",
                        ["  DAILY_PROMISE: '@fg:daily_promise',"], nl)

# 2. Interface entries after searchHabits
new_iface = [
    "  dailyPromise: { habitId: string; date: string; selectedAt: string } | null;",
    "  selectDailyPromise: (habitId: string) => void;",
    "  clearDailyPromise: () => void;",
    "  hasDailyPromise: () => boolean;",
    "  getPromisesKept: () => number;",
    "  getTodayPromiseStats: () => { total: number; completed: number; remaining: number; completionPercent: number };",
    "  getTodayPromiseHabits: () => Habit[];",
    "  isDailyPromiseCompleted: () => boolean;",
    "  getPromiseHistory: () => Array<{ date: string; habitId: string; habitName: string; emoji: string }>;",
    "  getDailyPromise: () => Habit | undefined;",
]
insert_lines_if_missing(lines, "searchHabits: (query: string) => Habit[];", new_iface, nl,
                        check_first_line="dailyPromise: { habitId: string")

# 3. State
insert_lines_if_missing(lines, "const [isLoading, setIsLoading] = useState(true);",
                        ["  const [dailyPromise, setDailyPromise] = useState<{ habitId: string; date: string; selectedAt: string } | null>(null);"], nl)

# 4. Load daily promise on startup
load_block = [
    "        const dp = await AsyncStorage.getItem(KEYS.DAILY_PROMISE);",
    "        const parsedDp: { habitId: string; date: string; selectedAt: string } | null = dp ? JSON.parse(dp) : null;",
    "        if (parsedDp && parsedDp.date === getTodayStr()) {",
    "          setDailyPromise(parsedDp);",
    "        }",
]
insert_lines_if_missing(lines, "const loadedTodayTasks: TodayTask[] = tt ? JSON.parse(tt) : [];", load_block, nl,
                        check_first_line="const dp = await AsyncStorage.getItem(KEYS.DAILY_PROMISE)")

# 5. Helper functions before updateSettings
helper_fns = [
    "",
    "  const PROMISE_PRIORITY = 'promise';",
    "",
    "  function selectDailyPromise(habitId: string) {",
    "    const today = getTodayStr();",
    "    const dp = { habitId, date: today, selectedAt: new Date().toISOString() };",
    "    setDailyPromise(dp);",
    "    save(KEYS.DAILY_PROMISE, dp);",
    "  }",
    "",
    "  function clearDailyPromise() {",
    "    setDailyPromise(null);",
    "    save(KEYS.DAILY_PROMISE, null);",
    "  }",
    "",
    "  function hasDailyPromise(): boolean {",
    "    return !!dailyPromise && dailyPromise.date === getTodayStr();",
    "  }",
    "",
    "  function getPromisesKept(): number {",
    "    const promiseHabitIds = new Set(habits.filter(h => h.priority === PROMISE_PRIORITY).map(h => h.id));",
    "    const completedSet = new Set<string>();",
    "    for (const l of logs) {",
    "      if (l.status === 'completed' && promiseHabitIds.has(l.habitId)) {",
    "        completedSet.add(`${l.habitId}_${l.date}`);",
    "      }",
    "    }",
    "    return completedSet.size;",
    "  }",
    "",
    "  function getTodayPromiseStats(): { total: number; completed: number; remaining: number; completionPercent: number } {",
    "    const today = getTodayStr();",
    "    const promises = getHabitsForDate(today).filter(h => h.priority === PROMISE_PRIORITY);",
    "    const completed = promises.filter(h => {",
    "      const log = getLogForHabit(h.id, today);",
    "      return log?.status === 'completed';",
    "    }).length;",
    "    const total = promises.length;",
    "    const remaining = total - completed;",
    "    const completionPercent = total === 0 ? 0 : Math.round((completed / total) * 100);",
    "    return { total, completed, remaining, completionPercent };",
    "  }",
    "",
    "  function getTodayPromiseHabits(): Habit[] {",
    "    return getHabitsForDate(getTodayStr()).filter(h => h.priority === PROMISE_PRIORITY);",
    "  }",
    "",
    "  function isDailyPromiseCompleted(): boolean {",
    "    const today = getTodayStr();",
    "    if (!dailyPromise || dailyPromise.date !== today) return false;",
    "    const log = getLogForHabit(dailyPromise.habitId, today);",
    "    return log?.status === 'completed';",
    "  }",
    "",
    "  function getPromiseHistory(): Array<{ date: string; habitId: string; habitName: string; emoji: string }> {",
    "    const promiseHabitIds = new Set(habits.filter(h => h.priority === PROMISE_PRIORITY).map(h => h.id));",
    "    const promiseLogs = logs.filter(l => l.status === 'completed' && promiseHabitIds.has(l.habitId));",
    "    promiseLogs.sort((a, b) => b.date.localeCompare(a.date));",
    "    return promiseLogs.map(l => {",
    "      const habit = habits.find(h => h.id === l.habitId);",
    "      return {",
    "        date: l.date,",
    "        habitId: l.habitId,",
    "        habitName: habit?.name ?? 'Unknown Promise',",
    "        emoji: habit?.emoji ?? '❤️',",
    "      };",
    "    });",
    "  }",
    "",
    "  function getDailyPromise(): Habit | undefined {",
    "    if (!hasDailyPromise()) return undefined;",
    "    return habits.find(h => h.id === dailyPromise!.habitId && h.priority === PROMISE_PRIORITY);",
    "  }",
    "",
]
if not block_exists("function selectDailyPromise("):
    update_anchor = "function updateSettings(updates: Partial<AppSettings>) {"
    idx = find_unique_anchor(lines, update_anchor)
    for i, line in enumerate(helper_fns):
        lines.insert(idx + i, line + nl)
    print("+ Inserted Daily Promise helper functions.")
else:
    print("- Helper functions already present.")

# 6. Provider values
provider_new = [
    "      dailyPromise,",
    "      selectDailyPromise,",
    "      clearDailyPromise,",
    "      hasDailyPromise,",
    "      getPromisesKept,",
    "      getTodayPromiseStats,",
    "      getTodayPromiseHabits,",
    "      isDailyPromiseCompleted,",
    "      getPromiseHistory,",
    "      getDailyPromise,",
]
if not block_exists("hasDailyPromise,"):
    insert_lines_if_missing(lines, "      searchHabits,", provider_new, nl, check_first_line="dailyPromise,")
else:
    print("- Provider values already present.")

# 7. Widget snapshot: insert promise stats after remaining
stats_code = [
    "    const promiseHabits = scheduled.filter(hb => hb.priority === PROMISE_PRIORITY);",
    "    const promisesCompleted = promiseHabits.filter(hb =>",
    "      habitList.find(hl => hl.id === hb.id)?.completed",
    "    ).length;",
    "    const promisesTotal = promiseHabits.length;",
]
if not block_exists("const promiseHabits = scheduled.filter"):
    insert_lines_if_missing(lines, "          heatmap: history,", stats_code, nl)
else:
    print("- Promise stats already in refreshWidget.")

# Widget snapshot fields
snap_fields = [
    "        promisesCompleted,",
    "        promisesTotal,",
    "        hasDailyPromise: hasDailyPromise(),",
    "        selectedPromiseName: getDailyPromise()?.name,",
]
if not block_exists("selectedPromiseName:"):
    insert_lines_if_missing(lines, "        heatmap: history,", snap_fields, nl, check_first_line="promisesCompleted,")
else:
    print("- Widget snapshot fields already present.")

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
