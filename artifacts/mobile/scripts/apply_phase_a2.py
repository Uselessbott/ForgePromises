#!/usr/bin/env python3
"""
Phase A2 – Final replacements (simple string swap).
Backup, dry-run by default, --write applies changes, runs tsc check.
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

content, nl = read_file(FILE)
original = content

# 1. Replace getNextPromiseUnlock
old_next = """  function getNextPromiseUnlock(): { streak: number; limit: number } | null {
    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];
    if (!next) return null;
    return { streak: next.kept, limit: next.limit ?? Infinity };
  }"""
new_next = """  function getNextPromiseUnlock(): { kept: number; limit: number | null } | null {
    const next = PROMISE_UNLOCKS[promiseProgress.unlockedLevel + 1];
    if (!next) return null;
    return { kept: next.kept, limit: next.limit };
  }"""
if old_next in content:
    content = content.replace(old_next, new_next, 1)
    print("+ Replaced getNextPromiseUnlock")
elif new_next in content:
    print("- getNextPromiseUnlock already updated")
else:
    print("❌ Could not find getNextPromiseUnlock shim")
    sys.exit(1)

# 2. Replace getPromiseProgress
old_prog = """  function getPromiseProgress(): {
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
new_prog = """  function getPromiseProgress(): {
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

    const currentTier = PROMISE_UNLOCKS[unlockedLevel] ?? PROMISE_UNLOCKS[0];
    const milestoneStart = currentTier.kept;

    let progress = 100;
    let remainingKept = 0;
    if (nextUnlock) {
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
if old_prog in content:
    content = content.replace(old_prog, new_prog, 1)
    print("+ Replaced getPromiseProgress")
elif new_prog in content:
    print("- getPromiseProgress already updated")
else:
    print("❌ Could not find getPromiseProgress block")
    sys.exit(1)

# 3. Remove getSuccessfulPromiseDayStreak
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
  }
"""
if old_streak in content:
    content = content.replace(old_streak, "", 1)
    print("+ Removed getSuccessfulPromiseDayStreak implementation")
elif "getSuccessfulPromiseDayStreak" not in content:
    print("- getSuccessfulPromiseDayStreak already removed")
else:
    print("❌ Could not find getSuccessfulPromiseDayStreak block")
    sys.exit(1)

# 4. Interface and provider updates
# getNextPromiseUnlock interface line
old_iface_next = "getNextPromiseUnlock: () => { streak: number; limit: number } | null;"
new_iface_next = "  getNextPromiseUnlock: () => { kept: number; limit: number | null } | null;"
if old_iface_next in content:
    content = content.replace(old_iface_next, new_iface_next, 1)
    print("+ Updated interface getNextPromiseUnlock")
elif new_iface_next in content:
    print("- Interface getNextPromiseUnlock already updated")
else:
    print("❌ Could not find interface getNextPromiseUnlock")
    sys.exit(1)

# getPromiseProgress interface block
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
if old_iface_prog in content:
    content = content.replace(old_iface_prog, new_iface_prog, 1)
    print("+ Updated interface getPromiseProgress")
elif new_iface_prog in content:
    print("- Interface getPromiseProgress already updated")
else:
    print("❌ Could not find interface getPromiseProgress")
    sys.exit(1)

# Remove getSuccessfulPromiseDayStreak interface line
old_iface_streak = "  getSuccessfulPromiseDayStreak: () => number;\n"
if old_iface_streak in content:
    content = content.replace(old_iface_streak, "", 1)
    print("+ Removed getSuccessfulPromiseDayStreak from interface")
else:
    print("- getSuccessfulPromiseDayStreak interface already removed")

# Remove provider line
provider_line = "        getSuccessfulPromiseDayStreak,\n"
if provider_line in content:
    content = content.replace(provider_line, "", 1)
    print("+ Removed getSuccessfulPromiseDayStreak from provider")
else:
    print("- getSuccessfulPromiseDayStreak provider already removed")

if content == original:
    print("ℹ️  No changes needed.")
    sys.exit(0)

if WRITE:
    backup = write_file(FILE, content, nl)
    print("🔨 Running tsc --noEmit...")
    result = subprocess.run(["npx", "tsc", "--noEmit"], cwd=BASE, capture_output=True, text=True)
    if result.returncode != 0:
        print("❌ TypeScript compilation failed:")
        print(result.stdout)
        print(result.stderr)
        shutil.copy2(backup, FILE)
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
