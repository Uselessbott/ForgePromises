from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

anchor = "  const promiseCompleted = isDailyPromiseCompleted();\n"

insert = anchor + "  const promiseProgress = getPromiseProgress();\n"

if "const promiseProgress" not in text:
    text = text.replace(anchor, insert)

path.write_text(text)
print("✅ promiseProgress added.")
