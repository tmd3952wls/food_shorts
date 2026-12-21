// 강화된 Flow 영상 드라이버 v2 (Omni 1.2 Flash 3s, seenBases 중복 차단 + 레이트리밋 무손실 대기):
// 1) seenBases 전역 Set 으로 이전 영상 타일 중복 다운로드 원천 차단
// 2) "You are asking too fast" 감지 시 시도 횟수(a) 차감 없이(a--) 10분 조용히 대기 후 재시도 (클립 누락 0%)
// 3) 클립 완료마다 35초 간격 유지 (Trip_shorts 검증된 연속 32클립 무차단 페이싱)
const { chromium } = require('playwright-core');
const fs = require('fs'), path = require('path'), os = require('os');
const PROJECT = process.env.FLOW_PROJECT;
const START_DELAY_SEC = Number(process.env.START_DELAY_SEC || 0);
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const log = (...a) => console.log(new Date().toTimeString().slice(0, 8), ...a);
const seenBases = new Set();

async function page() {
  const b = await chromium.connectOverCDP('http://127.0.0.1:9333', { timeout: 60000 });
  const ps = b.contexts()[0].pages().filter(x => x.url().includes('flow.google.com/project/' + PROJECT));
  if (!ps.length) throw new Error('Flow 프로젝트 탭 없음: ' + PROJECT);
  return ps[0];
}
async function esc(p, n = 2) { for (let i = 0; i < n; i++) { await p.keyboard.press('Escape'); await sleep(250); } }
async function setMode(p, kind) {
  await esc(p);
  const clr = p.getByRole('button', { name: 'Clear prompt' });
  if (await clr.count()) { await clr.first().click(); await sleep(600); }
  for (let i = 0; i < 4; i++) {
    const ing = p.getByRole('button', { name: 'Image ingredient' });
    if (!(await ing.count())) break;
    await ing.first().click(); await sleep(500);
  }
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
  await p.keyboard.type(' ' + text.replace(/\s*\n+\s*/g, ' ').trim(), { delay: 5 }); await sleep(600);
}
async function attachFrame(p, which, file, stem) {
  const staged = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'fg-')), stem + path.extname(file).toLowerCase());
  fs.copyFileSync(file, staged);
  await p.getByRole('button', { name: which, exact: true }).click(); await sleep(1200);
  const ch = p.waitForEvent('filechooser', { timeout: 25000 });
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
  const arr = await p.evaluate(() => [...document.querySelectorAll('flow-video-tile img')].map(i => (i.src || '').replace(/=[^/]*$/, '')).filter(Boolean));
  for (const b of arr) seenBases.add(b);
  return arr;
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
  log('  settings:', txt.slice(0, 140), '| checked', res, '| cost', cost);
  if (!txt.includes(model)) throw new Error('model not set');
  return cost;
}

