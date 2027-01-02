// Video Maker: turns episodes/<id>/plan.json into a vertical YouTube Short.
//   node studio/render.mjs <episode-id>
// Output in episodes/<id>/: short.mp4, thumbnail.jpg, render.json
import { readFile, writeFile, mkdir, rm, rename } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { loadChannel } from './channel.mjs';
import { validatePlan, chunkWords, wrapLines, timeChunks, captionSize } from './plan.mjs';

const run = promisify(execFile);
const root = dirname(dirname(fileURLToPath(import.meta.url)));
const W = 1080, H = 1920, FPS = 30;
const FILM_BAR = 120; // black bars of a film frame, above and below
const PALETTES = [
  ['0x0f2027', '0x2c5364'], ['0x8E2DE2', '0x4A00E0'], ['0xf12711', '0xf5af19'], ['0x11998e', '0x38ef7d'],
  ['0xfc466b', '0x3f5efb'], ['0x232526', '0x414345'], ['0xee0979', '0xff6a00'], ['0x1e3c72', '0x2a5298']
];
const ACCENT = '0xFFE14D';
// Fonts are given relative to each scene's work folder, so no drive colon needs escaping.
// Segoe UI Black where Windows has it; elsewhere the open-licence Archivo Black that cloud-setup.sh fetches.
const FONT_FILE = ['seguibl.ttf', 'ArchivoBlack-Regular.ttf'].find(f => existsSync(join(root, 'studio', 'fonts', f)));
const FONT = '../../../../studio/fonts/' + FONT_FILE;

function tool(name) {
  const env = process.env[name.toUpperCase() + '_BIN'];
  if (env) return env;
  const winget = 'C:/Users/' + (process.env.USERNAME || '') + '/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-essentials_build/bin/' + name + '.exe';
  return existsSync(winget) ? winget : name;
}
const ffmpeg = tool('ffmpeg'), ffprobe = tool('ffprobe');

// FFmpeg 7 and later read a filter file with -/filter_complex; older ones (Ubuntu's 6.1) need -filter_complex_script.
let filterFileFlag;
async function filterFileOption() {
  if (!filterFileFlag) {
    const { stdout } = await run(ffmpeg, ['-version']);
    const major = Number((stdout.match(/ffmpeg version n?(\d+)/) || [])[1]);
    filterFileFlag = major >= 7 ? '-/filter_complex' : '-filter_complex_script';
  }
  return filterFileFlag;
}

async function duration(file) {
  const { stdout } = await run(ffprobe, ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]);
  return Number(stdout.trim());
}

// Windows: the built-in voice (voice.ps1). Linux and Mac: Piper, a free open-source voice (voice_piper.py),
// with the speaker of the plan's voice style. A style with pitch above 1 is a cartoon voice: higher, a bit quicker.
async function speakAll(pairs, jobsFile, channel, style) {
  await writeFile(jobsFile, pairs.map(([text, wav]) => text + '\t' + wav).join('\n'));
  if (process.platform === 'win32' && process.env.STUDIO_VOICE_ENGINE !== 'piper') {
    await run('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', join(root, 'studio', 'voice.ps1')], {
      env: { ...process.env, STUDIO_JOBS: jobsFile, STUDIO_VOICE: channel.voice, STUDIO_VOICE_RATE: String(channel.voiceRate) },
      timeout: 300000
    });
  } else {
    const model = process.env.PIPER_MODEL || join(root, 'studio', 'voices', channel.piperVoice + '.onnx');
    await run(process.env.PYTHON || 'python3', [join(root, 'studio', 'voice_piper.py'), model, jobsFile, String(channel.piperLengthScale), String(style.speaker || '')], { timeout: 300000 });
  }
  if (style.pitch && style.pitch !== 1) {
    for (const [, wav] of pairs) {
      const { stdout } = await run(ffprobe, ['-v', 'error', '-show_entries', 'stream=sample_rate', '-of', 'csv=p=0', wav]);
      const rate = Number(stdout.trim()) || 22050;
      const tempo = (style.speed || 1) / style.pitch;
      const shifted = wav.replace(/\.wav$/, '-pitched.wav');
      await run(ffmpeg, ['-v', 'error', '-y', '-i', wav, '-af', `asetrate=${Math.round(rate * style.pitch)},aresample=${rate},atempo=${tempo.toFixed(4)}`, shifted]);
      await rename(shifted, wav);
    }
  }
}

