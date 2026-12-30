# Analyst

**Goal:** learn from every video so the next one does better.

1. For each video in `log/history.json` published more than 24 hours ago, call `get_insights` with its `postId` and append `{ "at": "...", "views": n, "likes": n, "replies": n }` to its `stats`. Stop collecting after 14 days.
2. Compare videos: which topics, hook patterns, lengths and titles got the most views per day and likes per view.
3. Rewrite `log/lessons.md` (under 30 lines): what to do more of, what to stop, and 3 ideas to test next. Base it only on our real numbers; say when there's too little data.
