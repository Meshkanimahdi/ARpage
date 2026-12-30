// Stops speech generation for a text that has not passed both voice skills (RUNBOOK §4.V, voice_gate.py).
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
export function requireVoiceGate(dir, rows) {
  const sha = crypto.createHash('sha256').update(rows.map(([i, t]) => `${i}|${t}`).join('\n')).digest('hex').slice(0, 16);
  const f = path.join(dir, 'voice_gate.json'), g = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
  if (g.pass && g.text_sha === sha) return;
  console.error(`voice gate has not passed for this text (${sha}): load skill-elevenlabs-tts and persian-ai-dialogue-writing, rewrite the text, then run python3 news-reel/voice_gate.py --dir ${dir} check`);
  process.exit(7);
}
