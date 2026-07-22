from pathlib import Path
import re

path = Path("android/app/src/main/java/com/forgepromises/app/WidgetSnapshotRepository.kt")
text = path.read_text()

# Add fields to WidgetSnapshot
text = re.sub(
    r"(val todayTasks: List<WidgetTodayTask>,\s*)"
    r"(val theme: String = \"super_amoled\",)",
    r"""\1
    val hasDailyPromise: Boolean = false,
    val selectedPromiseName: String? = null,
    val selectedPromiseCompleted: Boolean = false,
    \2""",
    text,
    count=1,
    flags=re.MULTILINE,
)

# Add parsing
text = re.sub(
    r"""todayTasks\s*=\s*todayTasks,\s*
\s*theme\s*=\s*theme,""",
    """todayTasks = todayTasks,
                hasDailyPromise = obj.optBoolean("hasDailyPromise", false),
                selectedPromiseName = obj.optString("selectedPromiseName", ""),
                selectedPromiseCompleted = obj.optBoolean("selectedPromiseCompleted", false),
                theme = theme,""",
    text,
    count=1,
    flags=re.MULTILINE,
)

path.write_text(text)
print("✅ WidgetSnapshotRepository updated.")
