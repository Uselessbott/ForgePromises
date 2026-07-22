from pathlib import Path

path = Path("app/(tabs)/index.tsx")
text = path.read_text()

if "import { router } from 'expo-router';" not in text:
    text = text.replace(
        "import React, { useMemo, useState } from 'react';\n",
        "import React, { useMemo, useState } from 'react';\nimport { router } from 'expo-router';\n"
    )

if "PromiseIsland" not in text:
    text = text.replace(
        "import { ProgressRing } from '@/components/ProgressRing';\n",
        "import { ProgressRing } from '@/components/ProgressRing';\nimport { PromiseIsland } from '@/components/PromiseIsland';\n"
    )

path.write_text(text)
print("✅ Imports patched.")