// Background: drawn scene art (studio/art.py, dark edges already drawn in) with a slow camera push, floating particles and grain.
// Without art (Pillow missing) it falls back to the moving gradient.
function sceneFilter({ index, heading, chunks, total, offset, length, art, look, footage, reveal, tone, last: final }) {
  const film = look === 'kael' && Boolean(footage); // Kael's realistic scenes look like a film, not a comic
  const frames = Math.ceil(length * FPS) + 2;
  const parts = [];
  if (footage) {
    // Real footage (a clip or a photo made for this scene): fill the frame, keep it clean, gentle slow motion.
    const fill = (w, h) => `scale=${w}:${h}:force_original_aspect_ratio=increase:flags=lanczos,crop=${w}:${h}`;
    const c = footage.cut || {}, z = c.zoom ?? 1;
    const framing = z > 1 ? `${fill(W, H)},crop=w=iw/${z}:h=ih/${z}:x=(iw-ow)*${c.x ?? 0.5}:y=(ih-oh)*${c.y ?? 0.5},scale=${W}:${H}:flags=lanczos,` : `${fill(W, H)},`;
    parts.push(footage.video
      ? `[0]setpts=${footage.slow.toFixed(4)}*(PTS-STARTPTS),${footage.slow > 1.05 ? 'framerate' : 'fps'}=fps=${FPS},${framing}setsar=1,tpad=stop_mode=clone:stop_duration=${length.toFixed(3)},format=yuv420p[cam]`
      : `[0]${fill(1620, 2880)},zoompan=z='min(1.0+0.0009*on,1.3)':x='iw/2-(iw/zoom/2)':y='ih*0.36-(ih/zoom*0.36)':d=${frames}:s=${W}x${H}:fps=${FPS},format=yuv420p[cam]`);
    parts.push(art && !footage.animated && !film ? `[cam][3]overlay=x=0:y='-mod(t*55,${H})':shortest=1:format=yuv420,noise=alls=4:allf=t[bg0]` : `[cam]null[bg0]`);
    if (film) {
      // On the reveal the music drops: the camera jolts and a short flash goes with it.
      const at = typeof reveal === 'number' ? reveal : 0, since = `max(0,t-${at})`;
      const jolt = reveal !== false ? `scale=${W + 80}:-2,crop=${W}:${H}:x='40+34*exp(-5*${since})*sin(${since}*61)':y='(ih-oh)/2+40*exp(-5*${since})*sin(${since}*47)',` : '';
      const light = footage.cut?.light ?? 1;
      const grade = tone === 'night' ? `hue=s=0.22,eq=contrast=1.16:brightness=-0.02:gamma=${light},colorbalance=bs=0.03:bm=0.015` : `eq=contrast=1.07:saturation=0.95:gamma=${light},colorbalance=rs=-0.01:bs=0.025:rh=0.05:bh=-0.04`;
      parts.push(`[bg0]${jolt}${grade}${footage.animated ? '' : ',vignette=PI/5'},drawbox=x=0:y=0:w=iw:h=${FILM_BAR}:color=black:t=fill,drawbox=x=0:y=ih-${FILM_BAR}:w=iw:h=${FILM_BAR}:color=black:t=fill[bg]`);
    } else {
      parts.push(`[bg0][1]overlay=x='-W+W*(${offset.toFixed(3)}+t)/${total.toFixed(3)}':y=${H - 12}:eval=frame[bg]`);
    }
  } else if (art) {
    const zoom = index % 2 ? `max(1.0,1.16-0.0007*on)` : `min(1.0+0.0008*on,1.3)`;
    const drift = index % 2 ? `+sin(on/45)*18` : '';
    parts.push(`[0]zoompan=z='${zoom}':x='iw/2-(iw/zoom/2)${drift}':y='ih/2-(ih/zoom/2)':d=${frames}:s=${W}x${H}:fps=${FPS},format=yuv420p[cam]`);
    parts.push(`[cam][3]overlay=x=0:y='-mod(t*${look === 'kael' ? 55 : 80},${H})':shortest=1:format=yuv420,noise=alls=7:allf=t[bg0]`);
    parts.push(`[bg0][1]overlay=x='-W+W*(${offset.toFixed(3)}+t)/${total.toFixed(3)}':y=${H - 36}:eval=frame[bg]`);
  } else {
    parts.push(`[0][1]overlay=x='-W+W*(${offset.toFixed(3)}+t)/${total.toFixed(3)}':y=${H - 36}:eval=frame[bg]`);
  }
  const fade = start => `alpha='min(1,max(0,(t-${start.toFixed(2)})*6))'`;
  const slide = (y, start) => `y='${y}+36*(1-min(1,max(0,(t-${start.toFixed(2)})*6)))'`;
  let last = 'bg';
  // Footage speaks for itself: no headline over it, only the captions, lower down so faces stay clear.
  const lines = footage ? [] : wrapLines(heading, look === 'kael' ? 18 : index === 0 ? 13 : 16);
  const size = index === 0 ? (look === 'kael' ? 112 : 124) : 104;
  const headColor = look === 'kael' ? '0xF3E6C8' : 'white';
  lines.forEach((_, i) => {
    const next = 'h' + i;
    parts.push(`[${last}]drawtext=fontfile=${FONT}:textfile=head-${i}.txt:expansion=none:fontsize=${size}:fontcolor=${headColor}:borderw=10:bordercolor=black@0.85:shadowcolor=black@0.6:shadowx=0:shadowy=8:x=(w-text_w)/2:${slide(300 + i * (size + 24), i * 0.08)}:${fade(i * 0.08)}[${next}]`);
    last = next;
  });
  chunks.forEach((chunk, i) => {
    const next = 'c' + i;
    if (film) {
      parts.push(`[${last}]drawtext=fontfile=${FONT}:textfile=cap-${i}.txt:expansion=none:fontsize=${Math.min(62, captionSize(chunk.text))}:fontcolor=0xF4EFE4:borderw=3:bordercolor=black@0.8:shadowcolor=black@0.8:shadowx=0:shadowy=4:x=(w-text_w)/2:y=1440:enable='between(t,${chunk.start.toFixed(2)},${chunk.end.toFixed(2)})':${fade(chunk.start)}[${next}]`);
      last = next;
      return;
    }
    const color = i % 2 ? ACCENT : 'white';
    parts.push(`[${last}]drawtext=fontfile=${FONT}:textfile=cap-${i}.txt:expansion=none:fontsize=${captionSize(chunk.text)}:fontcolor=${color}:borderw=10:bordercolor=black:shadowcolor=black@0.7:shadowx=0:shadowy=6:x=(w-text_w)/2:${slide(footage ? 1420 : 1300, chunk.start)}:enable='between(t,${chunk.start.toFixed(2)},${chunk.end.toFixed(2)})':${fade(chunk.start)}[${next}]`);
    last = next;
  });
  const open = film ? (reveal === true ? 'fade=t=in:st=0:d=0.22:color=white,' : typeof reveal === 'number' ? `fade=t=in:st=${reveal}:d=0.25:color=white:enable='gte(t,${reveal})',` : index === 0 ? 'fade=t=in:st=0:d=0.4,' : '')
    : `fade=t=in:st=0:d=${index === 0 ? 0.35 : 0.18}${index === 0 && look === 'kael' ? ':color=white' : ''},`;
  const close = film && final ? `fade=t=out:st=${Math.max(0, length - 0.8).toFixed(2)}:d=0.8,` : '';
  parts.push(`[${last}]${open}${close}format=yuv420p[v]`);
  parts.push(`[2]apad=whole_dur=${length.toFixed(3)}[a]`);
  return parts.join(';\n');
}

