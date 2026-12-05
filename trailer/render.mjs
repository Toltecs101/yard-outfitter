// usage: node render.mjs [stills|video] [scene,scene...]
import { chromium } from '/opt/npm-tools/node_modules/playwright/index.mjs';
import { spawn } from 'node:child_process';
import fs from 'node:fs';

const MODE = process.argv[2] || 'stills';
const ALL = ['intro', 'title', 'dress', 'moods', 'moves', 'closet', 'export', 'end'];
const want = (process.argv[3] || ALL.join(',')).split(',');
const STILLS = { title: [110], dress: [100], moves: [70, 175], closet: [120], export: [30, 110], end: [120] };
fs.mkdirSync('/home/claude/shots', { recursive: true }); fs.mkdirSync('/home/claude/trailer/scenes', { recursive: true });

const fontCss = fs.readFileSync('/home/claude/yo/tr/silkscreen-latin-400-normal.woff2');
const fontCss7 = fs.readFileSync('/home/claude/yo/tr/silkscreen-latin-700-normal.woff2');
const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] });
const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 } });
await ctx.addInitScript(() => {
  let a = 0x9e3779b9 ^ 20261205;
  Math.random = () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
});
await ctx.route(/fonts\.googleapis\.com/, (r) => r.fulfill({ contentType: 'text/css', body:
  `@font-face{font-family:'Silkscreen';font-weight:400;src:url(https://fonts.gstatic.com/s400.woff2) format('woff2')}
   @font-face{font-family:'Silkscreen';font-weight:700;src:url(https://fonts.gstatic.com/s700.woff2) format('woff2')}` }));
await ctx.route(/fonts\.gstatic\.com/, (r) => r.fulfill({ contentType: 'font/woff2', body: r.request().url().includes('700') ? fontCss7 : fontCss }));
const p = await ctx.newPage();
p.on('console', (m) => { if (m.type() === 'error') console.log('ERR', m.text()); });
p.on('pageerror', (e) => console.log('PAGEERR', e.message));
await p.goto('http://localhost:8765/trailer.html');
await p.waitForFunction(() => window.TR && TR.ready());
await p.evaluate(() => document.fonts.ready);
await p.frames()[1].evaluate(() => document.fonts.ready);
await p.waitForTimeout(500);

const t0 = Date.now();
for (const name of ALL) {
  if (!want.includes(name)) {
    if (MODE === 'video') continue;
  }
  await p.evaluate((n) => TR.setup(n), name);
  await p.waitForTimeout(150);
  const len = await p.evaluate((n) => TR.len(n), name);
  let ff;
  const tmp = `/home/claude/trailer/scenes/${name}.tmp.mp4`;
  if (MODE === 'video' && want.includes(name)) {
    ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
  }
  const stills = STILLS[name] || [];
  for (let f = 0; f < len; f++) {
    await p.evaluate(([n, f]) => TR.frame(n, f), [name, f]);
    if (ff) {
      const buf = await p.screenshot({ type: 'jpeg', quality: 92 });
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    } else if (want.includes(name) && stills.includes(f)) {
      await p.screenshot({ path: (process.env.SHOTS || '/home/claude/shots') + `/${name}_${f}.jpg`, type: 'jpeg', quality: 80 });
    }
  }
  if (ff) {
    ff.stdin.end();
    const code = await new Promise((r) => ff.on('close', r));
    if (code === 0) fs.renameSync(tmp, `/home/claude/trailer/scenes/${name}.mp4`);
    console.log(name, 'done', code, ((Date.now() - t0) / 1000).toFixed(1) + 's');
  }
}
await b.close();
