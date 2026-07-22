from pathlib import Path

path = Path("components/DailyPromiseModal.tsx")
text = path.read_text()

text = text.replace(
"""type Habit = {
  id: string;
  emoji: string;
  name: string;
};""",
"""type Habit = {
  id: string;
  emoji?: string;
  name: string;
};"""
)

text = text.replace(
"{habit.emoji} {habit.name}",
"{habit.emoji ?? '❤️'} {habit.name}"
)

path.write_text(text)
print("✅ Made emoji optional.")
