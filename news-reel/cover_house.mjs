// House reel cover (news-reel/cover_house.html), the Warren Buffett look (RUNBOOK §0000). Input: a JSON list
// [{id, bg, bg_kind, bg_source, l1, l2, chip?, credit?, fy?, tone? (dark | light), a (accent, six-digit hex chosen for this story), h? (1920 reel cover | 1350 carousel slide 1), out}]
//   bg_kind = photo (real photo: official, press, Wikimedia — credit it) | photoreal (a photoreal Seedream panel of a
//   real-looking person or scene). bg_source = the URL or the board panel it came from.
//   node news-reel/cover_house.mjs covers.json
// Writes each <out> and <out>.report.json; when <out> is …/cover.jpg also cover_report.json (what reel_gate.py reads).
// Exit 5 on any issue (two lines missing, too long, label, emoji, no photo source, no explicit accent, low accent contrast).
import { chromium } from 'playwright'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
import {chromePath} from './chrome.mjs';
const repo = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const mime = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.html': 'text/html', '.woff2': 'font/woff2', '.ttf': 'font/ttf'};
const srv = http.createServer((q, r) => { const f = path.join(repo, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, {'Content-Type': mime[path.extname(f)] || 'application/octet-stream'}); r.end(d); }); }).listen(0);
const V = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const b = await chromium.launch({executablePath: chromePath()}); const p = await b.newPage({viewport: {width: 1080, height: 1920}});
const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(x => x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + .05) / (y + .05); };
let failed = 0;
for (const v of V) {
  // bg: an http(s) URL, a file path (absolute or relative to the cwd) or a path from the repo root
  const abs = fs.existsSync(v.bg) ? path.resolve(v.bg) : path.join(repo, v.bg);
  const bg = v.bg.startsWith('http') ? v.bg : '/' + path.relative(repo, abs);
  if (!v.bg.startsWith('http') && (!fs.existsSync(abs) || path.relative(repo, abs).startsWith('..'))) { console.log(v.id, 'ISSUES: background file not found inside the repo:', v.bg); failed++; continue; }
  const H = v.h || 1920; await p.setViewportSize({width: 1080, height: H});
  const u = `http://127.0.0.1:${srv.address().port}/news-reel/cover_house.html?` + new URLSearchParams({bg, l1: v.l1 || '', l2: v.l2 || '', chip: v.chip || '', credit: v.credit || '', fy: String(v.fy ?? 35), a: v.a || '', h: String(H), tone: v.tone || 'dark'});
  await p.goto(u); await p.evaluate(() => window.ok); await p.waitForTimeout(200);
  await p.screenshot({path: v.out, type: 'jpeg', quality: 93});
  const rep = await p.evaluate(() => Object.assign({}, window.REPORT, {issues: window.ISSUES}));
  rep.bg_kind = v.bg_kind || ''; rep.bg_source = v.bg_source || '';
  if (!['photo', 'photoreal'].includes(rep.bg_kind) || !rep.bg_source) rep.issues.push('bg_kind (photo | photoreal) and bg_source are required');
  if (rep.bg_kind === 'photo' && !v.credit) rep.issues.push('a real photo needs its credit line (credit)');
  if (!/^#[0-9a-fA-F]{6}$/.test(v.a || '')) rep.issues.push('accent (a) must be an explicit six-digit hex chosen for this story (RUNBOOK V3.1): no default colour');
  else { rep.accent = v.a.toUpperCase(); rep.accent_contrast = Math.round(contrast(v.a, '#05070A') * 10) / 10; if (rep.accent_contrast < 4.5) rep.issues.push(`accent ${v.a} is too dark on the fade and under the chip text (contrast ${rep.accent_contrast} < 4.5)`); }
  rep.md5 = crypto.createHash('md5').update(fs.readFileSync(v.out)).digest('hex');
  fs.writeFileSync(v.out + '.report.json', JSON.stringify(rep, null, 1));
  if (path.basename(v.out) === 'cover.jpg') fs.writeFileSync(path.join(path.dirname(v.out), 'cover_report.json'), JSON.stringify(rep, null, 1));
  if (rep.issues.length) { failed++; console.log(v.id, 'ISSUES:', rep.issues.join('; ')); } else console.log(v.id, `ok ${rep.font_px}px y ${rep.top}–${rep.bottom}`);
}
await b.close(); srv.close(); process.exit(failed ? 5 : 0);
