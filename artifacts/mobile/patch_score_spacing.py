from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

text = text.replace(
"scoreCard: { borderRadius: 16, borderWidth: 1, padding: 20, flexDirection: 'row', alignItems: 'center', gap: 24, marginBottom: 24 },",
"scoreCard: { borderRadius: 16, borderWidth: 1, padding: 20, flexDirection: 'row', alignItems: 'center', gap: 24, marginBottom: 24, minHeight: 170 },"
)

text = text.replace(
"scoreDetails: { flex: 1, gap: 8 },",
"scoreDetails: { flex: 1, gap: 10, justifyContent: 'center' },"
)

path.write_text(text)
print("✅ Score card centered.")
