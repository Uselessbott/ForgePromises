from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

old = """    getTodayPromiseHabits,
    isDailyPromiseCompleted,
"""

new = """    getTodayPromiseHabits,
    isDailyPromiseCompleted,
    getPromiseProgress,
"""

if "getPromiseProgress" not in text:
    text = text.replace(old, new)

path.write_text(text)
print("✅ Dashboard imports updated.")
