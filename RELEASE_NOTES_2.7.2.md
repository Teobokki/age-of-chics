# AGE OF CHICS™ BY HYPERION 2.7.2

Delta update from 2.7.1 (only the app script changed; nothing was rebuilt from scratch).

**New**
- The home screen **START** button is renamed **AGE OF CHICS™**. It still opens the scene board.
- **START powered by PowerPoint (owner PC only):** on the owner's PC, START links to `Downloads\AGE OF CHICS.pptx` automatically (or to any .pptx/.ppt chosen with **LINK PPTX**). The linked path is saved in `%LOCALAPPDATA%\AGE OF CHICS\config.json`.
- When the linked PowerPoint file is saved, START notices within a few seconds, renders the slides in the background from a temporary copy (so the file open in PowerPoint is never locked, and an already-open PowerPoint is left running), and updates the START scenes, the `1 / N` counter and the thumbnail strip. No slide limit.
- **LINK PPTX**, **UNLINK PPTX** and the PowerPoint sync status (for example `PowerPoint synced (74 slides)`, `Updating from PowerPoint…`, `Manual edits (PowerPoint sync paused)`) are only inside **EX DEV ONLY CONTROLS**.
- PowerPoint slides and pictures added with **+ ADD SCENE** are saved together in the owner draft (`%LOCALAPPDATA%\AGE OF CHICS\owner\board-draft`), so they survive restarts. Added pictures are kept when the PowerPoint deck changes.
- Replace, Delete or Move on a PowerPoint slide switches to manual edits and pauses PowerPoint syncing so the edit is not overwritten; **LINK PPTX** starts syncing again. **UNLINK PPTX** stops following the file and keeps the scenes.
- **AOC ADAUGA** publishes the current START scenes (PowerPoint slides plus added pictures, unlimited) as a `board-N` release plus `board.json`, and everyone gets them automatically.

**Unchanged**
- The publish button is still **AOC ADAUGA**.
- For everyone else (not the owner), START works as in 2.7.1: the online published scenes if a board is published, otherwise the bundled 74-slide START deck.
- **View > Slides** (7-slide main deck), **AOC™ DLC 2026** (26 slides), **debauche lux zvr™ JANUARY 12 2027** and its countdown, fullscreen mode, keyboard shortcuts, File / View / Help menus, update check and About.
- The other home buttons: **AOC™ DLC 2026** and **debauche lux zvr™ JANUARY 12 2027**.
- The app name **AGE OF CHICS™ BY HYPERION** everywhere else.

©2026 EX Inc./HYPERION DIGITAL ©2026