async function runAnimate(p, j, k) {
  await reloadProject(p);
  await videoSrcs(p);
  await setMode(p, 'animate');
  const cost = await configure(p, j);
  if (!(cost >= 0) || cost > (j.max_credits || 12)) throw new Error('FATAL cost ' + cost + ' above cap');
  await esc(p, 1);
  await attachFrame(p, 'Start', j.start, `fg-v${k}-${Date.now().toString(36)}-start`);
  await typePrompt(p, j.prompt);
  await videoSrcs(p);
  const known = [...seenBases];

  const countErrs = async () => p.evaluate(() => ({
    sw: (document.body.innerText.match(/Something went wrong/gi) || []).length,
    fast: (document.body.innerText.match(/asking too fast/gi) || []).length,
    unusual: (document.body.innerText.match(/unusual activity/gi) || []).length,
  }));
  const e0 = await countErrs();

  const filled = await p.evaluate(() => { const e = [...document.querySelectorAll('.ProseMirror')].pop(); return e ? e.innerText.trim().length : 0; });
  const frameSet = await p.evaluate(() => !![...document.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === 'Image ingredient'));
  if (filled < 20 || !frameSet) throw new Error('composer not ready: prompt ' + filled + ' chars, frame ' + frameSet);

  await p.getByRole('button', { name: 'Start generation' }).click();
  const t0 = Date.now();
  let found = null;
  while (Date.now() - t0 < 6 * 60000) {
    await sleep(5000);
    const e1 = await countErrs();
    if (e1.unusual > 0) throw new Error('FATAL Flow unusual activity');
    if (e1.fast > e0.fast) throw new Error('RATE_LIMIT Flow: You are asking too fast');
    if (e1.sw > e0.sw) throw new Error('Flow: Something went wrong');

    found = await p.evaluate((knownList) => {
      for (const t of document.querySelectorAll('flow-grid-tile-container')) {
        const vt = t.querySelector('flow-video-tile');
        const img = vt && vt.querySelector('img');
        if (!img || !img.src) continue;
        const base = img.src.replace(/=[^/]*$/, '');
        if (knownList.includes(base)) continue;
        if (/\d+%/.test(t.innerText)) return null;
        return { name: t.getAttribute('aria-label'), base };
      }
      return null;
    }, known);
    if (found) break;
  }

  if (!found) {
    await reloadProject(p);
    found = await p.evaluate((knownList) => {
      for (const t of document.querySelectorAll('flow-grid-tile-container')) {
        const vt = t.querySelector('flow-video-tile');
        const img = vt && vt.querySelector('img');
        if (!img || !img.src) continue;
        const base = img.src.replace(/=[^/]*$/, '');
        if (knownList.includes(base)) continue;
        if (/\d+%/.test(t.innerText)) continue;
        return { name: t.getAttribute('aria-label') || '(after reload)', base };
      }
      return null;
    }, known);
    if (!found) throw new Error('timeout waiting for video (not found after reload)');
  }

  seenBases.add(found.base);
  let r = null;
  for (let a = 0; a < 18; a++) {
    await sleep(a ? 10000 : 4000);
    r = await p.context().request.get(found.base + '=m22', { timeout: 180000 });
    if (r.status() === 200 && (await r.body()).length > 100000) break;
  }
  if (r.status() !== 200) {
    fs.appendFileSync(path.join(path.dirname(j.out), 'undownloaded.txt'), [j.out, found.name, found.base].join(' | ') + '\n');
    throw new Error('FATAL video HTTP ' + r.status() + ' (generated, not downloaded)');
  }
  fs.mkdirSync(path.dirname(j.out), { recursive: true });
  fs.writeFileSync(j.out, await r.body());
  log('  saved', j.out, fs.statSync(j.out).size, found.name);
}

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  if (START_DELAY_SEC > 0) {
    log(`initial quiet cooldown ${START_DELAY_SEC}s before starting video batch...`);
    await sleep(START_DELAY_SEC * 1000);
  }
  const p = await page();
  await p.bringToFront();
  await reloadProject(p);
  await videoSrcs(p);
  let fatal = false;
  for (const [k, j] of jobs.entries()) {
    if (fatal) break;
    if (fs.existsSync(j.out) && fs.statSync(j.out).size > 100000) {
      log('skip', path.basename(j.out));
      continue;
    }
    let rateWaits = 0;
    for (let a = 1; a <= 4; a++) {
      try {
        log(`job ${k + 1}/${jobs.length} animate -> ${path.basename(j.out)} (try ${a})`);
        await runAnimate(p, j, k);
        await sleep(35000); // 클립 간 35초 간격으로 레이트리밋 예방
        break;
      } catch (e) {
        const m = String(e.message || e).split('\n')[0];
        log('  ERR', m);
        if (/FATAL/.test(m)) { fatal = /unusual|cost/.test(m); break; }
        await esc(p, 3);
        if (/RATE_LIMIT|asking too fast/i.test(m) && rateWaits < 120) {
          rateWaits++;
          a--; // 레이트리밋 대기 시 재시도 횟수 소모하지 않음 (클립 누락 0%)
          log(`  rate limited (${rateWaits}), quiet wait 10 min...`);
          await sleep(10 * 60000);
          continue;
        }
        await sleep(10000);
      }
    }
  }
  log(fatal ? 'STOPPED (fatal)' : 'ALLDONE');
  process.exit(0);
})();
