import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validatePlan, chunkWords, timeChunks, wrapLines, captionSize } from '../studio/plan.mjs';

const scene = (say, show = 'Big text') => ({ say, show });

test('a good plan passes and keeps its scenes', () => {
  const plan = validatePlan({ title: 'Stop Telling AI Your Secrets', scenes: [scene('One.'), scene('Two.'), scene('Three.')] });
  assert.equal(plan.scenes.length, 3);
  assert.equal(plan.paletteStart, 0);
});

test('plans that would break the Short are refused', () => {
  assert.throws(() => validatePlan({ title: '', scenes: [] }), /title/);
  assert.throws(() => validatePlan({ title: 'a<b>', scenes: [scene('x'), scene('y'), scene('z')] }), /title/);
  assert.throws(() => validatePlan({ title: 'ok', scenes: [scene('x'), scene('y')] }), /3 to 12 scenes/);
  assert.throws(() => validatePlan({ title: 'ok', scenes: [scene('x'), scene('y'), scene('z', 'x'.repeat(49))] }), /on-screen text/);
  const long = Array(60).fill('word').join(' ');
  assert.throws(() => validatePlan({ title: 'ok', scenes: [scene(long), scene(long), scene(long)] }), /170/);
});

test('captions stay short enough for the screen', () => {
  const chunks = chunkWords('Some companies have people review conversations to improve quality.');
  for (const c of chunks) assert.ok(c.split(' ').length <= 3);
  assert.ok(chunks.includes('people review') || chunks.every(c => c.length <= 24));
  for (const c of chunks) assert.ok(captionSize(c) * c.length * 0.56 <= 1000 || captionSize(c) === 48);
});

test('caption timing covers the whole narration in order', () => {
  const timed = timeChunks(['one two', 'three', 'four five six'], 3);
  assert.equal(timed[0].start, 0);
  for (let i = 1; i < timed.length; i++) assert.ok(Math.abs(timed[i].start - timed[i - 1].end) < 1e-9);
  assert.equal(timed.at(-1).end, 3.25);
});

test('headings wrap into at most 4 lines', () => {
  assert.deepEqual(wrapLines('STOP telling AI your secrets', 13), ['STOP telling', 'AI your', 'secrets']);
  assert.ok(wrapLines(Array(30).fill('word').join(' '), 10).length <= 4);
});

test('voiceStyle defaults to natural and only allows natural or cartoon', () => {
  const three = [scene('One.'), scene('Two.'), scene('Three.')];
  assert.equal(validatePlan({ title: 'ok', scenes: three }).voiceStyle, 'natural');
  assert.equal(validatePlan({ title: 'ok', scenes: three, voiceStyle: 'cartoon' }).voiceStyle, 'cartoon');
  assert.throws(() => validatePlan({ title: 'ok', scenes: three, voiceStyle: 'robot' }), /voiceStyle/);
});

test('music is optional and must be a plain track name', () => {
  const three = [scene('One.'), scene('Two.'), scene('Three.')];
  assert.equal(validatePlan({ title: 'ok', scenes: three }).music, null);
  assert.equal(validatePlan({ title: 'ok', scenes: three, music: 'aura-cold-steps' }).music, 'aura-cold-steps');
  assert.throws(() => validatePlan({ title: 'ok', scenes: three, music: '../secret' }), /music/);
});

test('look and scene art pass through; bad values are refused', () => {
  const p = validatePlan({ title: 'ok', look: 'kael', scenes: [{ show: 'A', say: 'One.', art: { set: 'court' } }, scene('Two.'), scene('Three.')] });
  assert.equal(p.look, 'kael');
  assert.deepEqual(p.scenes[0].art, { set: 'court' });
  assert.equal(validatePlan({ title: 'ok', scenes: [scene('One.'), scene('Two.'), scene('Three.')] }).look, 'tech');
  assert.throws(() => validatePlan({ title: 'ok', look: 'anime', scenes: [scene('One.'), scene('Two.'), scene('Three.')] }), /look/);
});

test('footage is a plain file name and passes through', () => {
  const rest = [scene('Two.'), scene('Three.')];
  assert.equal(validatePlan({ title: 'ok', scenes: [{ show: 'A', say: 'One.', footage: 'shot-1.mp4' }, ...rest] }).scenes[0].footage, 'shot-1.mp4');
  assert.throws(() => validatePlan({ title: 'ok', scenes: [{ show: 'A', say: 'One.', footage: '../x.mp4' }, ...rest] }), /footage/);
});

test('motion is checked and needs footage', () => {
  const rest = [scene('Two.'), scene('Three.')];
  const plan = (motion, footage = 'kael-ref.png') => ({ title: 'ok', scenes: [{ show: 'A', say: 'One.', footage, motion }, ...rest] });
  assert.deepEqual(validatePlan(plan({ move: 'push', weather: 'snow', crop: [0.5, 0.2, 0.5] })).scenes[0].motion.crop, [0.5, 0.2, 0.5]);
  assert.throws(() => validatePlan(plan({ move: 'spin' })), /move/);
  assert.throws(() => validatePlan(plan({ weather: 'frogs' })), /weather/);
  assert.throws(() => validatePlan(plan({ crop: [0.5, 2] })), /crop/);
  assert.throws(() => validatePlan(plan({ move: 'push' }, null)), /footage/);
});

test('film pacing: hold is checked, reveal passes through', () => {
  const rest = [scene('Two.'), scene('Three.')];
  const out = validatePlan({ title: 'ok', music: 'score', scenes: [{ show: 'A', say: 'One.', hold: 1.5, reveal: true }, ...rest] });
  assert.equal(out.scenes[0].hold, 1.5);
  assert.equal(out.scenes[0].reveal, true);
  assert.equal(out.music, 'score');
  assert.throws(() => validatePlan({ title: 'ok', scenes: [{ show: 'A', say: 'One.', hold: 9 }, ...rest] }), /hold/);
});

test('film subtitles keep phrases together and fit the screen', () => {
  const chunks = chunkWords('The champion drew his sword in front of the whole court, and smiled.', 7, 28);
  assert.equal(chunks.join(' '), 'The champion drew his sword in front of the whole court, and smiled.');
  assert.ok(chunks.length <= 4 && chunks.every(c => c.length <= 28));
});

test('cuts from longer footage are checked', () => {
  const rest = [scene('Two.'), scene('Three.')];
  const plan = (cut, extra = {}) => ({ title: 'ok', scenes: [{ show: 'A', say: 'One.', footage: 'fog-road.mp4', cut, ...extra }, ...rest] });
  assert.equal(validatePlan(plan({ from: 4, zoom: 1.4, x: 0.6, y: 0.4 }, { reveal: 2.5 })).scenes[0].reveal, 2.5);
  assert.throws(() => validatePlan(plan({ from: -1 })), /from/);
  assert.throws(() => validatePlan(plan({ zoom: 9 })), /zoom/);
  assert.throws(() => validatePlan(plan({ x: 2 })), /cut.x/);
  assert.throws(() => validatePlan(plan({ light: 5 })), /cut.light/);
  assert.throws(() => validatePlan({ title: 'ok', tone: 'pink', scenes: [scene('One.'), ...rest] }), /tone/);
});
