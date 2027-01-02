"""Realistic pictures by our own code: a free, open picture model (FLUX.2 klein 4B, Apache 2.0) on the ordinary processor.

  python3 studio/paint.py setup                              download the program and models once (about 5 GB, checked)
  python3 studio/paint.py shot OUT.png "prompt" [REF.png]    make one 9:16 picture; REF keeps a character the same
  python3 studio/paint.py clip IN.png OUT.mp4 "what moves"     real movement with an open video model (about 10 GB, slow)
  python3 studio/paint.py depth IN.png OUT.png               how near each part is (white = near), used by animate.py

  python3 studio/paint.py missing                            names in series/shots.json that have no picture yet (JSON)
  python3 studio/paint.py make NAME                          make that picture and its depth map in series/shots/

GitHub runs this by itself (.github/workflows/pictures.yml) when series/shots.json changes. Linux only for `setup` and `shot` (made for GitHub's machines). Files go to STUDIO_MODELS or ~/.cache/viral-shorts-models.
"""
import hashlib, json, os, re, subprocess, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path(os.environ.get('STUDIO_MODELS') or Path.home() / '.cache' / 'viral-shorts-models')
ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / 'series' / 'shots'
MOST_AT_ONCE = 12
HF = 'https://huggingface.co/'
FILES = {
    'klein.gguf': (HF + 'leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q4_0.gguf',
                   'd1023499ef3f2f82ff7c50e6778495195c1b6cc34835741778868428111f9ff4'),
    'qwen.gguf': (HF + 'unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf',
                  'f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a'),
    'vae.safetensors': (HF + 'Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors',
                        '868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3'),
    'depth.onnx': (HF + 'onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx',
                   'afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c'),
    'sd.zip': ('https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1352-400a530/'
               'sd-master-400a530-bin-Linux-Ubuntu-24.04-x86_64.zip',
               'd4ea6a1a1e3d98ae55efb136ea62c1e86406547896766fc14dd75cc75e9393dd'),
}

# The video model (FastWan 2.2 5B, Apache 2.0): only downloaded when a clip is made.
CLIP_FILES = {
    'fastwan.gguf': (HF + 'Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF/resolve/main/FastWan2.2-TI2V-5B-q8_0.gguf',
                     'b62f50ff87c4dfa2910c6883d45015e05b709366581698b302e259e7f25c9208'),
    'umt5.gguf': (HF + 'city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf',
                  '17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40'),
    'wanvae.safetensors': (HF + 'Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors',
                           'e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156'),
}


def fetch(name):
    url, want = {**FILES, **CLIP_FILES}[name]
    path = HOME / name
    if path.exists():
        return path
    part, digest = path.with_suffix('.part'), hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as src, open(part, 'wb') as out:
        while chunk := src.read(1 << 20):
            out.write(chunk)
            digest.update(chunk)
    if digest.hexdigest() != want:
        part.unlink()
        raise SystemExit(f'{name}: the download does not match its checksum, not using it.')
    part.rename(path)
    return path


def setup(names=tuple(FILES)):
    HOME.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(fetch, names))
    if not program():
        with zipfile.ZipFile(HOME / 'sd.zip') as z:
            z.extractall(HOME / 'sd')
    exe = program()
    exe.chmod(0o755)
    return exe


def program():
    return next((HOME / 'sd').rglob('sd-cli'), None) if (HOME / 'sd').exists() else None


def shot(out, prompt, ref=None, width=720, height=1280, seed=7):
    exe = setup()
    cmd = [str(exe), '--diffusion-model', str(HOME / 'klein.gguf'), '--vae', str(HOME / 'vae.safetensors'),
           '--llm', str(HOME / 'qwen.gguf'), '-p', prompt, '--cfg-scale', '1.0', '--steps', '4',
           '-W', str(width), '-H', str(height), '--seed', str(seed), '-t', str(os.cpu_count() or 4),
           '--diffusion-fa', '-o', str(out)]
    if ref:
        cmd += ['-r', str(ref)]
    env = dict(os.environ, LD_LIBRARY_PATH=f"{exe.parent}:{os.environ.get('LD_LIBRARY_PATH', '')}")
    done = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if done.returncode or not Path(out).exists():
        raise SystemExit('Picture failed:\n' + '\n'.join((done.stdout + done.stderr).splitlines()[-15:]))


