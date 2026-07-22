from pathlib import Path

path = Path("context/HabitsContext.tsx")
text = path.read_text()

old = """        hasDailyPromise: hasDailyPromise(),
        selectedPromiseName: getDailyPromise()?.name,"""

new = """        hasDailyPromise: hasDailyPromise(),
        selectedPromiseName: getDailyPromise()?.name,
        selectedPromiseCompleted: isDailyPromiseCompleted(),"""

if old not in text:
    raise SystemExit("❌ Couldn't find snapshot promise fields.")

text = text.replace(old, new, 1)

path.write_text(text)
print("✅ Added selectedPromiseCompleted to widget snapshot.")