// Draw every scene's artwork in one go. Returns false (and the gradient look is used) if Pillow is missing.
async function drawArt(plan, work) {
  const spec = { look: plan.look, palette: plan.paletteStart, font: join(root, 'studio', 'fonts', FONT_FILE),
    scenes: plan.scenes.map(s => ({ show: s.show, say: s.say, art: s.art || null, skip: Boolean(s.footage) })) };
  await writeFile(join(work, 'art-spec.json'), JSON.stringify(spec));
  try {
    await run(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
      [join(root, 'studio', 'art.py'), join(work, 'art-spec.json'), join(work, 'art')], { timeout: 600000 });
    return true;
  } catch (e) {
    console.error('Scene art failed, using plain backgrounds: ' + (e.stderr || e.message).toString().trim().split('\n').pop());
    return false;
  }
}

// Bring a realistic picture to life with our own code: depth, camera, wind, mist and weather. Null if Python or OpenCV is missing.
async function animate(still, motion, length, work, i) {
  const moving = join(work, `moving-${i}.mp4`);
  const depth = still.replace(/\.\w+$/, '-depth.png');
  try {
    await run(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
      [join(root, 'studio', 'animate.py'), still, moving, length.toFixed(3), JSON.stringify({ seed: i + 1, ...motion }), ...(existsSync(depth) ? [depth] : [])],
      { timeout: 600000, env: { ...process.env, FFMPEG: ffmpeg } });
    return moving;
  } catch (e) {
    console.error(`Scene ${i + 1}: animation failed, using a slow zoom: ` + (e.stderr || e.message).toString().trim().split('\n').pop());
    return null;
  }
}

