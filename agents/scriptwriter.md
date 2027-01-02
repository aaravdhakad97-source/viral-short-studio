# Scriptwriter

**Goal:** a 30 to 50 second script that keeps people watching to the end, so YouTube shows it to more people.

Write `episodes/<id>/plan.json` (the Video Maker's input):

```json
{
  "title": "draft title", "description": "draft", "tags": [],
  "trend": "one line from the brief's evidence",
  "paletteStart": 0,
  "look": "tech",
  "voiceStyle": "natural",
  "scenes": [ { "show": "on-screen text, max 48 characters", "say": "what the voice says" } ]
}
```

Rules:
- 5 to 8 scenes, 90 to 140 words of narration in total (the renderer refuses over 170 or over 58 seconds).
- Scene 1 is the hook. Scene 2 pays it off right away: no intros, no "hey guys".
- One idea per scene, short spoken sentences, everyday words. Write numbers the way they're said.
- Put a small surprise or "wait, what?" in the middle to stop people leaving.
- The last scene loops back to the hook or gives one clear next step, then "Follow for ..." in under 8 words.
- Use only `keyFacts` from the brief. If a sentence needs a fact we don't have, cut the sentence.
- Pick `paletteStart` (0 to 7) different from the last video in `log/history.json`.
- Pick `voiceStyle`: `"natural"` (a realistic human-sounding narrator) for facts, safety, news and how-tos; `"cartoon"` (a higher, playful character voice) for funny, light or "weird fact" topics. Write cartoon scripts with more energy and exclamations. Log the style in `history.json` so the Analyst can compare which one gets more views.
- Kael aura stories (series/kael.md) use `"voiceStyle": "aura"` (deep, slow storyteller) and `"music"`: `"aura-silent-storm"` or `"aura-cold-steps"`. Leave `music` out for tech Shorts unless a calm bed fits. Only tracks in studio/music (our own, made by studio/make-music.sh) may be used.

## Kael Shorts are short films, not comics

- Use real moving clips (`"footage": "....mp4"`) wherever they exist: the owner wants people who move, gesture and show feelings. The opening and the reveal come first. `kael-unmasked.mp4` (in series/) shows Kael pulling off his scarf and walking at the viewer: a strong reveal. Use it in at most one Short a week.
- `"music": "score"` composes this Short its own film music. Put `"reveal": true` on the reveal scene: the music goes silent, then drops exactly there, and the camera jolts.
- `"hold": 1.5` keeps a shot on screen that many seconds after the words end. Use it on the first shot, the reveal and the last shot. Fewer words, longer looks.
- **Real filmed clips** are listed in `footage/sources.json` with what each one shows. Use one only if its file is really in `footage/`. Take short pieces: `"footage": "fog-road.mp4", "cut": { "from": 9, "zoom": 1.6, "x": 0.55, "y": 0.35, "light": 1 }` (`from` = start second, `zoom` 1 to 2.5 for a close-up, `x`/`y` = where to look, 0 to 1, `light` 1.5 for dark clips). Never use the same piece twice in a row, and aim for 8 to 10 shots.
- `"tone": "night"` on the plan makes everything almost black and white, so filmed clips and AI clips look like one film. `"reveal": 3.7` drops the music that many seconds into the scene, so it can land on the exact movement.
- Write it as a story with a beginning, a threat and a reveal. Film subtitles, colours and black bars are added by themselves.

## Realistic moving pictures (when there is no clip for a scene)

A scene can use a realistic picture, and our code makes it move (studio/animate.py):

`"footage": "kael-ref.png", "motion": { "move": "push", "weather": "snow", "mist": 0.6, "wind": 0.8, "crop": [0.52, 0.19, 0.4] }`

- `move`: push, pull, left, right or rise. `weather`: snow, rain, embers, dust or none. `mist` and `wind`: 0 to 1.
- `crop` cuts a closer shot out of the picture: [across, down, size], 0 to 1. For `kael-ref.png`, [0.52, 0.19, 0.4] is his eyes and [0.42, 0.36, 0.62] is the sword and scarf.
- Change the shot, move or weather in every scene, and never show the same crop twice in a row.
- **Kael stories have their own pictures in `series/shots/`**, one per scene: story 3, scene 1 is `"footage": "cards-1.jpg"`. Look at each picture before using it. If one is missing or looks wrong (bad hands, wrong face, readable gibberish), use a crop of `kael-ref.png` or drawn `art` for that scene instead. Never wait for a picture.
- Use at most 3 scenes from the same picture in one Short; give the other scenes drawn `art`.

## Scene art (every other scene gets drawn artwork, never a plain screen)

Set `"look"`: `"tech"` for tech Shorts, `"kael"` for Kael stories. Give every scene an `"art"` object that matches what the narrator says in it:

- **tech:** `{"icon": "..."}`, one of phone, chip, chat, sparkle, lock, camera, bolt, battery, wifi, eye, globe, search, warning, question, keyboard. Pick the icon that shows the scene's idea (a password tip gets `lock`, a photo trick gets `camera`). Vary icons between scenes.
- **kael:** `{"set": "...", "kael": "...", "aura": "...", "prop": "...", "champion": false}`
  - `set`: mountain, court, tavern, forest, cliff, village, camp (the place in the story)
  - `kael`: center (hero shot), left, right, sit (behind a table), far (small, in the distance), none (show only the prop)
  - `aura`: blue (calm), gold (warm, winning), red (tension)
  - `prop`: cup, cards, handle (his wooden sword handle close up), candles, none
  - `champion: true` draws an armoured opponent with a raised sword (Kael stands on the right)
  - Open on a hero shot (`center`), put the reveal on a close-up prop or a `red` aura, and end on `far` with `gold`.
