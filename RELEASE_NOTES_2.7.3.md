# AGE OF CHICS™ BY HYPERION 2.7.3

Delta update from 2.7.2 (only the app script changed; nothing was rebuilt from scratch).

**Fixed**
- **EX DEV ONLY CONTROLS** now shows on the owner's PC whenever `owner.json` has `"owner": true` (in `%LOCALAPPDATA%\AGE OF CHICS` or `%LOCALAPPDATA%\Emblade Starheart`). 2.7.2 also required the GitHub CLI (`gh`) on PATH, but on the owner's PC gh lives in Emblade Starheart's owner tools folder (`%LOCALAPPDATA%\Emblade Starheart\owner\tools\gh\bin\gh.exe`), so the controls stayed hidden.
- **AOC ADAUGA** now finds the GitHub CLI the same way Emblade Starheart does: Emblade Starheart's owner tools folder (or a `gh_dir` / `tools_dir` set in `owner.json`), then gh on PATH or the standard GitHub CLI folders. It still publishes with the GitHub CLI signed in as Teobokki.
- If gh is missing or not signed in as Teobokki, clicking **AOC ADAUGA** shows a clear message and keeps the scenes saved in the draft; the controls are no longer hidden.

**Changed**
- The **EX DEV ONLY CONTROLS** button moved from the owner row under the thumbnail strip to the row under the scene board, right beside **AGE OF CHICS™ BY HYPERION FULLSCREEN MODE**. It is shown only on the owner's PC.

**Unchanged**
- Inside **EX DEV ONLY CONTROLS**: Replace, Delete, **LINK PPTX**, **UNLINK PPTX**, the PowerPoint sync status and **AOC ADAUGA**.
- The owner row keeps the thumbnail strip, **+ ADD SCENE**, **◀ Move** and **Move ▶**.
- PowerPoint live link and auto-sync, added pictures saved in the owner draft, the home button **AGE OF CHICS™**, the bundled 74-slide START deck, **View > Slides** (7 slides), **AOC™ DLC 2026** (26 slides), **debauche lux zvr™ JANUARY 12 2027** and its countdown, fullscreen mode, menus, update check, About, and the app name **AGE OF CHICS™ BY HYPERION**.

©2026 EX Inc./HYPERION DIGITAL ©2026
