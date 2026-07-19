#!/usr/bin/env python3
from pathlib import Path
import shutil
import sys
from datetime import datetime

WRITE = "--write" in sys.argv

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "context" / "HabitsContext.tsx"

text = FILE.read_text(encoding="utf-8")

old = """  function getPromiseHistory(): Array<{ date: string; habitId: string; habitName: string; emoji: string }> {
    const promiseHabitIds = new Set(habits.filter(h => h.priority === PROMISE_PRIORITY).map(h => h.id));
    const promiseLogs = logs.filter(l => l.status === 'completed' && promiseHabitIds.has(l.habitId));
    promiseLogs.sort((a, b) => b.date.localeCompare(a.date));
    return promiseLogs.map(l => {
      const habit = habits.find(h => h.id === l.habitId);
      return {
        date: l.date,
        habitId: l.habitId,
        habitName: habit?.name ?? 'Unknown Promise',
        emoji: habit?.emoji ?? '❤️',
      };
    });
  }"""

new = """  function getPromiseHistory(): Array<{
    date: string;
    habitId: string;
    habitName: string;
    emoji: string;
    status: 'completed' | 'missed';
  }> {
    const promiseHabitIds = new Set(
      habits
        .filter(h => h.priority === PROMISE_PRIORITY)
        .map(h => h.id)
    );

    const promiseLogs = logs
      .filter(
        l =>
          promiseHabitIds.has(l.habitId) &&
          (l.status === 'completed' || l.status === 'missed')
      )
      .sort((a, b) => b.date.localeCompare(a.date));

    return promiseLogs.map(l => {
      const habit = habits.find(h => h.id === l.habitId);

      return {
        date: l.date,
        habitId: l.habitId,
        habitName: habit?.name ?? 'Unknown Promise',
        emoji: habit?.emoji ?? '❤️',
        status: l.status,
      };
    });
  }"""

if old not in text:
    print("❌ Original getPromiseHistory() not found.")
    sys.exit(1)

updated = text.replace(old, new, 1)

if not WRITE:
    print("✓ Patch ready.")
    print("Run again with --write")
    sys.exit(0)

backup = FILE.with_suffix(FILE.suffix + "." + datetime.now().strftime("%Y%m%d_%H%M%S") + ".bak")
shutil.copy2(FILE, backup)

FILE.write_text(updated, encoding="utf-8")

print("✅ Updated getPromiseHistory()")
print("Backup:", backup)

