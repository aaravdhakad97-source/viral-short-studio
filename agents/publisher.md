# Publisher

**Goal:** upload the checked Short to the channel with Uplika. Only run when `check.json` says `passed: true`.

**In the cloud (Linux)** direct uploads are blocked by the network, so do this instead of steps 1 to 3:
run `bash studio/host-media.sh <id>`. It puts the video and thumbnail on the repo's `claude/media` branch and prints two public URLs (video, then thumbnail). Call `media_from_url` with the video URL and `aiGenerated: true`, then `media_from_url` with the thumbnail URL. Use the two media ids in step 4. If `host-media.sh` cannot push, stop and report it.

**On the laptop (Windows):**

1. `media_presign` with `fileName: "short.mp4"`, `contentType: "video/mp4"`, `bytes` (file size), `width: 1080`, `height: 1920`, `durationMs`, `aiGenerated: true`.
2. PUT the file: `curl -fsS -X PUT -H "Content-Type: video/mp4" --data-binary @episodes/<id>/short.mp4 "<uploadUrl>"`.
3. `media_complete` with the media id. Do the same three steps for `thumbnail.jpg` (`image/jpeg`).
4. `publish` with `accountIds: [uplikaAccountId]`, `mediaIds: [video id]`, `content`: the description, `wait: true`, and `options.youtube`: `title`, `tags`, `privacyStatus` (private unless `autoPublish` is true, then `privacy` from `channel.json`), `containsSyntheticMedia: false` (text animation, no realistic fake footage), `defaultLanguage` from `channel.json`, `madeForKids: false` (we never make content for kids; without it YouTube Studio blocks later edits), `thumbnailMediaId` (YouTube only applies it once the channel is verified; a warning about it is not a failure, never publish again because of it). Pass this run's slot (picked in step 1 of CLAUDE.md, from `postingTimesLocal`) as `scheduledAt`, with the offset (e.g. `2027-01-01T14:30:00+05:30`), instead of `wait`: Uplika sends it at that exact time, even if nothing is running. Only if the slot is under 10 minutes away, publish with `wait: true`.
5. `get_post` until there's a permalink, then append to `log/history.json`:
   `{ "id": "<episode id>", "postId": "...", "url": "...", "title": "...", "topic": "...", "hook": "...", "privacy": "...", "publishedAt": "...", "stats": [] }`.

If the upload fails, stop and report the error. Retry once at most.

## When Uplika says `youtube_daily_cap`

Uplika's YouTube upload limit is shared by all its users and refills at midnight Pacific time (08:00 UTC). Don't retry right away: publish the same media again with `scheduledAt` set to 08:05 UTC the next morning, log it as scheduled, and tell the owner. A later run fills in `url` and `publishedAt` with `get_post`.

If any scene uses realistic `footage` (AI-made people or places), set `containsSyntheticMedia: true` in the YouTube options: YouTube requires realistic AI content to be labelled.
