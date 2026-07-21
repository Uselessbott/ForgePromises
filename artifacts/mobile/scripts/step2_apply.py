#!/usr/bin/env python3
"""
Step 2 – Apply unlock model update + helper changes in one pass.
Idempotent, compiles after writing.
"""
import sys, os, shutil, subprocess
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(BASE, "context", "HabitsContext.tsx")
WRITE = "--write" in sys.argv

def read_file(path):
    with open(path, 'rb') as f:
        raw = f.read()
    nl = '\r\n' if b'\r\n' in raw else '\n'
    return raw.decode('utf-8'), nl

def write_file(path, text, nl):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{path}.{timestamp}.bak"
    shutil.copy2(path, backup)
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))
    print(f"✅ Wrote {path} (backup: {backup})")
    return backup

def apply_replace(content, old, new, label):
    if old in content:
        content = content.replace(old, new, 1)
        print(f"+ {label}")
    elif new in content:
        print(f"- {label} already applied")
    else:
        print(f"❌ Could not find {label} block")
        sys.exit(1)
    return content

content, nl = read_file(FILE)
original = content

# 1. Update PROMISE_UNLOCKS
old_unlocks = "const PROMISE_UNLOCKS = [\n  { streak: 0, limit: 3 },\n  { streak: 10, limit: 5 },\n  { streak: 30, limit: 10 },\n  { streak: 90, limit: Infinity },\n];"
new_unlocks = "const PROMISE_UNLOCKS = [\n  { kept: 0, limit: 3 },\n  { kept: 20, limit: 4 },\n  { kept: 50, limit: 5 },\n  { kept: 100, limit: 6 },\n  { kept: 200, limit: 7 },\n  { kept: 400, limit: null },  // null = unlimited\n];"
content = apply_replace(content, old_unlocks, new_unlocks, "PROMISE_UNLOCKS")

# 2. Remove getSuccessfulPromiseDayStreak
old_streak = """  function getSuccessfulPromiseDayStreak(): number {
    let streak = 0;
    const today = getTodayStr();
    let d = new Date(today + 'T00:00:00');
    while (true) {
      const ds = formatDate(d);
      if (hasCompletedAllPromisesOn(ds)) {
        streak++;
        d.setDate(d.getDate() - 1);
      } else {
        break;
      }
    }
    return streak;
  }"""
if old_streak in content:
    content = content.replace(old_streak, "", 1)
    print("+ Removed getSuccessfulPromiseDayStreak")
elif "function getSuccessfulPromiseDayStreak" not in content:
    print("- getSuccessfulPromiseDayStreak already removed")
else:
    print("❌ Could not remove getSuccessfulPromiseDayStreak (block mismatch)")
    sys.exit(1)

# 3. Update getPromiseLimit
old_limit = """  function getPromiseLimit(): number {
    const currentLevel = PROMISE_UNLOCKS[promiseProgress.unlockedLevel];
    return currentLevel ? currentLevel.limit : 3;
  }"""
new_limit = """  function getPromiseLimit(): number {
    const tier = PROMISE_UNLOCKS[promiseProgress.unlockedLevel];
    return tier ? (tier.limit ?? Infinity) : 3;
  }"""
content = apply_replace(content, old_limit, new_limit, "getPromiseLimit")

# 4. Update getNextPromiseUnlock
old_next = """  function getNextPromiseUnlock(): { streak: number; limit: number } | null {
    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];
    return next || null;
  }"""
new_next = """  function getNextPromiseUnlock(): { kept: number; limit: number | null } | null {
    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];
    return next ? { kept: next.kept, limit: next.limit } : null;
  }"""
content = apply_replace(content, old_next, new_next, "getNextPromiseUnlock")

# 5. Update hasUnlockedUnlimitedPromises
old_unlim = """  function hasUnlockedUnlimitedPromises(): boolean {
    return promiseProgress.unlockedLevel >= PROMISE_UNLOCKS.length - 1;
  }"""
new_unlim = """  function hasUnlockedUnlimitedPromises(): boolean {
    return getNextPromiseUnlock() === null;
  }"""
content = apply_replace(content, old_unlim, new_unlim, "hasUnlockedUnlimitedPromises")

