from pathlib import Path
import re
import sys

path = Path.home() / "ForgePromises/artifacts/mobile/context/HabitsContext.tsx"
text = path.read_text()

if "pendingPromiseUnlock" in text:
    print("Already patched.")
    sys.exit(0)

pattern = r'(const\s+\[promiseProgress,\s*setPromiseProgress\]\s*=\s*useState<PromiseProgress>\(\{\s*maxStreak:\s*0,\s*unlockedLevel:\s*0,\s*shownDialogs:\s*\[\],\s*\}\);)'

m = re.search(pattern, text, re.MULTILINE)
if not m:
    print("PromiseProgress state not found.")
    sys.exit(1)

insert = m.group(1) + """

const [pendingPromiseUnlock, setPendingPromiseUnlock] = useState<{
  level: number;
  streak: number;
  limit: number;
} | null>(null);

const [promiseLimitError, setPromiseLimitError] = useState<{
  currentLimit: number;
  currentCount: number;
} | null>(null);

const prevUnlockLevelRef = useRef(promiseProgress.unlockedLevel);
const didInitRef = useRef(false);

useEffect(() => {
  if (didInitRef.current) {
    save(KEYS.PROMISE_PROGRESS, promiseProgress);
  } else {
    didInitRef.current = true;
  }
}, [promiseProgress]);
"""

text = text.replace(m.group(1), insert, 1)
path.write_text(text)

print("✅ Promise state patch applied.")
