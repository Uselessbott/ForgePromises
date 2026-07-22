from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

anchor = "        {/* Today's Promise */}"

component = """
        <PromiseIsland
          kept={promiseProgress.currentKept}
          current={promiseProgress.currentPromiseCount}
          limit={promiseProgress.currentLimit}
          unlimited={promiseProgress.nextUnlock === null}
          onPress={() => router.push('/promises')}
        />

"""

if "<PromiseIsland" not in text:
    text = text.replace(anchor, component + anchor)

path.write_text(text)
print("✅ Promise Island inserted.")
