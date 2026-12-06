// Screenshots of the public pages for chapter 3, through the Chrome DevTools protocol (Node 22+, no packages).
// The site must be running (npx vite --port 5179); the consent notice is answered beforehand so it does not
// cover the page, and each page is scrolled through once so lazy images load.
// Run from docs/bao-cao:  node tools/screenshots.mjs [http://localhost:5179/prj1]
import { spawn } from 'node:child_process'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const BASE = process.argv[2] || 'http://localhost:5179/prj1'
const OUT = new URL('../figures/ui/', import.meta.url).pathname
const PAGES = [
  ['trang-chu', '/', 0], ['trang-chu-luoi', '/', 900], ['du-an', '/du-an', 0],
  ['chi-tiet-du-an', '/du-an/indochine-chinoiserie-villa', 0], ['chi-tiet-du-an-anh', '/du-an/indochine-chinoiserie-villa', 1100],
  ['dich-vu', '/dich-vu', 0], ['lien-he', '/lien-he', 0], ['ve-chung-toi', '/ve-chung-toi', 0], ['dang-nhap', '/dang-nhap', 0],
]
const sleep = ms => new Promise(r => setTimeout(r, ms))

const chrome = spawn('google-chrome-stable', ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
  '--remote-debugging-port=9333', `--user-data-dir=${mkdtempSync(join(tmpdir(), 'cdp-'))}`, 'about:blank'], { stdio: 'ignore' })
try {
  let target
  for (let i = 0; i < 50 && !target; i++) {
    await sleep(200)
    target = await fetch('http://127.0.0.1:9333/json').then(r => r.json()).then(t => t.find(x => x.type === 'page')).catch(() => null)
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise(r => ws.addEventListener('open', r, { once: true }))
  let n = 0
  const pending = new Map()
  ws.addEventListener('message', e => { const m = JSON.parse(e.data); pending.get(m.id)?.(m); pending.delete(m.id) })
  const send = (method, params = {}) => new Promise(r => { const id = ++n; pending.set(id, r); ws.send(JSON.stringify({ id, method, params })) })
  const evaluate = expr => send('Runtime.evaluate', { expression: expr, awaitPromise: true })

  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false })
  await send('Page.navigate', { url: BASE + '/' })
  await sleep(1500)
  await evaluate("localStorage.setItem('d3_dong_y_thu_thap', 'no')")
  for (const [name, path, scroll] of PAGES) {
    await send('Page.navigate', { url: BASE + path })
    await sleep(2500)
    await evaluate(`(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 250)) } scrollTo(0, ${scroll}) })()`)
    await sleep(2500)
    const shot = await send('Page.captureScreenshot', { format: 'png' })
    writeFileSync(OUT + name + '.png', Buffer.from(shot.result.data, 'base64'))
    console.log(name)
  }
  ws.close()
} finally {
  chrome.kill()
}
