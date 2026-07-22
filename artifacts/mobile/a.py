from pathlib import Path
import re

path = Path("context/HabitsContext.tsx")
text = path.read_text()

provider = """
      getPromisesKept,
      getPromiseLimit,
      getPromiseProgress,
      getNextPromiseUnlock,
"""

if "getPromiseProgress," not in text.split("HabitsContext.Provider value={{",1)[1]:
    text = text.replace(
        "        getTodayPromiseHabits,\n",
        "        getTodayPromiseHabits,\n" + provider
    )

path.write_text(text)
print("✅ Promise API exported.")

