// Claude Wrapped: render out/wrapped.html to a video and a share image.
//   node scripts/render.mjs            video (supersampled, sharp) + image
//   node scripts/render.mjs --fast     video at 1x, about three times quicker
//   node scripts/render.mjs --image    image only (no ffmpeg needed)
//   node scripts/render.mjs --stills 5 12.5 48     PNG stills at those seconds, for checking
// Needs Google Chrome (or Edge, or `npx playwright install chromium`) and, for video, ffmpeg.
import { chromium } from 'playwright-core';
import { spawn, spawnSync } from 'child_process';
import fs from 'fs'; import path from 'path'; import { fileURLToPath, pathToFileURL } from 'url';
const root = path.dirname(path.dirname(fileURLToPath(import.meta.url))), out = path.resolve(process.env.WRAPPED_OUT || path.join(root, 'out'));
const args = process.argv.slice(2), has = f => args.includes(f);
const page0 = path.join(out, 'wrapped.html');
if (!fs.existsSync(page0)) { console.error('out/wrapped.html not found. Run: python3 scripts/collect.py && python3 scripts/build.py'); process.exit(1) }
const scale = has('--fast') ? 1 : 2, imageOnly = has('--image'), stills = has('--stills') ? args.slice(args.indexOf('--stills') + 1).map(Number).filter(n => !isNaN(n)) : null;
const needVideo = !imageOnly && !stills;
if (needVideo && spawnSync('ffmpeg', ['-version']).error) { console.error('ffmpeg not found. Install it (macOS: brew install ffmpeg, Windows: winget install ffmpeg, Linux: apt install ffmpeg),\nor run with --image, or use the "Save video" button on the page itself.'); process.exit(1) }
const gpu = ['--enable-gpu', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'].concat(process.platform === 'darwin' ? ['--use-angle=metal'] : []);
let browser = null;
for (const opt of [{ channel: 'chrome' }, { channel: 'msedge' }, {}]) { try { browser = await chromium.launch({ ...opt, args: gpu }); break } catch (e) { } }
if (!browser) { console.error('No browser found. Install Google Chrome, or run: npx playwright install chromium'); process.exit(1) }
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: scale });
page.on('pageerror', e => console.log('PAGE ERROR', e.message.slice(0, 500)));
await page.goto(pathToFileURL(page0).href + '?capture&scale=' + scale);
try { await page.waitForFunction(() => window.advanceTo, null, { timeout: 60000 }) } catch (e) { console.error('The page did not start. It loads three.js from cdn.jsdelivr.net, so it needs an internet connection.'); await browser.close(); process.exit(1) }
const [dur, fps, year] = await page.evaluate(() => [window.DURATION, window.FPS, window.WRAPPED.year]);
const shot = async t => { await page.evaluate(i => window.advanceTo(i), Math.round(t * fps)); return page.screenshot({ type: 'png' }) };
if (stills) { for (const t of stills) { const f = path.join(out, `still_${t}.png`); fs.writeFileSync(f, await shot(t)); console.log(f) } await browser.close(); process.exit(0) }
// share image: the finished set, at 1080x1920
const img = path.join(out, `claude-wrapped-${year}.png`); const final = await shot(dur - .5);
if (scale === 1 || spawnSync('ffmpeg', ['-version']).error) fs.writeFileSync(img, final);
else spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-i', '-', '-vf', 'scale=1080:1920:flags=lanczos', img], { input: final });
console.log('image', img);
if (imageOnly) { await browser.close(); process.exit(0) }
const mp4 = path.join(out, `claude-wrapped-${year}.mp4`);
const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-', '-i', path.join(root, 'assets', 'soundtrack.m4a'),
  '-vf', 'scale=1080:1920:flags=lanczos:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
  '-c:a', 'copy', '-shortest', '-movflags', '+faststart', mp4], { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise(r => ff.on('close', r)); ff.stdin.on('error', () => { });
const n = Math.round(dur * fps), t0 = Date.now();
for (let i = 0; i < n; i++) {
  await page.evaluate(i => window.advanceTo(i), i); const buf = await page.screenshot({ type: 'png' });
  if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  if (i % 150 === 0 && i) { const el = (Date.now() - t0) / 1000; console.log(`frame ${i}/${n}, about ${Math.round(el / i * (n - i) / 60)} min left`) }
}
ff.stdin.end(); const code = await done; await browser.close();
if (code) { console.error('ffmpeg failed'); process.exit(1) }
console.log('video', mp4, `(${Math.round((Date.now() - t0) / 1000)}s)`);