// The voice plus a short gap; "hold" adds seconds without words, so a strong shot can breathe like in a film.
const sceneLength = scene => scene.voice + 0.25 + (scene.hold || 0);

// A scene's own clip or photo: a plain file name in the episode folder, or in series/ for reusable character pictures.
async function findFootage(scene, dir, length) {
  if (!scene.footage) return null;
  const file = [join(dir, scene.footage), join(root, 'series', 'shots', scene.footage), join(root, 'series', scene.footage), join(root, 'footage', scene.footage)].find(f => existsSync(f));
  if (!file) throw new Error(`Scene footage not found: ${scene.footage}`);
  const video = /\.(mp4|webm|mov)$/i.test(file);
  const from = scene.cut?.from ?? 0;
  const left = video ? await duration(file) - from : 0;
  if (video && left < 0.5) throw new Error(`Scene footage ${scene.footage}: cut.from ${from} is past its end.`);
  return { file, video, cut: scene.cut, slow: video ? Math.min(1.6, Math.max(1, length / left)) : 1 };
}

async function pool(jobs, size) {
  let next = 0;
  const worker = async () => { while (next < jobs.length) await jobs[next++](); };
  await Promise.all(Array.from({ length: Math.min(size, jobs.length) }, worker));
}

export async function render(id) {
  if (!FONT_FILE) throw new Error('No font in studio/fonts. On Linux run: bash studio/cloud-setup.sh');
  const channel = await loadChannel();
  const dir = join(root, 'episodes', id);
  const plan = validatePlan(JSON.parse(await readFile(join(dir, 'plan.json'), 'utf8')));
  const work = join(dir, 'work');
  await rm(work, { recursive: true, force: true });
  await mkdir(work, { recursive: true });

  // Narration first: scene lengths come from the voice.
  const pairs = [];
  for (const [i, scene] of plan.scenes.entries()) {
    const text = join(work, `say-${i}.txt`), wav = join(work, `say-${i}.wav`);
    await writeFile(text, scene.say);
    pairs.push([text, wav]);
  }
  const style = channel.voiceStyles[plan.voiceStyle] || channel.voiceStyles.natural || {};
  await speakAll(pairs, join(work, 'voice-jobs.txt'), channel, style);
  const scenes = [];
  for (const [i, scene] of plan.scenes.entries()) scenes.push({ ...scene, wav: pairs[i][1], voice: await duration(pairs[i][1]) });
  const total = scenes.reduce((sum, s) => sum + sceneLength(s), 0);
  if (total > channel.maxSeconds) throw new Error(`The narration runs ${total.toFixed(1)} s; the limit is ${channel.maxSeconds} s. Shorten the script.`);

  const art = await drawArt(plan, work);
  const jobsAtOnce = Number(process.env.STUDIO_JOBS_AT_ONCE) || 3;
  const shots = [];
  await pool(scenes.map((scene, i) => async () => {
    const shot = await findFootage(scene, dir, sceneLength(scene));
    const moving = shot && !shot.video ? await animate(shot.file, scene.motion || {}, sceneLength(scene), work, i) : null;
    shots[i] = moving ? { file: moving, video: true, slow: 1, animated: true } : shot;
  }), jobsAtOnce);
  const marked = scenes.findIndex(s => s.reveal !== undefined);
  const revealAt = marked >= 0 ? marked : scenes.length - 2;
  const starts = [];
  let offset = 0;
  const clips = [], jobs = [];
  for (const [i, scene] of scenes.entries()) {
    const length = sceneLength(scene);
    starts.push(offset);
    const sceneDir = join(work, 'scene-' + i);
    await mkdir(sceneDir, { recursive: true });
    const lines = wrapLines(scene.show, plan.look === 'kael' ? 18 : i === 0 ? 13 : 16);
    for (const [k, line] of lines.entries()) await writeFile(join(sceneDir, `head-${k}.txt`), line);
    const chunks = timeChunks(plan.look === 'kael' && shots[i] ? chunkWords(scene.say, 7, 28) : chunkWords(scene.say), scene.voice);
    for (const [k, chunk] of chunks.entries()) await writeFile(join(sceneDir, `cap-${k}.txt`), chunk.text);
    const footage = shots[i];
    await writeFile(join(sceneDir, 'filter.txt'), sceneFilter({ index: i, heading: scene.show, chunks, total, offset, length, art, look: plan.look, footage, reveal: i === revealAt ? scene.reveal ?? true : false, tone: plan.tone, last: i === scenes.length - 1 }));
    const [c0, c1] = PALETTES[(plan.paletteStart + i) % PALETTES.length];
    const clip = join(work, `scene-${i}.mp4`);
    const background = footage ? [...(footage.video && footage.cut?.from ? ['-ss', String(footage.cut.from)] : []), '-i', footage.file] : art
      ? ['-i', join(work, 'art', `scene-${i}.png`)]
      : ['-f', 'lavfi', '-i', `gradients=s=${W}x${H}:c0=${c0}:c1=${c1}:speed=0.015:r=${FPS}:d=${length.toFixed(3)}`];
    const particles = art ? ['-loop', '1', '-t', length.toFixed(3), '-i', join(work, 'art', 'particles.png')] : [];
    jobs.push(async () => run(ffmpeg, ['-v', 'error', '-y', ...background,
      '-f', 'lavfi', '-i', `color=c=${ACCENT}:s=${W}x36:r=${FPS}:d=${length.toFixed(3)}`,
      '-i', scene.wav, ...particles,
      await filterFileOption(), 'filter.txt', '-map', '[v]', '-map', '[a]', '-t', length.toFixed(3),
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-maxrate', '10M', '-bufsize', '20M', '-r', String(FPS),
      '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-ac', '2', clip], { cwd: sceneDir, timeout: 600000 }));
    clips.push(clip);
    offset += length;
  }
  await pool(jobs, jobsAtOnce);

  await writeFile(join(work, 'clips.txt'), clips.map(c => `file '${c.replace(/\\/g, '/')}'`).join('\n'));
  const out = join(dir, 'short.mp4');
  // "score" writes this Short its own film music, with the drop exactly on the reveal (studio/compose.py).
  const scored = plan.music === 'score';
  const score = join(work, 'score.wav');
  if (scored) {
    const seed = [...id].reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 9973, 7);
    await run(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
      [join(root, 'studio', 'compose.py'), score, offset.toFixed(3), (starts[revealAt] + (Number(scenes[revealAt].reveal) > 0 && scenes[revealAt].reveal !== true ? scenes[revealAt].reveal : 0)).toFixed(3), String(seed), starts.slice(1).map(s => s.toFixed(3)).join(',')], { timeout: 300000 });
  }
  const music = scored ? score : plan.music ? join(root, 'studio', 'music', plan.music + '.mp3') : null;
  if (music && !existsSync(music)) throw new Error(`No music track studio/music/${plan.music}.mp3. Run: bash studio/make-music.sh`);
  const joined = music ? join(work, 'joined.mp4') : out;
  await run(ffmpeg, ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', join(work, 'clips.txt'), '-c', 'copy', '-movflags', '+faststart', joined]);
  if (music) {
    // Our own music under the voice: quieter while the narrator speaks, fading out at the end.
    const end = offset;
    const mix = [
      '[0:a]asplit=2[voice][key]',
      `[1:a]volume=${(scored ? channel.scoreVolume ?? 0.85 : channel.musicVolume ?? 0.45).toFixed(2)},atrim=0:${end.toFixed(3)},afade=t=out:st=${Math.max(0, end - 1.5).toFixed(3)}:d=1.5[bed]`,
      '[bed][key]sidechaincompress=threshold=' + (scored ? '0.06:ratio=3' : '0.04:ratio=5') + ':attack=15:release=350[ducked]',
      '[voice][ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:level=0[a]'
    ].join(';');
    await run(ffmpeg, ['-v', 'error', '-y', '-i', joined, '-stream_loop', '-1', '-i', music,
      '-filter_complex', mix, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100',
      '-shortest', '-movflags', '+faststart', out], { timeout: 300000 });
  }
  await run(ffmpeg, ['-v', 'error', '-y', '-ss', '0.8', '-i', out, '-frames:v', '1', '-q:v', '3', join(dir, 'thumbnail.jpg')]);
  const report = { id, look: plan.look, art, seconds: Number((await duration(out)).toFixed(2)), scenes: scenes.length, width: W, height: H, renderedAt: new Date().toISOString() };
  await writeFile(join(dir, 'render.json'), JSON.stringify(report, null, 2));
  if (!channel.keepWorkFiles) await rm(work, { recursive: true, force: true });
  return report;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const id = process.argv[2];
  if (!id) { console.error('Usage: node studio/render.mjs <episode-id>'); process.exit(1); }
  render(id).then(r => console.log(JSON.stringify(r)), e => { console.error('Render failed: ' + e.message); process.exit(1); });
}
