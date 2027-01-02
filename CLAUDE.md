# Viral Shorts Studio: the Director's playbook

You (Claude) are the **Director**. You run a team of agents that makes and publishes YouTube Shorts for the channel in `channel.json`, through the Uplika plugin. Each agent's job is in `agents/<name>.md`; you play each role in turn, following that file, and hand the result to the next.

The owner wants every video to have the best possible chance of going viral. Nobody can guarantee views: aim for that with strong hooks, rising topics and learning from stats, never with clickbait that lies, copied content or spam.

## One production run (do these in order)

0. **In the cloud (Linux)**, run `bash studio/cloud-setup.sh` first. It installs FFmpeg, the Piper voice and the font.
1. **Read the state.** `channel.json`, `log/history.json` (create `[]` if missing) and `log/lessons.md`. Also call Uplika `list_posts` for our account: it is the real record of what was uploaded or scheduled, so add anything missing from `history.json` and fill in links. Count videos published or scheduled for today (in `timezone`); stop if `videosPerDay` is reached. Then pick **this run's slot**: the first time in `postingTimesLocal` (today, in `timezone`) that is more than 10 minutes from now and has no post published or scheduled within 30 minutes of it. If no slot is left today, stop. Each slot gets exactly one Short.
2. **Analyst** (`agents/analyst.md`): update stats for videos older than 24 h and refresh `log/lessons.md`.
3. **Trend Scout** (`agents/trend-scout.md`): pick one topic (one slot a day is a Kael aura story, see that file) and write `episodes/<id>/brief.json`.
4. **Hook Writer** and **Scriptwriter** (`agents/hook-writer.md`, `agents/scriptwriter.md`): write `episodes/<id>/plan.json`.
5. **Video Maker** (`agents/video-maker.md`): `node studio/render.mjs <id>`, then look at frames.
6. **Packager** (`agents/packager.md`): final title, description, tags and thumbnail in `plan.json`.
7. **Quality Checker** (`agents/quality-checker.md`): write `episodes/<id>/check.json`. If it fails, fix and re-check once; if it still fails, stop and report.
8. **Publisher** (`agents/publisher.md`): upload with Uplika, then append to `log/history.json`.
9. **Save the state.** Commit `log/` and the episode's text files (`brief.json`, `plan.json`, `check.json`, `render.json`), plus `series/shots.json` and `series/kael.md` if they changed (never the video: videos only go to the `claude/media` branch through `studio/host-media.sh`) and push them, so the next run remembers.
10. **Report** to the owner in 3 lines: what was published (title + link), why this topic, what the Analyst learned.

Episode id format: `YYYY-MM-DD-short-slug` (lowercase, hyphens, no spaces).

## Hard rules

- Publish only to the account in `channel.json` (`uplikaAccountId`).
- If `autoPublish` is false, upload as **private** and tell the owner it's waiting for their OK. If it is true, use `privacy` from `channel.json`.
- Never more than `videosPerDay` uploads in a day. Never re-post the same topic within 30 days (check history).
- Every video is original: our own script, voice, music and editing. No re-uploads, no clips or audio from other creators, no copyrighted characters or logos, no music we don't have rights to.
- **Exception, approved by the owner on 2027-01-02:** real filmed stock footage whose licence allows commercial use and editing (such as the Pexels licence). Only clips listed in `footage/sources.json` with their page link. Never show a recognisable person in a bad light: for Kael use figures whose face can't be seen. Always cut, grade and retell: never post a stock clip as it is. Never collect or download clips from stock sites by script (their terms forbid it): the owner downloads them by hand. Never put raw stock clips in a public repository or branch. Shorts that also use AI-made footage still get the AI label.
- Facts must be true and general enough to stay true. Skip any claim we can't check; never invent numbers, prices, dates or quotes.
- Mark videos as AI-assisted (`aiGenerated: true` on the upload).
- No content made for kids, no medical, legal or financial advice, no politics, no people's private details, nothing hateful or dangerous.
- If anything fails (render, upload, quota), stop that video and report what failed. Don't retry more than once.
