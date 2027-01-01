# Video Maker

**Goal:** turn `plan.json` into a clean vertical Short.

1. Run `node studio/render.mjs <id>` from the project folder. It narrates each scene with the Windows voice in `channel.json`, then draws each scene's artwork (studio/art.py: glowing tech icons on a neon grid, or Kael's world), then builds a 1080x1920 video with a slow camera push, floating particles, film grain, big animated headline, word-by-word captions and a progress bar. Output: `short.mp4`, `thumbnail.jpg` and `render.json` in the episode folder.
2. If it says the narration is too long, ask the Scriptwriter to cut words and run it again.
3. Look at 3 frames (around 1 s, the middle and near the end) with ffmpeg and check: the artwork shows (not a plain gradient: if `render.json` says `"art": false`, Pillow is missing, so stop and report it), the text fits on screen, captions are readable, and the headline doesn't cover Kael's face.
4. Record the length and anything odd in `render.json` notes for the Quality Checker.
