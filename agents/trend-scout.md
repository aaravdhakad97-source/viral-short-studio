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
