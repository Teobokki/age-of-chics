# AGE OF CHICS™ BY HYPERION 2.7.4

Delta update from 2.7.3 (only the app script changed; nothing was rebuilt from scratch).

**Faster buttons**
- Scene pictures are decoded once and cached. ‹ ›, thumbnails, the AGE OF CHICS™ home button and returning from fullscreen no longer decode the 2001×1125 PNGs or rebuild all 74 thumbnails on every click.
- The thumbnail strip is only rebuilt when the scenes change; moving between scenes just moves the highlight. Missing thumbnails are decoded in a background thread and filled in gradually.
- The next and previous scenes are prepared in the background so the next click is ready.
- The smooth-scaled picture is cached per window size instead of being rescaled on every repaint.
- FULLSCREEN MODE opens lazily: scenes are decoded when shown instead of decoding all 74 first.
- The "not published yet" check no longer re-encodes every scene to JPEG on the GUI thread on every click; it compares cached file hashes and remembers the draft that was last published.
- **+ ADD SCENE**, Replace, Delete and Move keep the already saved draft scenes in place and only copy the new picture, instead of rewriting every draft file.
- **AOC ADAUGA**: the GitHub sign-in check now runs in the background after the confirmation, so the progress window appears right away.
- The first PowerPoint sync computes its picture comparison in the background thread.

**AOC ADAUGA publish fix**
- Fixed `Publishing failed: upload failed: HTTP 422 ... ReleaseAsset.name already exists`.
- The new board version is one higher than the highest of board.json and every existing `board-*` release on GitHub, so a leftover partial `board-N` release is never reused.
- The board release is created empty, then all scenes are uploaded with `gh release upload --clobber` in batches of 20. If GitHub still reports "already exists", the asset is deleted and uploaded again.
- **AOC ADAUGA** is disabled as soon as it is clicked and a guard ignores a second click until publishing finishes or is cancelled.

**Unchanged**
- AGE OF CHICS™ home button, EX DEV ONLY CONTROLS beside AGE OF CHICS™ BY HYPERION FULLSCREEN MODE, owner.json unlock without gh, AOC ADAUGA finding gh in Emblade Starheart owner tools, PowerPoint live link inside EX DEV ONLY CONTROLS, saved + ADD SCENE draft, 74 default slides, AOC™ DLC 2026 (26 slides), debauche lux zvr™ JANUARY 12 2027, View > Slides (7 slides), and the name AGE OF CHICS™ BY HYPERION.

©2026 EX Inc./HYPERION DIGITAL ©2026
