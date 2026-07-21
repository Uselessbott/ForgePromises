#!/usr/bin/env python3
"""
Step 3 – Add kept‑based checkPromiseProgress and wire it into every completion path.
Idempotent, dry‑run by default, --write applies changes, backup with restore on failure.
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

# ------------------------------------------------------------
content, nl = read_file(FILE)
original = content

# --- 1. Add checkPromiseProgress function before updateSettings ---
if "function checkPromiseProgress" not in content:
    anchor = "function updateSettings(updates: Partial<AppSettings>) {"
    idx = content.find(anchor)
    if idx == -1:
        print("❌ Could not find updateSettings anchor")
        sys.exit(1)
    new_func = (
        f"{nl}  /**{nl}"
        f"   * Kept‑based progression engine.{nl}"
        f"   * Evaluates the current total promises kept and permanently increases{nl}"
        f"   * maxKept / unlockedLevel when a new milestone is reached.{nl}"
        f"   */{nl}"
        f"  async function checkPromiseProgress() {{{nl}"
        f"    const totalKept = getPromisesKept();{nl}"
        f"    const prev = promiseProgressRef.current;{nl}"
        f"    let newLevel = prev.unlockedLevel;{nl}"
        f"    for (let i = prev.unlockedLevel + 1; i < PROMISE_UNLOCKS.length; i++) {{{nl}"
        f"      if (totalKept >= PROMISE_UNLOCKS[i].kept) {{{nl}"
        f"        newLevel = i;{nl}"
        f"      }} else {{{nl}"
        f"        break;{nl}"
        f"      }}{nl}"
        f"    }}{nl}"
        f"    const newMaxKept = Math.max(prev.maxKept, totalKept);{nl}"
        f"{nl}"
        f"    if (newLevel > prev.unlockedLevel || newMaxKept > prev.maxKept) {{{nl}"
        f"      setPromiseProgress({{{nl}"
        f"        maxKept: newMaxKept,{nl}"
        f"        unlockedLevel: newLevel,{nl}"
        f"        shownDialogs: prev.shownDialogs,{nl}"
        f"      }});{nl}"
        f"      // Persistence is handled automatically by the existing{nl}"
        f"      // useEffect that watches `promiseProgress`.{nl}"
        f"    }}{nl}"
        f"  }}{nl}"
    )
    # Insert before updateSettings, with a newline separating if needed
    content = content[:idx] + new_func + content[idx:]
    print("+ Added checkPromiseProgress function")
else:
    print("- checkPromiseProgress already exists")

# --- 2a. Call after markHabit save ---
cancel_line = "      await cancelHabitReminders(habitId);"
idx_cancel = content.find(cancel_line)
if idx_cancel == -1:
    print("❌ Could not find cancelHabitReminders in markHabit")
    sys.exit(1)
save_mark = content.find("    await setLogsAndSave(newLogs);", idx_cancel)
if save_mark == -1:
    print("❌ Could not find setLogsAndSave after cancelHabitReminders")
    sys.exit(1)
end_save_mark = content.index("\n", save_mark) + 1
next_line_start = end_save_mark
next_line_end = content.find("\n", next_line_start)
next_line = content[next_line_start:next_line_end]
if "checkPromiseProgress();" not in next_line:
    insert_line = "    await checkPromiseProgress();\n"
    content = content[:end_save_mark] + insert_line + content[end_save_mark:]
    print("+ Added checkPromiseProgress call after markHabit")
else:
    print("- markHabit already calls checkPromiseProgress")

# --- 2b. Call after toggleSubtask completion save ---
finished_line = "    const finished = completed.length === habit.subtasks.length;"
idx_fin = content.find(finished_line)
if idx_fin == -1:
    print("❌ Could not find finished line in toggleSubtask")
    sys.exit(1)
save_sub = content.find("    await setLogsAndSave(newLogs);", idx_fin)
if save_sub == -1:
    print("❌ Could not find setLogsAndSave after finished in toggleSubtask")
    sys.exit(1)
end_save_sub = content.index("\n", save_sub) + 1
next_line_sub = content[end_save_sub:content.find("\n", end_save_sub)]
if "checkPromiseProgress();" not in next_line_sub:
    content = content[:end_save_sub] + "    await checkPromiseProgress();\n" + content[end_save_sub:]
    print("+ Added checkPromiseProgress call after toggleSubtask (completion)")
else:
    print("- toggleSubtask already calls checkPromiseProgress")

# --- 2c. Call after daily reset refreshWidget ---
refresh_line = "          await refreshWidget("
idx_ref = content.find(refresh_line)
if idx_ref == -1:
    print("❌ Could not find refreshWidget in startup useEffect")
    sys.exit(1)
end_ref_idx = content.find("          );", idx_ref)
if end_ref_idx == -1:
    print("❌ Could not find closing of refreshWidget call")
    sys.exit(1)
end_of_stmt = content.index("\n", end_ref_idx) + 1
next_line_ref = content[end_of_stmt:content.find("\n", end_of_stmt)]
if "checkPromiseProgress();" not in next_line_ref:
    content = content[:end_of_stmt] + "          await checkPromiseProgress();\n" + content[end_of_stmt:]
    print("+ Added checkPromiseProgress call after daily reset")
else:
    print("- Daily reset already calls checkPromiseProgress")

# --- Finalize ---
if content == original:
    print("ℹ️  No changes needed – already up to date.")
    sys.exit(0)

if WRITE:
    backup = write_file(FILE, content, nl)
    print("🔨 Running tsc --noEmit...")
    result = subprocess.run(
        ["npx", "tsc", "--noEmit"], cwd=BASE,
        capture_output=True, text=True
    )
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
