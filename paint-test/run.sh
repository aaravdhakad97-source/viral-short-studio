#!/usr/bin/env bash
# One-off speed and quality test of studio/paint.py. Publishes nothing.
cd "$(dirname "$0")/.."; L=paint-test/log.txt
{ echo "cores $(nproc)"; free -g | sed -n 2p; df -h ~ | tail -1; lsb_release -ds 2>/dev/null; grep -m1 'model name' /proc/cpuinfo
pip install -q numpy pillow onnxruntime 2>/dev/null || pip install -q --break-system-packages numpy pillow onnxruntime
K="The same man with messy dark hair, a dark red knitted scarf covering his mouth and nose, a long dark wool coat and a sword on his back."
python3 studio/paint.py setup
python3 studio/paint.py depth series/kael-ref.png paint-test/ref-depth.png
python3 studio/paint.py shot paint-test/a.png "$K Photorealistic cinematic film still, close-up of his calm grey eyes at night, cold blue moonlight, falling snow, 85mm lens, shallow depth of field, natural skin texture, film grain." series/kael-ref.png
python3 studio/paint.py depth paint-test/a.png paint-test/a-depth.png
python3 studio/paint.py shot paint-test/b.png "$K Photorealistic cinematic film still, wide shot from behind, he walks alone into a misty ruined stone courtyard at dawn, low golden sun through the fog, 35mm film." series/kael-ref.png
python3 studio/paint.py depth paint-test/b.png paint-test/b-depth.png
echo ALL DONE; } > $L 2>&1
