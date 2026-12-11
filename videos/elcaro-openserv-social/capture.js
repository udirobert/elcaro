// Frame-accurate capture of clip.html via headless Chrome.
// Usage: node capture.js [outDir] [fps] [durationSeconds] [times...]
const path = require('path');
const fs = require('fs');
const puppeteer = require('puppeteer-core');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

async function main() {
  const outDir = path.resolve(process.argv[2] || 'build/frames');
  const fps = parseFloat(process.argv[3] || '24');
  const duration = parseFloat(process.argv[4] || '25');
  const stillTimes = process.argv.slice(5).map(Number);

  fs.mkdirSync(outDir, { recursive: true });

  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: 'new',
    args: [
      '--hide-scrollbars',
      '--force-device-scale-factor=1',
      '--font-render-hinting=none',
      '--disable-lcd-text',
      '--allow-file-access-from-files',
    ],
  });

  const W = parseInt(process.env.W || '1080', 10);
  const H = parseInt(process.env.H || '1350', 10);
  const CLIP = process.env.CLIP || 'clip.html';
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(__dirname, CLIP));
  await page.waitForFunction('window.__ready === true', { timeout: 30000 });

  if (stillTimes.length) {
    for (const t of stillTimes) {
      await page.evaluate((tt) => window.__setTime(tt), t);
      await page.screenshot({ path: path.join(outDir, `still-${String(t).replace('.', '_')}.png`) });
    }
    await browser.close();
    return;
  }

  const total = Math.round(fps * duration);
  for (let i = 0; i < total; i++) {
    const t = i / fps;
    await page.evaluate((tt) => window.__setTime(tt), t);
    await page.screenshot({
      path: path.join(outDir, `f${String(i).padStart(5, '0')}.png`),
      captureBeyondViewport: false,
    });
    if (i % 120 === 0) process.stdout.write(`frame ${i}/${total}\n`);
  }
  await browser.close();
  process.stdout.write(`done ${total} frames\n`);
}

main().catch((e) => { console.error(e); process.exit(1); });
