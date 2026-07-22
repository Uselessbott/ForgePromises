from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

start = text.find("{/* Quick Tasks */}")
if start == -1:
    raise SystemExit("❌ Quick Tasks section not found.")

end = text.find("{/* Completion Banner */}", start)
if end == -1:
    raise SystemExit("❌ Completion Banner marker not found.")

text = text[:start] + text[end:]

path.write_text(text)
print("✅ Removed remaining Quick Tasks block.")
