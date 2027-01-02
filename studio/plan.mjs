// Rules every episode plan must meet before the Video Maker renders it.
export function validatePlan(plan) {
  const fail = message => { throw new Error('plan.json: ' + message); };
  if (!plan || typeof plan !== 'object') fail('not an object.');
  const title = String(plan.title || '').trim();
  if (!title || [...title].length > 100 || /[<>]/.test(title)) fail('title must be 1 to 100 characters with no < or >.');
  if (!Array.isArray(plan.scenes) || plan.scenes.length < 3 || plan.scenes.length > 12) fail('needs 3 to 12 scenes.');
  const scenes = plan.scenes.map((s, i) => {
    const say = String(s?.say || '').replace(/\s+/g, ' ').trim();
    const show = String(s?.show || '').replace(/\s+/g, ' ').trim();
    if (!say) fail(`scene ${i + 1} has nothing to say.`);
    if (!show || show.length > 48) fail(`scene ${i + 1} needs on-screen text of 1 to 48 characters.`);
    const footage = s?.footage ?? null;
    if (footage !== null && !/^[\w-]+\.(mp4|webm|mov|png|jpe?g|webp)$/i.test(String(footage))) fail(`scene ${i + 1}: footage must be a plain file name, like "shot-1.mp4".`);
    const motion = s?.motion ?? null;
    if (motion !== null) {
      if (!footage || typeof motion !== 'object' || Array.isArray(motion)) fail(`scene ${i + 1}: motion needs footage and must be an object.`);
      if (motion.move && !['push', 'pull', 'left', 'right', 'rise'].includes(motion.move)) fail(`scene ${i + 1}: unknown move.`);
      if (motion.weather && !['snow', 'embers', 'rain', 'dust', 'none'].includes(motion.weather)) fail(`scene ${i + 1}: unknown weather.`);
      if (motion.crop && !(Array.isArray(motion.crop) && motion.crop.length === 3 && motion.crop.every(n => n >= 0 && n <= 1))) fail(`scene ${i + 1}: crop is three numbers from 0 to 1.`);
    }
    const cut = s?.cut ?? null;
    if (cut !== null) {
      if (!footage || typeof cut !== 'object' || Array.isArray(cut)) fail(`scene ${i + 1}: cut needs footage and must be an object.`);
      if (!Number.isFinite(cut.from ?? 0) || (cut.from ?? 0) < 0) fail(`scene ${i + 1}: cut.from is a start time in seconds.`);
      if (!((cut.zoom ?? 1) >= 1 && (cut.zoom ?? 1) <= 2.5)) fail(`scene ${i + 1}: cut.zoom is 1 to 2.5.`);
      if (!((cut.light ?? 1) >= 0.7 && (cut.light ?? 1) <= 2)) fail(`scene ${i + 1}: cut.light is 0.7 to 2 (1 = as filmed).`);
      if (![cut.x ?? 0.5, cut.y ?? 0.5].every(n => n >= 0 && n <= 1)) fail(`scene ${i + 1}: cut.x and cut.y are 0 to 1.`);
    }
    const reveal = s?.reveal ?? false;
    if (typeof reveal !== 'boolean' && !(Number.isFinite(reveal) && reveal >= 0 && reveal <= 10)) fail(`scene ${i + 1}: reveal is true, or the second in the scene when the music drops.`);
    const hold = s?.hold ?? 0;
    if (typeof hold !== 'number' || !(hold >= 0 && hold <= 4)) fail(`scene ${i + 1}: hold is 0 to 4 seconds.`);
    return { say, show, ...(hold ? { hold } : {}), ...(reveal !== false ? { reveal } : {}), ...(cut ? { cut } : {}), ...(motion ? { motion } : {}), ...(s?.art ? { art: s.art } : {}), ...(footage ? { footage } : {}) };
  });
  const words = scenes.reduce((n, s) => n + s.say.split(' ').length, 0);
  if (words > 170) fail(`the narration has ${words} words; keep it under 170 so the Short stays under a minute.`);
  const music = plan.music ?? null;
  if (music !== null && !/^[a-z0-9-]+$/.test(String(music))) fail('music must be a track name from studio/music, like "aura-cold-steps", or "score" for its own film music, or left out.');
  const look = plan.look ?? 'tech';
  if (!['film', 'night'].includes(plan.tone ?? 'film')) fail('tone must be "film" or "night" (almost black and white).');
  if (!['tech', 'kael'].includes(look)) fail('look must be "tech" or "kael".');
  for (const s of scenes) if (s.art != null && (typeof s.art !== 'object' || Array.isArray(s.art))) fail('a scene\'s art must be an object, like {"icon": "phone"}.');
  const voiceStyle = plan.voiceStyle ?? 'natural';
  if (!['natural', 'cartoon', 'aura'].includes(voiceStyle)) fail('voiceStyle must be "natural", "cartoon" or "aura".');
  return { ...plan, title, scenes, look, voiceStyle, music, paletteStart: Number.isInteger(plan.paletteStart) ? plan.paletteStart : 0 };
}

// Caption chunks of up to 3 words or about 14 letters, breaking after punctuation.
// Pop captions are 2 or 3 words; film subtitles (words 7, letters 28) show whole phrases.
export function chunkWords(text, words = 3, letters = 14) {
  const chunks = [];
  let current = [];
  for (const word of text.split(' ')) {
    if (letters > 14 && current.length && [...current, word].join(' ').length > letters) { chunks.push(current.join(' ')); current = []; }
    current.push(word);
    if (current.length === words || current.join(' ').length >= letters || /[.,!?;:]$/.test(word)) { chunks.push(current.join(' ')); current = []; }
  }
  if (current.length) chunks.push(current.join(' '));
  return chunks;
}

// Spreads chunks over the spoken length, weighted by how long each one is to say.
export function timeChunks(chunks, seconds) {
  const weights = chunks.map(c => c.length + 3);
  const sum = weights.reduce((a, b) => a + b, 0);
  let t = 0;
  return chunks.map((text, i) => {
    const start = t;
    t += seconds * weights[i] / sum;
    return { text, start, end: i === chunks.length - 1 ? seconds + 0.25 : t };
  });
}

export function wrapLines(text, width) {
  const lines = [];
  let line = '';
  for (const word of text.split(' ')) {
    if (line && (line + ' ' + word).length > width) { lines.push(line); line = word; }
    else line = line ? line + ' ' + word : word;
  }
  if (line) lines.push(line);
  return lines.slice(0, 4);
}

// Font size that keeps one caption line inside a 1080 px wide frame (about 0.56 em per letter in Segoe UI Black).
export function captionSize(text, max = 92) {
  return Math.max(48, Math.min(max, Math.floor(980 / (Math.max(1, text.length) * 0.56))));
}
