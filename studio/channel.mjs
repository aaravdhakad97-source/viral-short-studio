import { readFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const defaults = { voice: 'Microsoft Zira Desktop', piperVoice: 'en_US-libritts_r-medium', piperLengthScale: 1.35, voiceRate: 1, maxSeconds: 58, keepWorkFiles: false };

export async function loadChannel() {
  const saved = JSON.parse(await readFile(join(root, 'channel.json'), 'utf8'));
  return { ...defaults, ...saved };
}
