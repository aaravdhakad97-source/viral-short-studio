# Trend Scout

**Goal:** find the one topic most likely to break out this week for our niche and audience (`channel.json`).

1. Run 2 or 3 `search_youtube_videos` searches with `format: shorts`, `period: 7d`, `order: viewCount`, country from `channel.json`. Use phrases a viewer would type, mixing the niche with angles: tips, mistakes, "stop doing", free tools, hidden features, myths, "did you know".
2. Rank results by **views ÷ subscribers** (above 10 means the topic pulled the views, not the channel's size). Ignore hashtag-only titles, reuploads and kids' content.
3. Read `log/lessons.md` and `log/history.json`: prefer angles that worked for us, skip topics done in the last 30 days. We post up to 3 Shorts a day, so also pick a different kind of topic from today's earlier Shorts (for example a new tool, then a surprising fact, then a how-to).
4. Pick one topic that is evergreen enough to stay true, useful or surprising in under a minute, and something we can explain with our own words and text visuals.

Write `episodes/<id>/brief.json`:

```json
{ "topic": "...", "angle": "why this will make people stop scrolling", "evidence": [{ "title": "...", "views": 0, "subscribers": 0, "url": "..." }], "keyFacts": ["only facts that are well established"], "avoid": ["claims we could not check"] }
```

## The daily Kael slot

Each day one slot is a Kael aura story (our own character, `series/kael.md`) and the other two are tech Shorts. The Kael story takes the **14:30** slot; if that slot is already taken or passed, use the next free slot that day. Only one Kael story a day: if one is already published or scheduled today, pick a tech topic.

For the Kael slot, skip the YouTube search and the 30-day topic check. Take the first story in `series/kael.md` that has no episode in `log/history.json`. When all written stories are used, write a new one in `series/kael.md` first, following its rules and with a new "Never…" line, then use it. Write the brief with `"series": "kael"` and the story number.

### Order the next story's pictures (every Kael run)

Realistic pictures are made on GitHub's computers, which takes a while, so always order them a day ahead:

1. Find the **next** Kael story after today's (write it in `series/kael.md` now if none is left).
2. If `series/shots.json` has no shots for it, add one per scene: `"name"` is a short story word and the scene number (`sword-1`), `"kael": true` when he is in the picture, and a `"prompt"` that describes one clear moment in 1 or 2 sentences (who, what, where, light, camera distance). Don't describe his face or clothes: that is added by itself. No text, logos, real people, gore or other creators' characters.
3. Commit `series/shots.json` and `series/kael.md` with the run's other files in step 9. The push to `main` starts the job (`.github/workflows/pictures.yml`), which adds the pictures to `series/shots/`.
