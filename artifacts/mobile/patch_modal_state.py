from pathlib import Path

p=Path("app/(tabs)/index.tsx")
t=p.read_text()

anchor="const promiseHabits = getTodayPromiseHabits();"

insert="""
const promiseHabits = getTodayPromiseHabits();

const [showPromiseModal, setShowPromiseModal] = useState(false);

useEffect(() => {

  if (hasDailyPromise()) {
    setShowPromiseModal(false);
    return;
  }

  if (promiseHabits.length === 1) {
    selectDailyPromise(promiseHabits[0].id);
    return;
  }

  if (promiseHabits.length > 1)
    setShowPromiseModal(true);

}, [today]);
"""

t=t.replace(anchor,insert)

p.write_text(t)
print("done")
