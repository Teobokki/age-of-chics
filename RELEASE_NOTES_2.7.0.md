# AGE OF CHICS™ BY HYPERION 2.7.0

The slide system now works like Emblade Starheart™.

**Changed**
- **START** now opens the new **scene board** (the Emblade Starheart-style slide system) instead of the slide viewer.
- The scene board shows one scene at a time, whole and uncropped, in a rounded frame, with small **‹ ›** arrows at the sides and a **1 / N** counter when there is more than one scene. The arrows wrap around from the last scene to the first.
- Until scenes are published, the board shows the existing **7-slide main deck** as its scenes.
- **Online sync:** the board checks `board.json` on Teobokki/age-of-chics at startup and every 10 minutes, downloads newer published scenes (checked by size and sha256), and keeps them cached in `%LOCALAPPDATA%\AGE OF CHICS\board`. Offline, it keeps the cached scenes or the 7 bundled slides.
- New **AGE OF CHICS™ BY HYPERION FULLSCREEN MODE** button under the board. Esc, Q or F5 leaves fullscreen. Arrow keys, Space, PageUp/PageDown, Home and End work in fullscreen.
- On the board: **Right / Space / PageDown** = next scene, **Left / PageUp** = previous scene, **Home / End** = first / last scene, **F5** or **View > Present** = fullscreen mode, **Esc** or **Home** = back to the home screen.
- New **View > Scene board** menu item.

**Owner-only (shown only on a PC that has `owner.json` with `"owner": true` in `%LOCALAPPDATA%\AGE OF CHICS` or `%LOCALAPPDATA%\Emblade Starheart`, and the GitHub CLI signed in as Teobokki; no password or token is stored in the app)**
- A scrolling strip of scene thumbnails (click one to show it) and a scene count.
- **+ ADD SCENE**, **◀ Move**, **Move ▶**, and **EX DEV ONLY CONTROLS**, which opens **Replace**, **Delete** and **AOC ADAUGA**.
- Pictures are picked from your Downloads folder. There is no limit on the number of scenes. Edits are saved as a local draft in `%LOCALAPPDATA%\AGE OF CHICS\owner\board-draft`, and players see nothing until you publish.
- **AOC ADAUGA** asks you to confirm, then publishes all scenes as a `board-N` release plus `board.json` on Teobokki/age-of-chics. It does not change the HYPERION DIGITAL EX store.

**Unchanged**
- Home screen: **START**, **AOC™ DLC 2026** (26-slide DLC in the same viewer) and **debauche lux zvr™ JANUARY 12 2027** with its live countdown.
- The 7-slide main deck viewer is still available from **View > Slides**, with its thumbnails, Present, Open file…, Reload, Export PDF and Open original deck.
- File menu (Open file…, Reload, Use bundled deck, Open original deck, Export PDF, Exit), Help > Check for updates, the startup update check, and the About box.
- No new images or slide content were added or published.

©2026 EX Inc./HYPERION DIGITAL ©2026
