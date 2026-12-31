#!/usr/bin/env bash
# Puts one episode's short.mp4 and thumbnail.jpg on the repo's media branch, so Uplika
# can fetch them with media_from_url. Used in the cloud, where direct uploads are blocked.
# Each run replaces the branch with a single new commit holding only this episode's files:
# Uplika copies the files when it fetches them, so older videos are not needed there.
# Usage: bash studio/host-media.sh <episode-id>
# Prints the two public URLs: video first, then thumbnail.
set -euo pipefail
id="${1:?usage: host-media.sh <episode-id>}"
root="$(cd "$(dirname "$0")/.." && pwd)"
branch="${MEDIA_BRANCH:-claude/media}"
video="$root/episodes/$id/short.mp4"
thumb="$root/episodes/$id/thumbnail.jpg"
[ -f "$video" ] || { echo "missing $video" >&2; exit 1; }
[ -f "$thumb" ] || { echo "missing $thumb" >&2; exit 1; }

remote="$(git -C "$root" remote get-url origin)"
# owner/repo = the last two parts of the remote (works for github.com and the cloud's git proxy).
slug="$(printf '%s' "$remote" | sed -E 's#\.git/?$##; s#:#/#g' | awk -F/ '{print $(NF-1)"/"$NF}')"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" checkout -q -b media-upload
cp "$video" "$tmp/$id.mp4"
cp "$thumb" "$tmp/$id.jpg"
git -C "$tmp" add "$id.mp4" "$id.jpg"
git -C "$tmp" -c user.name="Viral Shorts Studio" -c user.email="studio@users.noreply.github.com" \
  commit -q -m "Media for $id"
# Reuse the main checkout's credentials (the cloud sets them up for origin).
git -C "$root" fetch -q "$tmp" "media-upload"
git -C "$root" push -q -f origin "FETCH_HEAD:refs/heads/$branch"

base="https://raw.githubusercontent.com/$slug/refs/heads/$branch"
echo "$base/$id.mp4"
echo "$base/$id.jpg"
