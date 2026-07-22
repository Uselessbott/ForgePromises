from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

old = """
            <View style={styles.scoreRow}>
              <Text style={[styles.scoreNum, { color: colors.foreground }]}>{longestStreak}</Text>
              <Text style={[styles.scoreDesc, { color: colors.mutedForeground }]}>longest</Text>
            </View>
"""

text = text.replace(old, "")

path.write_text(text)
print("✅ Removed longest row.")
