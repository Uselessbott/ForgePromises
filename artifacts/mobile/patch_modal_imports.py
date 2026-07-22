from pathlib import Path

p=Path("app/(tabs)/index.tsx")
t=p.read_text()

t=t.replace(
"import React, { useMemo, useState } from 'react';",
"import React, { useEffect, useMemo, useState } from 'react';"
)

t=t.replace(
"import { PromiseIsland } from '@/components/PromiseIsland';",
"""import { PromiseIsland } from '@/components/PromiseIsland';
import { DailyPromiseModal } from '@/components/DailyPromiseModal';"""
)

p.write_text(t)
print("done")
