// Path of the Chromium binary for every renderer: CHROME if set, else the newest one under /opt/pw-browsers.
import fs from 'node:fs';

export function chromePath() {
  if (process.env.CHROME && fs.existsSync(process.env.CHROME)) return process.env.CHROME;
  const root = '/opt/pw-browsers';
  const found = [];
  if (fs.existsSync(root)) for (const d of fs.readdirSync(root).filter(d => d.startsWith('chromium-')).sort()) {
    for (const sub of ['chrome-linux64', 'chrome-linux']) {
      const p = `${root}/${d}/${sub}/chrome`;
      if (fs.existsSync(p)) found.push(p);
    }
  }
  if (!found.length) throw new Error('no Chromium under /opt/pw-browsers and CHROME is not set');
  return found[found.length - 1];
}
