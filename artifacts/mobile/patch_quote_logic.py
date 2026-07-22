from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

import re

pattern = r"const quote = useMemo\(\(\) => .*?\);"

replacement = """const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);

  const yesterdayStr = yesterday.toISOString().slice(0, 10);

  const yesterdayScore = getDailyScore(yesterdayStr);

  const quote = useMemo(
    () =>
      getDailyNudge(
        score.completed,
        score.total,
        yesterdayScore.total > 0 &&
          yesterdayScore.completed < yesterdayScore.total
      ),
    [
      score.completed,
      score.total,
      yesterdayScore.completed,
      yesterdayScore.total,
    ]
  );"""

text = re.sub(pattern, replacement, text, flags=re.S)

path.write_text(text)
print("✅ Daily nudge logic installed.")
