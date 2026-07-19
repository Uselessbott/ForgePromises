from pathlib import Path
import re
import sys

path = Path.home() / "ForgePromises/artifacts/mobile/context/HabitsContext.tsx"
text = path.read_text()

if "prevUnlockLevelRef.current" in text:
    print("Already patched.")
    sys.exit(0)

pattern = r'(useEffect\(\(\)\s*=>\s*\{\s*if\s*\(didInitRef\.current\)\s*\{\s*save\(KEYS\.PROMISE_PROGRESS,\s*promiseProgress\);\s*\}\s*else\s*\{\s*didInitRef\.current\s*=\s*true;\s*\}\s*\},\s*\[promiseProgress\]\);)'

m = re.search(pattern, text, re.DOTALL)
if not m:
    print("Persistence effect not found.")
    sys.exit(1)

insert = m.group(1) + """

useEffect(() => {
  if (promiseProgress.unlockedLevel <= prevUnlockLevelRef.current) return;

  prevUnlockLevelRef.current = promiseProgress.unlockedLevel;

  const unlock = PROMISE_UNLOCKS[promiseProgress.unlockedLevel];
  if (!unlock) return;

  setPendingPromiseUnlock({
    level: promiseProgress.unlockedLevel,
    streak: unlock.streak,
    limit: unlock.limit,
  });
}, [promiseProgress.unlockedLevel]);
"""

text = text.replace(m.group(1), insert, 1)
path.write_text(text)

print("✅ Unlock watcher patch applied.")
