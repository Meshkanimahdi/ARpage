// Shared with the cloud publisher. Input is a snapshot of named sheet rows.
export function metric(value) {
  const s = String(value ?? '').trim()
    .replace(/[۰-۹٠-٩]/g, d => String(d.charCodeAt(0) & 15))
    .replace(/^\d{1,2}-\d{1,2}:\s*/, '').replace(/[٬,]/g, '').replace('٫', '.');
  return /^\d+(?:\.\d+)?%?$/.test(s) ? Number(s.replace('%', '')) : null;
}

function median(values) {
  const a = values.filter(Number.isFinite).sort((a,b) => a-b);
  return a.length ? (a[(a.length-1)>>1] + a[a.length>>1])/2 : null;
}

export function contentReview({performance, reels=[], posts=[]}) {
  const catalog = new Map([...reels,...posts].filter(r => r['Content ID'])
    .map(r => [r['Content ID'], r['Reel Topic'] || r['Post Topic']]));
  const seen = new Set();
  const items = [];
  for (const r of performance) {
    const type = String(r.Type).toLowerCase();
    const id = r['Content ID'];
    if (type !== 'reel' && type !== 'carousel') continue;
    if (!(type === 'reel' ? /^REEL-\d+$/ : /^POST-\d+$/).test(id)) continue;
    const key = r['Media ID'] || id;
    if (seen.has(key)) continue;
    seen.add(key);
    const reach = metric(r.Reach), shares = metric(r.Shares), saves = metric(r.Saves);
    items.push({id,type,topic:r.Topic || catalog.get(id) || r.Hook || null,
      age:metric(r['Age (h)']),reach,shares,saves,retention:metric(r['Retention %']),
      sharesPerK:reach && shares != null ? 1000*shares/reach : null,
      savesPerK:reach && saves != null ? 1000*saves/reach : null});
  }
  const result = {};
  for (const type of ['reel','carousel']) {
    const sorted = items.filter(x=>x.type===type).sort((a,b)=>Number(b.id.split('-')[1])-Number(a.id.split('-')[1]));
    const mature = sorted.filter(x=>x.age>=24 && x.reach>0);
    const recent = mature.slice(0,10), prior = mature.slice(10,20);
    const latest = sorted.slice(0,10);
    const verifyShares = latest.length===10 && latest.every(x=>x.shares===0);
    const incomplete = latest.some(x=>x.shares==null || !x.reach || x.age==null);
    const rank = recent.filter(x=>x.sharesPerK!=null)
      .sort((a,b)=>b.sharesPerK-a.sharesPerK || b.savesPerK-a.savesPerK);
    const summary = rows => ({n:rows.length,medianReach:median(rows.map(x=>x.reach)),
      medianRetention:median(rows.map(x=>x.retention)),retentionSamples:rows.filter(x=>x.retention!=null).length,
      medianSharesPerK:median(rows.map(x=>x.sharesPerK)),medianSavesPerK:median(rows.map(x=>x.savesPerK))});
    result[type] = {recent:summary(recent),prior:summary(prior),verifyShares,incomplete,
      early:latest.filter(x=>x.age!=null && x.age<24).map(x=>x.id),
      missingTopics:recent.filter(x=>!x.topic).map(x=>x.id),
      benchmark:!verifyShares && !incomplete && rank.length===10 && rank[0].shares>0 ? rank[0] : null,
      reviewIds:latest.map(x=>x.id)};
  }
  return result;
}

import {readFileSync} from 'node:fs';
const read = file => JSON.parse(readFileSync(file,'utf8'));
const snapshot = read(process.argv[2]);
if (!snapshot.performance?.length) throw Error('Missing Performance rows');
const review = contentReview(snapshot);
const plan = process.argv[3] && read(process.argv[3]);
const errors = [];
if (plan) {
  const group = review[plan.type];
  if (!['reel','carousel'].includes(plan.type)) throw Error('Invalid type');
  const filled = key => typeof plan[key]==='string' && plan[key].trim().length>=8;
  for (const key of ['recipient','sendReason','payoff','evidence','variable','hypothesis'])
    if (!filled(key)) errors.push('Missing '+key);
  if (!/^https?:\/\/[^\s/]+\//.test(plan.evidence)) errors.push('Need a source page');
  if (!Array.isArray(plan.hooks) || new Set(plan.hooks.filter(x=>typeof x==='string' && x.trim()).map(x=>x.trim())).size<3 ||
      !plan.hooks.includes(plan.chosen)) errors.push('Choose one of at least three different hooks');
  if (!['retention','savesPerK','sharesPerK','reach'].includes(plan.kpi) ||
      (plan.type==='carousel' && plan.kpi==='retention')) errors.push('Invalid KPI');
  if ((group.verifyShares || group.incomplete) && plan.kpi==='sharesPerK') errors.push('Unverified share signal');
  if (plan.modelId && plan.modelId!==group.benchmark?.id) errors.push('Unsupported performance reference');
  if (plan.sequelOf && (!filled('newFact') || !filled('previousFact') ||
      plan.newFact.trim()===plan.previousFact.trim())) errors.push('No distinct update');
}
console.log(JSON.stringify({review,errors},null,2));
if (errors.length) process.exitCode=3;
