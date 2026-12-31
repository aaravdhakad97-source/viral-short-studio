import { readFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const defaults = { voice: 'Microsoft Zira Desktop', piperVoice: 'en_US-libritts_r-medium', piperLengthScale: 1.35, voiceRate: 1,
  // Piper speakers for each plan voiceStyle. cartoon = higher and quicker; aura = deep, slow storyteller.
  voiceStyles: { natural: { speaker: '3922', pitch: 1 }, cartoon: { speaker: '6099', pitch: 1.3, speed: 1.08 },
    aura: { speaker: '1811', pitch: 0.92, speed: 0.94 } }, maxSeconds: 58, keepWorkFiles: false };

export async function loadChannel() {
  const saved = JSON.parse(await readFile(join(root, 'channel.json'), 'utf8'));
  return { ...defaults, ...saved };
}
