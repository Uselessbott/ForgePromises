from pathlib import Path
import re
import sys

path = Path.home() / "ForgePromises/artifacts/mobile/context/HabitsContext.tsx"
text = path.read_text()

pattern = re.compile(
    r"async function createHabit\(data: Omit<Habit, 'id' \| 'createdAt' \| 'archived' \| 'sortOrder'>\)\s*\{.*?\n\s*\}",
    re.DOTALL,
)

replacement = """async function createHabit(data: Omit<Habit, 'id' | 'createdAt' | 'archived' | 'sortOrder'>) {
      if (data.priority === PROMISE_PRIORITY && !canCreatePromise()) {
        setPromiseLimitError({
          currentLimit: getPromiseLimit(),
          currentCount: getCurrentPromiseCount(),
        });
        return;
      }

      const h: Habit = {
        ...data,
        priority: data.priority || 'optional',
        id: generateId(),
        createdAt: getTodayStr(),
        archived: false,
        sortOrder: habits.length,
      };

      await setHabitsAndSave([...habits, h]);

      if (settings.notificationsEnabled) {
        await scheduleRandomHabitReminders(h);
      }
    }"""

new_text, count = pattern.subn(replacement, text, count=1)

if count != 1:
    print("❌ Failed to locate createHabit()")
    sys.exit(1)

path.write_text(new_text)
print("✅ createHabit patched.")
