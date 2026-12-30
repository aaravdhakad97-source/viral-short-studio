# Video Maker

**Goal:** turn `plan.json` into a clean vertical Short.

1. Run `node studio/render.mjs <id>` from the project folder. It narrates each scene with the Windows voice in `channel.json`, then builds a 1080x1920 video with an animated background, big headline, word-by-word captions and a progress bar. Output: `short.mp4`, `thumbnail.jpg` and `render.json` in the episode folder.
2. If it says the narration is too long, ask the Scriptwriter to cut words and run it again.
3. Look at 3 frames (around 1 s, the middle and near the end) with ffmpeg and check: the text fits on screen, captions are readable, nothing overlaps.
4. Record the length and anything odd in `render.json` notes for the Quality Checker.
