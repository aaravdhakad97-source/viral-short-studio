#!/usr/bin/env bash
# Prepares a fresh Linux cloud machine for the studio: FFmpeg, the Piper voice and an open-licence font.
# Safe to run more than once.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v ffmpeg >/dev/null 2>&1; then
  SUDO=""
  if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then SUDO="sudo"; fi
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq ffmpeg >/dev/null
fi
# grep without -q reads everything, so pipefail doesn't see FFmpeg's broken-pipe exit as a failure
ffmpeg -hide_banner -filters 2>/dev/null | grep drawtext >/dev/null || { echo "This FFmpeg has no drawtext filter"; exit 1; }

python3 -c "import piper" 2>/dev/null || pip install -q piper-tts || pip install -q --break-system-packages piper-tts
# Pillow draws the scene artwork (studio/art.py)
python3 -c "import PIL" 2>/dev/null || pip install -q pillow || pip install -q --break-system-packages pillow
# OpenCV moves realistic pictures (studio/animate.py)
python3 -c "import cv2" 2>/dev/null || pip install -q opencv-python-headless numpy || pip install -q --break-system-packages opencv-python-headless numpy || echo "OpenCV is missing: pictures will only zoom"

VOICE="$(node -e "console.log(require('./channel.json').piperVoice || 'en_US-libritts_r-medium')")"
mkdir -p studio/voices
if [ ! -s "studio/voices/$VOICE.onnx" ]; then
  # Voice names look like en_US-libritts_r-medium: language_REGION-name-quality
  LANG_REGION="${VOICE%%-*}"; REST="${VOICE#*-}"; NAME="${REST%-*}"; QUALITY="${REST##*-}"
  BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/${LANG_REGION%%_*}/$LANG_REGION/$NAME/$QUALITY/$VOICE"
  curl -fsSL -o "studio/voices/$VOICE.onnx" "$BASE.onnx"
  curl -fsSL -o "studio/voices/$VOICE.onnx.json" "$BASE.onnx.json"
fi

mkdir -p studio/fonts
if [ ! -s studio/fonts/ArchivoBlack-Regular.ttf ]; then
  curl -fsSL -o studio/fonts/ArchivoBlack-Regular.ttf \
    "https://github.com/google/fonts/raw/main/ofl/archivoblack/ArchivoBlack-Regular.ttf"
fi

python3 -c "import PIL" || { echo "Pillow is missing: scene art will fall back to plain backgrounds"; }
echo "cloud setup ok: $(ffmpeg -version | head -1)"
