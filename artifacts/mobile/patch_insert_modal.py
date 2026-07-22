from pathlib import Path

p=Path("app/(tabs)/index.tsx")
t=p.read_text()

anchor="""
      </ScrollView>
    </View>
"""

insert="""
      </ScrollView>

      <DailyPromiseModal
        visible={showPromiseModal}
        promises={promiseHabits}
        onConfirm={(id) => {
          selectDailyPromise(id);
          setShowPromiseModal(false);
        }}
      />

    </View>
"""

t=t.replace(anchor,insert)

p.write_text(t)
print("done")