def clip(src, out, prompt, frames=49, width=480, height=832, seed=7):
    """Real movement: the picture becomes the first frame of a short video made by the open video model."""
    exe = setup(('sd.zip', *CLIP_FILES))
    raw = Path(out).with_suffix('.avi')
    cmd = [str(exe), '-M', 'vid_gen', '--diffusion-model', str(HOME / 'fastwan.gguf'), '--vae', str(HOME / 'wanvae.safetensors'),
           '--t5xxl', str(HOME / 'umt5.gguf'), '-i', str(src), '-p', prompt, '--sampling-method', 'lcm', '--steps', '3',
           '--cfg-scale', '1', '--sigmas', '1,0.757,0.522,0', '-W', str(width), '-H', str(height),
           '--video-frames', str(frames), '--fps', '24', '--vae-tiling', '--vae-tile-size', '256x256',
           '--flash-attn', 'off,diffusion=on', '-t', str(os.cpu_count() or 4), '-s', str(seed), '-o', str(raw)]
    env = dict(os.environ, LD_LIBRARY_PATH=f"{exe.parent}:{os.environ.get('LD_LIBRARY_PATH', '')}")
    subprocess.run(cmd, env=env, check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-an', '-c:v', 'libx264', '-crf', '14',
                    '-pix_fmt', 'yuv420p', str(out)], check=True)
    raw.unlink()


def depth(src, out):
    import numpy as np
    import onnxruntime as ort
    from PIL import Image
    HOME.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert('RGB')
    w, h = (round(s * 518 / min(img.size) / 14) * 14 for s in img.size)
    x = np.asarray(img.resize((w, h), Image.LANCZOS), np.float32) / 255
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    net = ort.InferenceSession(str(fetch('depth.onnx')), providers=['CPUExecutionProvider'])
    d = net.run(None, {net.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
    lo, hi = np.percentile(d, [1, 99])
    d = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1)
    Image.fromarray((d * 255).astype('uint8')).resize(img.size, Image.BICUBIC).save(out)


def wanted():
    spec = json.loads((ROOT / 'series' / 'shots.json').read_text(encoding='utf-8'))
    for s in spec['shots']:
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', s['name']) or s['name'].endswith('-depth'):
            raise SystemExit(f"Bad shot name: {s['name']!r}. Use small letters, numbers and hyphens.")
    return spec


def missing():
    names = [s['name'] for s in wanted()['shots'] if not (SHOTS / (s['name'] + '.jpg')).exists()]
    print(json.dumps(names[:MOST_AT_ONCE]))


def make(name):
    from PIL import Image
    spec = wanted()
    s = next((s for s in spec['shots'] if s['name'] == name), None)
    if not s:
        raise SystemExit(f'No shot called {name!r} in series/shots.json')
    SHOTS.mkdir(parents=True, exist_ok=True)
    raw = SHOTS / (name + '-raw.png')
    words = ' '.join(filter(None, [spec['kael'] if s.get('kael') else '', s['prompt'], spec['style']]))
    shot(raw, words, ROOT / 'series' / 'kael-ref.png' if s.get('kael') else None, seed=s.get('seed', 7))
    Image.open(raw).convert('RGB').save(SHOTS / (name + '.jpg'), quality=93)
    depth(raw, SHOTS / (name + '-depth.png'))
    small = Image.open(SHOTS / (name + '-depth.png'))
    small.resize((small.width // 2, small.height // 2)).save(SHOTS / (name + '-depth.png'), optimize=True)
    raw.unlink()


if __name__ == '__main__':
    start, (job, *args) = time.time(), sys.argv[1:] or ['']
    jobs = {'setup': setup, 'shot': shot, 'depth': depth, 'clip': clip, 'missing': missing, 'make': make}
    if job not in jobs:
        raise SystemExit(__doc__)
    jobs[job](*args)
    print(f'{job} done in {time.time() - start:.0f} s', file=sys.stderr)
