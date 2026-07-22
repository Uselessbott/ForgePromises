from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

old = """            {!hasPromise ? (
              promiseHabits.map(habit => (
                <TouchableOpacity
                  key={habit.id}
                  onPress={() => selectDailyPromise(habit.id)}
                  style={{ paddingVertical: 10 }}
                >
                  <Text
                    style={[
                      styles.quoteText,
                      { color: colors.foreground },
                    ]}
                  >
                    {habit.emoji} {habit.name}
                  </Text>
                </TouchableOpacity>
              ))
            ) : (
              <>
                <Text
                  style={[
                    styles.quoteText,
                    { color: colors.foreground },
                  ]}
                >
                  {currentPromise?.emoji} {currentPromise?.name}
                </Text>

                <Text
                  style={[
                    styles.scoreLabel,
                    {
                      color: promiseCompleted
                        ? "#22c55e"
                        : colors.mutedForeground,
                    },
                  ]}
                >
                  {promiseCompleted
                    ? "✅ Promise Kept"
                    : "Today's chosen promise"}
                </Text>
              </>
            )}"""

new = """            {hasPromise && (
              <>
                <Text
                  style={[
                    styles.quoteText,
                    { color: colors.foreground },
                  ]}
                >
                  {currentPromise?.emoji} {currentPromise?.name}
                </Text>

                <Text
                  style={[
                    styles.scoreLabel,
                    {
                      color: promiseCompleted
                        ? '#22c55e'
                        : colors.mutedForeground,
                    },
                  ]}
                >
                  {promiseCompleted
                    ? '✅ Promise Kept'
                    : "Today's commitment"}
                </Text>
              </>
            )}"""

if old not in text:
    raise SystemExit("❌ Target block not found.")

path.write_text(text.replace(old, new))
print("✅ Removed Home promise selector.")
