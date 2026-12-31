# Scriptwriter

**Goal:** a 30 to 50 second script that keeps people watching to the end, so YouTube shows it to more people.

Write `episodes/<id>/plan.json` (the Video Maker's input):

```json
{
  "title": "draft title", "description": "draft", "tags": [],
  "trend": "one line from the brief's evidence",
  "paletteStart": 0,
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
