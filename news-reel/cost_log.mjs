// One ledger line per paid ElevenLabs attempt, same schema as meshkani-pro/scripts/cost_ledger.py (RUNBOOK V3.4).
// Ledger: env COST_LEDGER (default work/cost_ledger.jsonl); content and run from env CONTENT_ID / RUN_ID.
import fs from 'node:fs'; import path from 'node:path';
const file = () => process.env.COST_LEDGER || 'work/cost_ledger.jsonl';
const attempts = {};
export function logVoice(r, {model, stage, text, key}) {
  const f = file(); const rid = r.headers.get('request-id') || null;
  const rows = fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').filter(Boolean).map(l => JSON.parse(l)) : [];
  if (rid && rows.some(x => x.provider === 'elevenlabs' && x.request_id === rid)) return;
  attempts[key] = (attempts[key] || 0) + 1;
  const cc = r.ok ? r.headers.get('character-cost') : null; const known = cc !== null && cc !== '' && Number.isFinite(+cc);
  const e = {ts_utc: new Date().toISOString().slice(0, 19) + 'Z', provider: 'elevenlabs', model, stage, run_id: process.env.RUN_ID || '',
    content_id: process.env.CONTENT_ID || 'shared', attempt: attempts[key], request_id: rid, usage: {unit: 'characters', qty: text.length},
    currency: known ? 'credits' : 'USD', amount: known ? +cc : null, cost_basis: known ? 'credits' : 'unknown',
    outcome: r.ok ? (attempts[key] > 1 ? 'retry' : 'ok') : 'error', note: r.ok ? '' : `HTTP ${r.status}`};
  fs.mkdirSync(path.dirname(f), {recursive: true}); fs.appendFileSync(f, JSON.stringify(e) + '\n');
}
