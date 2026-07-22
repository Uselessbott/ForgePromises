from pathlib import Path
import re

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

# Remove TodayTask values from useHabits()
for token in [
    "todayTasks,",
    "addTodayTask,",
    "toggleTodayTask,",
    "deleteTodayTask,",
]:
    text = text.replace(token, "")

# Remove local task state
text = re.sub(
    r"\n\s*const \[newTaskTitle.*?useState\(''\);\n",
    "\n",
    text,
    flags=re.S,
)

# Remove handleAddTask()
text = re.sub(
    r"\n\s*function handleAddTask\(\) \{.*?\n\s*\}\n",
    "\n",
    text,
    flags=re.S,
)

# Remove entire Quick Tasks section
text = re.sub(
    r"\n\s*/\*\s*Quick Tasks\s*\*/.*?(?=\n\s*/\*\s*Completion Banner)",
    "\n",
    text,
    flags=re.S,
)

path.write_text(text)
print("✅ Removed Quick Tasks UI.")
