from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

anchor = """  const promiseCompleted = isDailyPromiseCompleted();
"""

insert = """
  const promiseProgress = getPromiseProgress();
"""

if "const promiseProgress" not in text:
    text = text.replace(anchor, anchor + insert)

path.write_text(text)
print("✅ Promise progress added.")

