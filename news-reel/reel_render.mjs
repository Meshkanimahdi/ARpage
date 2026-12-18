// Render the daily reel template (reel.html) for one work dir with Chromium + ffmpeg.
//   node news-reel/reel_render.mjs --dir=work/reel-2026-10-20 --mode=check   stills of every scene + contact sheet (out/sheet.jpg)
//   node news-reel/reel_render.mjs --dir=work/reel-2026-10-20 --mode=stills --t=6,12.5
//   node news-reel/reel_render.mjs --dir=work/reel-2026-10-20 --mode=video   -> <dir>/out/news.mp4 (30 fps, START..DURATION)
import { chromium } from 'playwright';
import { spawn, execFileSync } from 'node:child_process';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';

const repo = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const args = Object.fromEntries(process.argv.slice(2).map(a => a.replace(/^--/, '').split('=')));
const dir = path.resolve(args.dir), rel = '/' + path.relative(repo, dir) + '/', out = path.join(dir, 'out');
fs.mkdirSync(out, {recursive: true});
const mime = {'.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.woff': 'font/woff', '.woff2': 'font/woff2', '.webp': 'image/webp'};
const server = http.createServer((q, r) => { const f = path.join(repo, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, {'Content-Type': mime[path.extname(f).toLowerCase()] || 'application/octet-stream'}); r.end(d); }); }).listen(0);
const browser = await chromium.launch({executablePath: process.env.CHROME || '/opt/pw-browsers/chromium-1194/chrome-linux/chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
const page = await browser.newPage({viewport: {width: 1080, height: 1920}});
const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('response', r => r.status() >= 400 && !r.url().endsWith('favicon.ico') && errors.push(`HTTP ${r.status()} ${r.url()}`));
await page.goto(`http://127.0.0.1:${server.address().port}/news-reel/${args.page || 'reel.html'}?dir=${encodeURIComponent(rel)}`);
try { await page.evaluate(() => window.ready); } catch (e) { errors.push(String(e.message || e)); }
const issues = await page.evaluate(() => window.ISSUES || ['page did not finish loading']);
if (errors.length || issues.length) console.log('ISSUES:\n  ' + [...errors, ...issues].join('\n  '));
if (errors.length) { await browser.close(); server.close(); process.exit(5); }
fs.writeFileSync(path.join(out, 'scenes.json'), JSON.stringify(await page.evaluate(() => window.SCENES || []), null, 1));
const shot = async (t, f) => { await page.evaluate(t => window.seek(t), t); await page.screenshot({path: f, type: 'jpeg', quality: 85}); };
if (args.mode === 'probe') {
  // user rule 2026-11-18 (RUNBOOK §00.24): how much of each second is a photo? Samples one frame per second and measures the
  // share of the frame covered by raster pictures (img, video, svg <image>, CSS background-image url). A reel whose frames are
  // mostly photos is a slideshow, whatever the engine file is called. Writes out/photo_probe.json; reel_gate.py enforces it.
  const dur = await page.evaluate(() => window.DURATION), t0 = await page.evaluate(() => window.START || 0);
  const probe = () => { const W = innerWidth, H = innerHeight, C = 40, gw = Math.ceil(W / C), gh = Math.ceil(H / C), g = new Uint8Array(gw * gh);
    const vis = el => { for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity < 0.08) return false; } return true; };
    const els = [...document.querySelectorAll('img, video, image')];
    for (const e of document.querySelectorAll('body *')) { const b = getComputedStyle(e).backgroundImage; if (b && b.includes('url(')) els.push(e); }
    for (const e of els) { if (!vis(e)) continue; const r = e.getBoundingClientRect(); if (r.width < 80 || r.height < 80) continue;   // icons and logos do not count
      const x0 = Math.max(0, Math.floor(r.left / C)), x1 = Math.min(gw, Math.ceil(r.right / C)), y0 = Math.max(0, Math.floor(r.top / C)), y1 = Math.min(gh, Math.ceil(r.bottom / C));
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) g[y * gw + x] = 1; }
    return g.reduce((a, b) => a + b, 0) / g.length; };
  const samples = [];
  for (let t = t0 + 0.5; t < dur; t += 1) { await page.evaluate(t => window.seek(t), t); samples.push({t: +t.toFixed(2), cover: +(await page.evaluate(probe)).toFixed(3)}); }
  const led = samples.filter(s => s.cover >= 0.6).length / Math.max(1, samples.length);
  const rep = {samples, mean_cover: +(samples.reduce((a, s) => a + s.cover, 0) / Math.max(1, samples.length)).toFixed(3), photo_led_share: +led.toFixed(3)};
  fs.writeFileSync(path.join(out, 'photo_probe.json'), JSON.stringify(rep, null, 1));
  console.log(`photo probe: mean cover ${rep.mean_cover}, photo-led seconds ${(led * 100).toFixed(0)} % (limit 35 %)`);
} else if (args.mode === 'check' || args.mode === 'stills') {
  let ts;
  if (args.mode === 'check') { const sc = await page.evaluate(() => window.SCENES); ts = sc.map(s => +Math.min(s.t1 - .2, s.t0 + Math.max(1.6, (s.t1 - s.t0) * .7)).toFixed(2)); }
  else ts = args.t.split(',').map(Number);
  const files = [];
  for (const t of ts) { const f = path.join(out, `still_${t.toFixed(2)}.jpg`); await shot(t, f); files.push(f); }
  if (args.mode === 'check') {   // contact sheets, 5 frames per row
    const rows = []; for (let i = 0; i < files.length; i += 5) rows.push(files.slice(i, i + 5));
    rows.forEach((r, i) => { while (r.length < 5) r.push(null);
      execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...r.flatMap(f => f ? ['-i', f] : ['-f', 'lavfi', '-i', 'color=c=black:s=1080x1920:d=1']), '-filter_complex', `${r.map((_, j) => `[${j}]`).join('')}hstack=5,scale=2400:-1`, '-frames:v', '1', path.join(out, `sheet${i + 1}.jpg`)]); });
    console.log('scene times:', ts.join(', '), '\nsheets:', rows.map((_, i) => path.join(out, `sheet${i + 1}.jpg`)).join(' '));
  } else console.log(files.join('\n'));
} else {
  const fps = 30, dur = await page.evaluate(() => window.DURATION), t0 = await page.evaluate(() => window.START);
  const [pi, pn] = (args.part || '0/1').split('/').map(Number);   // --part=i/N renders one slice (parallel renders; join with ffmpeg concat)
  const f = path.join(out, pn > 1 ? `news_part${pi}.mp4` : 'news.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f], {stdio: ['pipe', 'inherit', 'inherit']});
  const n = Math.round((dur - t0) * fps);
  const i0 = Math.floor(n * pi / pn), i1 = Math.floor(n * (pi + 1) / pn);
  for (let i = i0; i < i1; i++) {
    await page.evaluate(t => window.seek(t), t0 + i / fps);
    const buf = await page.screenshot({type: 'png'});
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 300 === 0) console.log(`frame ${i}/${n}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log('wrote', f);
}
await browser.close(); server.close();
