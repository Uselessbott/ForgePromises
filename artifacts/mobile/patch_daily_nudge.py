from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

text = text.replace(
    "import { getDailyQuote } from '@/utils/motivations';",
    "import { getDailyNudge } from '@/utils/motivations';"
)

text = text.replace(
    "  const quote = useMemo(() => getDailyQuote(), [today]);",
    """  const yesterday = new Date();
  yesterday.setDate(yesterday.getDate() - 1);

  const yesterdayStr = yesterday.toISOString().slice(0,10);

  const yesterdayScore = getDailyScore(yesterdayStr);

  const yesterdayMissed =
    yesterdayScore.total > 0 &&
    yesterdayScore.completed < yesterdayScore.total;

  const quote = useMemo(
    () => getDailyNudge(score.completed, score.total, yesterdayMissed),
    [score.completed, score.total, yesterdayMissed]
  );"""
)

path.write_text(text)
print("✅ Dashboard now uses Daily Nudges.")