# 6. Update getPromiseProgress (entire function)
old_progress = """  function getPromiseProgress(): {
    currentStreak: number;
    bestStreak: number;
    unlockedLevel: number;
    currentLimit: number;
    currentPromiseCount: number;
    nextUnlock: { streak: number; limit: number } | null;
    progress: number;
    daysRemaining: number;
  } {
    const currentStreak = getSuccessfulPromiseDayStreak();
    const bestStreak = promiseProgress.maxKept;
    const unlockedLevel = promiseProgress.unlockedLevel;
    const currentLimit = getPromiseLimit();
    const currentPromiseCount = getCurrentPromiseCount();
    const nextUnlock = getNextPromiseUnlock();
    let progress = 100;
    let daysRemaining = 0;
    if (nextUnlock) {
      progress = Math.min(100, Math.round((currentStreak / nextUnlock.streak) * 100));
      daysRemaining = Math.max(0, nextUnlock.streak - currentStreak);
    }
    return {
      currentStreak,
      bestStreak,
      unlockedLevel,
      currentLimit,
      currentPromiseCount,
      nextUnlock,
      progress,
      daysRemaining,
    };
  }"""
new_progress = """  function getPromiseProgress(): {
    currentKept: number;
    bestKept: number;
    unlockedLevel: number;
    currentLimit: number;
    currentPromiseCount: number;
    nextUnlock: { kept: number; limit: number | null } | null;
    progress: number;
    remainingKept: number;
  } {
    const currentKept = getPromisesKept();
    const bestKept = promiseProgress.maxKept;
    const unlockedLevel = promiseProgress.unlockedLevel;
    const currentLimit = getPromiseLimit();
    const currentPromiseCount = getCurrentPromiseCount();
    const nextUnlock = getNextPromiseUnlock();
    let progress = 100;
    let remainingKept = 0;
    if (nextUnlock) {
      const milestoneStart = PROMISE_UNLOCKS[unlockedLevel].kept;
      const milestoneEnd = nextUnlock.kept;
      progress = milestoneEnd > milestoneStart
        ? Math.min(100, Math.round(((currentKept - milestoneStart) / (milestoneEnd - milestoneStart)) * 100))
        : 100;
      remainingKept = Math.max(0, milestoneEnd - currentKept);
    }
    return {
      currentKept,
      bestKept,
      unlockedLevel,
      currentLimit,
      currentPromiseCount,
      nextUnlock,
      progress,
      remainingKept,
    };
  }"""
content = apply_replace(content, old_progress, new_progress, "getPromiseProgress")

# 7. Update interface
old_iface_streak = "  getSuccessfulPromiseDayStreak: () => number;\n"
if old_iface_streak in content:
    content = content.replace(old_iface_streak, "", 1)
    print("+ Removed getSuccessfulPromiseDayStreak from interface")
else:
    print("- getSuccessfulPromiseDayStreak interface already removed (or not found)")

old_iface_next = "getNextPromiseUnlock: () => { streak: number; limit: number } | null;"
new_iface_next = "  getNextPromiseUnlock: () => { kept: number; limit: number | null } | null;"
content = apply_replace(content, old_iface_next, new_iface_next, "interface getNextPromiseUnlock")

old_iface_prog = """  getPromiseProgress: () => {
    currentStreak: number;
    bestStreak: number;
    unlockedLevel: number;
    currentLimit: number;
    currentPromiseCount: number;
    nextUnlock: { streak: number; limit: number } | null;
    progress: number;
    daysRemaining: number;
  };"""
new_iface_prog = """  getPromiseProgress: () => {
    currentKept: number;
    bestKept: number;
    unlockedLevel: number;
    currentLimit: number;
    currentPromiseCount: number;
    nextUnlock: { kept: number; limit: number | null } | null;
    progress: number;
    remainingKept: number;
  };"""
content = apply_replace(content, old_iface_prog, new_iface_prog, "interface getPromiseProgress")

if content == original:
    print("ℹ️  No changes needed – already up to date.")
    sys.exit(0)

if WRITE:
    backup = write_file(FILE, content, nl)
    print("🔨 Running tsc --noEmit...")
    result = subprocess.run(["npx", "tsc", "--noEmit"], cwd=BASE, capture_output=True, text=True)
    if result.returncode != 0:
        print("❌ TypeScript compilation failed:")
        print(result.stdout)
        print(result.stderr)
        shutil.copy(backup, FILE)
        print(f"🔄 Restored original from {backup}")
        sys.exit(1)
    print("✅ TypeScript compilation successful!")
else:
    print("\n=== DRY RUN – no files modified. ===")
    print("Run with '--write' to apply changes.")
    import difflib
    diff = difflib.unified_diff(
        original.splitlines(True), content.splitlines(True),
        fromfile=FILE, tofile=FILE
    )
    for line in diff:
        sys.stdout.write(line)
