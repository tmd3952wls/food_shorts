// 공장 쇼츠 전용 Flow 영상 드라이버(새 채팅형 Flow UI, CDP 9333). Trip_shorts/tools/flowgen.js 를 바탕으로 함.
// 차이: 프로젝트는 FLOW_PROJECT 환경변수, 모델 Omni 1.2 Flash(길이 슬라이더) 기본, 작업마다 New chat.
// 사용: cd /c/flow-mcp && FLOW_PROJECT=<uuid> NODE_PATH=/c/flow-mcp/node_modules node <이 파일> jobs.json [probe]
// jobs: [{ start, prompt, duration, out, max_credits?, model? }]  (이미 있는 out 50KB 이상은 건너뜀)
// 공용 크롬이므로 browser.close() 금지.
const { chromium } = require('playwright-core');
const fs = require('fs'), path = require('path'), os = require('os');
const PROJECT = process.env.FLOW_PROJECT;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const log = (...a) => console.log(new Date().toTimeString().slice(0, 8), ...a);
async function page() {
  const b = await chromium.connectOverCDP('http://127.0.0.1:9333');
  const ps = b.contexts()[0].pages().filter(x => x.url().includes('flow.google.com/project/' + PROJECT));
  if (!ps.length) throw new Error('Flow 프로젝트 탭 없음: ' + PROJECT);
  return ps[0];
}
async function esc(p, n = 2) { for (let i = 0; i < n; i++) { await p.keyboard.press('Escape'); await sleep(250); } }
async function newChat(p) {
  await esc(p);
  const nc = p.getByRole('button', { name: 'New chat' });
  if (await nc.count()) { await nc.first().click(); await sleep(2500); }
}
async function setMode(p, kind) {
  await newChat(p);
  const clr = p.getByRole('button', { name: 'Clear prompt' });
  if (await clr.count()) { await clr.first().click(); await sleep(600); }
  for (let i = 0; i < 4; i++) { const ing = p.getByRole('button', { name: 'Image ingredient' }); if (!(await ing.count())) break; await ing.first().click(); await sleep(500); }
  const rm = p.getByRole('button', { name: 'Remove command' });
  if (await rm.count()) { await rm.first().click(); await sleep(400); }
  const ed = p.locator('.ProseMirror').last();
  await ed.click(); await p.keyboard.press('Control+a'); await p.keyboard.press('Delete');
  await p.keyboard.type('/' + kind, { delay: 30 }); await sleep(900);
  await p.getByText('/' + kind, { exact: true }).last().click(); await sleep(900);
}
async function openSettings(p) { await p.getByRole('button', { name: 'Settings trigger' }).click(); await sleep(900); }
async function paneText(p) { return p.evaluate(() => [...document.querySelectorAll('.cdk-overlay-pane')].map(e => e.innerText).join(' ## ')); }
async function radio(p, name) {
  const r = p.getByRole('radio', { name, exact: true }).first();
  if (await r.count() && (await r.getAttribute('aria-checked')) !== 'true') { await r.click(); await sleep(400); }
}
async function setLength(p, sec) {
  const sl = p.locator('.cdk-overlay-pane input[type=range], .cdk-overlay-pane [role=slider]').first();
  const shown = async () => Number((/(\d+)\s*Sec/i.exec(await paneText(p)) || [])[1]);
  await sl.focus(); await p.keyboard.press('Home'); await sleep(300);
  const min = await shown();
  for (let i = 0; i < sec - min; i++) { await p.keyboard.press('ArrowRight'); await sleep(80); }
  await sleep(400);
  if ((await shown()) !== sec) throw new Error('length slider shows ' + (await shown()));
}
async function typePrompt(p, text) {
  const ed = p.locator('.ProseMirror').last();
  await ed.click(); await p.keyboard.press('End');
  await p.keyboard.type(' ' + text.replace(/\s*\n+\s*/g, ' ').trim(), { delay: 4 }); await sleep(500);
}
async function attachFrame(p, which, file, stem) {
  const staged = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'fg-')), stem + path.extname(file).toLowerCase());
  fs.copyFileSync(file, staged);
  await p.getByRole('button', { name: which, exact: true }).click(); await sleep(1200);
  const ch = p.waitForEvent('filechooser', { timeout: 15000 });
  await p.locator('.cdk-overlay-pane button', { hasText: 'Upload media' }).first().click();
  await (await ch).setFiles(staged);
  const opt = p.getByRole('option', { name: new RegExp('^' + path.basename(staged).replace(/[.]/g, '\\.')) }).first();
  await opt.waitFor({ state: 'visible', timeout: 120000 });
  await sleep(2500); await opt.click(); await sleep(1000);
  const add = p.locator('.cdk-overlay-pane button', { hasText: 'Add to prompt' }).first();
  if (await add.isVisible().catch(() => false)) { await add.click(); await sleep(1200); }
  if (await p.getByRole('listbox', { name: 'Asset list' }).isVisible().catch(() => false)) await esc(p, 1);
}
async function reloadProject(p) {
  await p.goto('https://flow.google.com/project/' + PROJECT + '?hl=en', { waitUntil: 'domcontentloaded' });
  await sleep(9000);
}
async function videoSrcs(p) {
  return p.evaluate(() => [...document.querySelectorAll('flow-video-tile img')].map(i => (i.src || '').replace(/=[^/]*$/, '')).filter(Boolean));
}
async function configure(p, j) {
  const model = j.model || 'Omni 1.2 Flash';
  await openSettings(p);
  let txt = (await paneText(p)).replace(/\s+/g, ' ');
  if (!txt.includes(model)) {
    await p.locator('.cdk-overlay-pane button:has-text("Omni"), .cdk-overlay-pane button:has-text("Veo")').first().click(); await sleep(1000);
    await p.locator('[role=menuitemradio],[role=menuitem],[role=option]', { hasText: model }).first().click(); await sleep(1200);
  }
  await radio(p, 'crop_9_16 9:16'); await radio(p, 'x1'); if (!/Veo/.test(model)) await radio(p, '720p');
  if (/Veo/.test(model)) { const d = j.duration <= 4 ? 4 : j.duration <= 6 ? 6 : 8; await radio(p, d + 's'); }
  else await setLength(p, j.duration);
  txt = (await paneText(p)).replace(/\s+/g, ' ');
  const cost = Number((/use (\d+) credits/.exec(txt) || [])[1]);
  const res = await p.evaluate(() => [...document.querySelectorAll('.cdk-overlay-pane [role=radio]')].filter(r => r.getAttribute('aria-checked') === 'true').map(r => r.innerText.replace(/\s+/g, ' ').trim()).join(','));
  log('  settings:', txt.slice(0, 160), '| checked', res, '| cost', cost);
  if (!txt.includes(model)) throw new Error('model not set');
  return cost;
}
async function runAnimate(p, j, k) {
  await reloadProject(p);
  await setMode(p, 'animate');
  const cost = await configure(p, j);
  if (!(cost >= 0) || cost > (j.max_credits || 12)) throw new Error('cost ' + cost + ' above cap');
  await esc(p, 1);
  await attachFrame(p, 'Start', j.start, `fg-v${k}-start`);
  await typePrompt(p, j.prompt);
  const before = await videoSrcs(p);
  const errs0 = await p.evaluate(() => (document.body.innerText.match(/Something went wrong|unusual activity/g) || []).length);
  const filled = await p.evaluate(() => { const e = [...document.querySelectorAll('.ProseMirror')].pop(); return e ? e.innerText.trim().length : 0; });
  const frameSet = await p.evaluate(() => !![...document.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === 'Image ingredient'));
  if (filled < 20 || !frameSet) throw new Error('composer not ready: prompt ' + filled + ' chars, frame ' + frameSet);
  await p.getByRole('button', { name: 'Start generation' }).click();
  const t0 = Date.now(); let found = null;
  while (Date.now() - t0 < 10 * 60000) {
    await sleep(6000);
    const body = await p.evaluate(() => document.body.innerText);
    if (/unusual activity/i.test(body) && (body.match(/unusual activity/g) || []).length > 0) throw new Error('FATAL Flow unusual activity');
    if ((body.match(/Something went wrong/g) || []).length > errs0) throw new Error('Flow: Something went wrong');
    found = await p.evaluate((before) => {
      for (const t of document.querySelectorAll('flow-grid-tile-container')) {
        const vt = t.querySelector('flow-video-tile'); const img = vt && vt.querySelector('img');
        if (!img || !img.src) continue;
        const base = img.src.replace(/=[^/]*$/, '');
        if (before.includes(base)) continue;
        if (/\d+%/.test(t.innerText)) return null;
        return { name: t.getAttribute('aria-label'), base };
      }
      return null;
    }, before);
    if (found) break;
  }
  if (!found) throw new Error('timeout waiting for video');
  let r = null;
  for (let a = 0; a < 18; a++) {
    await sleep(a ? 10000 : 4000);
    r = await p.context().request.get(found.base + '=m22', { timeout: 180000 });
    if (r.status() === 200 && (await r.body()).length > 100000) break;
  }
  if (r.status() !== 200) { fs.appendFileSync(path.join(path.dirname(j.out), 'undownloaded.txt'), [j.out, found.name, found.base].join(' | ') + '\n'); throw new Error('FATAL video HTTP ' + r.status() + ' (generated, not downloaded)'); }
  fs.mkdirSync(path.dirname(j.out), { recursive: true }); fs.writeFileSync(j.out, await r.body());
  log('  saved', j.out, fs.statSync(j.out).size, found.name);
}
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const p = await page(); await p.bringToFront();
  if (process.argv[3] === 'probe') {
    await reloadProject(p); await setMode(p, 'animate');
    try { const c = await configure(p, jobs[0]); log('PROBE cost', c); } catch (e) { log('PROBE ERR', e.message); log((await paneText(p)).replace(/\s+/g, ' ').slice(0, 600)); }
    await esc(p, 2); process.exit(0);
  }
  let fatal = false;
  for (const [k, j] of jobs.entries()) {
    if (fatal) break;
    if (fs.existsSync(j.out) && fs.statSync(j.out).size > 50000) { log('skip', j.out); continue; }
    for (let a = 1; a <= 3; a++) {
      try { log(`job ${k + 1}/${jobs.length} -> ${path.basename(j.out)} (try ${a})`); await runAnimate(p, j, k); break; }
      catch (e) { const m = String(e.message || e).split('\n')[0]; log('  ERR', m); if (/FATAL/.test(m)) { fatal = /unusual/.test(m); break; } await esc(p, 3); await sleep(3000); }
    }
  }
  log(fatal ? 'STOPPED (unusual activity)' : 'ALLDONE'); process.exit(0);
})();
