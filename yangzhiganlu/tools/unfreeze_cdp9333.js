// 작업상태.json 규칙: 크롬 9333 connectOverCDP 30초 시간초과 시 /json/list 의 page 마다 Runtime.evaluate 로 무응답 탭만 Page.reload (절대 탭 닫지 않음)
const http = require('http');

function getList() {
  return new Promise((resolve, reject) => {
    http.get('http://127.0.0.1:9333/json/list', (res) => {
      let d = '';
      res.on('data', (c) => (d += c));
      res.on('end', () => resolve(JSON.parse(d)));
    }).on('error', reject);
  });
}

function checkAndReload(t) {
  return new Promise((resolve) => {
    if (!t.webSocketDebuggerUrl || t.type !== 'page') return resolve(null);
    const ws = new WebSocket(t.webSocketDebuggerUrl);
    let done = false;
    const finish = (msg) => {
      if (done) return;
      done = true;
      try { ws.close(); } catch {}
      resolve(msg);
    };
    const timer = setTimeout(() => {
      // 무응답 탭 -> Page.reload 만 전송하고 종료 (닫지 않음)
      try {
        ws.send(JSON.stringify({ id: 2, method: 'Page.reload', params: {} }));
      } catch {}
      setTimeout(() => finish(`RELOADED hung tab: ${t.title} | ${t.url.slice(0, 70)}`), 400);
    }, 2500);

    ws.onopen = () => {
      ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression: '1+1' } }));
    };
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id === 1) {
        clearTimeout(timer);
        finish(null);
      }
    };
    ws.onerror = () => {
      clearTimeout(timer);
      finish(`ERR: ${t.title}`);
    };
  });
}

(async () => {
  const list = await getList();
  console.log('Total targets:', list.length);
  for (const t of list) {
    const res = await checkAndReload(t);
    if (res) console.log(res);
  }
  console.log('Unfreeze check complete.');
})();
