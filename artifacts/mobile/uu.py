#!/usr/bin/env python3

from pathlib import Path
import re
import sys

path = Path("context/HabitsContext.tsx")

text = path.read_text(encoding="utf-8")

original = text

# ----------------------------------------------------------------------
# Ensure Alert is imported
# ----------------------------------------------------------------------

if "Alert" not in text:
    m = re.search(r"from ['\"]react-native['\"]", text)
    if not m:
        print("Couldn't find react-native import.")
        sys.exit(1)

    start = text.rfind("import", 0, m.start())

    line_end = text.find("\n", start)

    line = text[start:line_end]

    if "{" in line:
        line = line.replace("{", "{ Alert,", 1)
    else:
        print("Unexpected react-native import style.")
        sys.exit(1)

    text = text[:start] + line + text[line_end:]

# ----------------------------------------------------------------------
# Patch createHabit
# ----------------------------------------------------------------------

create_old = """  async function createHabit(data: Omit<Habit, 'id' | 'createdAt' | 'archived' | 'sortOrder'>) {
"""

create_new = """  async function createHabit(data: Omit<Habit, 'id' | 'createdAt' | 'archived' | 'sortOrder'>) {
    if ((data.priority || 'optional') === PROMISE_PRIORITY && !canCreatePromise()) {
      Alert.alert(
        'Promise limit reached',
        'Complete more Promises to unlock additional Promise slots.'
      );
      return;
    }

"""

if create_old in text and "Promise limit reached" not in text:
    text = text.replace(create_old, create_new)

# ----------------------------------------------------------------------
# Patch updateHabit
# ----------------------------------------------------------------------

update_old = """  async function updateHabit(id: string, updates: Partial<Habit>) {
    const updatedHabit = habits.find(h => h.id === id);
"""

update_new = """  async function updateHabit(id: string, updates: Partial<Habit>) {
    const updatedHabit = habits.find(h => h.id === id);

    if (
      updates.priority === PROMISE_PRIORITY &&
      updatedHabit &&
      updatedHabit.priority !== PROMISE_PRIORITY &&
      !canCreatePromise()
    ) {
      Alert.alert(
        'Promise limit reached',
        'Complete more Promises to unlock additional Promise slots.'
      );
      return;
    }

"""

if update_old in text and text.count("Promise limit reached") == 1:
    text = text.replace(update_old, update_new)

if text == original:
    print("Nothing changed.")
    sys.exit(1)

path.write_text(text, encoding="utf-8")

print("✓ Promise capacity enforcement added.")

