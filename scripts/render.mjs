#!/usr/bin/env node
/**
 * MotionCraft Zero-Dependency Deterministic CDP-to-FFmpeg Renderer (MIT)
 * Drives headless Chrome/Chromium via Chrome DevTools Protocol (raw stdlib WebSocket),
 * calls window.__MOTION.seek(t) per frame, and pipes lossless PNGs directly to FFmpeg.
 */

import { spawn } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

function printHelp() {
  console.log(`Usage: node scripts/render.mjs <scene.html> [options]

Options:
  --out <file.mp4>           Output MP4 path (default: output.mp4)
  --contact-sheet <file.png> Render a 12-frame 4x3 QA contact sheet instead of MP4
  --duration <sec>           Override duration in seconds (default: window.__MOTION.duration)
  --fps <n>                  Frames per second (default: 30)
  --width <px>               Viewport width (default: 1920)
  --height <px>              Viewport height (default: 1080)
  --audio <file>             Optional audio track (WAV/MP3/AAC) to mux into MP4
  --query <k=v&...>          Optional URL query string passed to the HTML file
  --crf <n>                  H.264 CRF quality (default: 18)
  --chrome <path>            Explicit Chrome/Chromium binary path
  --self-test                Run built-in unit self-checks and exit
  --help                     Show this help
`);
}

function parseArgs(argv) {
  const args = { fps: 30, width: 1920, height: 1080, crf: 18, out: 'output.mp4' };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') args.help = true;
    else if (a === '--self-test') args.selfTest = true;
    else if (a === '--out') args.out = argv[++i];
    else if (a === '--contact-sheet') args.contactSheet = argv[++i];
    else if (a === '--duration') args.duration = Number(argv[++i]);
    else if (a === '--fps') args.fps = Number(argv[++i]);
    else if (a === '--width') args.width = Number(argv[++i]);
    else if (a === '--height') args.height = Number(argv[++i]);
    else if (a === '--audio') args.audio = argv[++i];
    else if (a === '--query') args.query = argv[++i];
    else if (a === '--crf') args.crf = Number(argv[++i]);
    else if (a === '--chrome') args.chrome = argv[++i];
    else positional.push(a);
  }
  args.input = positional[0];
  return args;
}

function findChrome(explicitPath) {
  if (explicitPath) return explicitPath;
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) {
    return process.env.CHROME_PATH;
  }
  const candidates = [
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error('Chrome/Chromium not found. Pass --chrome <path> or set CHROME_PATH.');
}

function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.listen(0, '127.0.0.1', () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
    srv.on('error', reject);
  });
}

function httpGetJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let body = '';
      res.setEncoding('utf8');
      res.on('data', (c) => (body += c));
      res.on('end', () => {
        try { resolve(JSON.parse(body)); } catch (e) { reject(e); }
      });
    }).on('error', reject);
  });
}

/**
 * Minimal RFC6455 client WebSocket over Node net.Socket (zero dependencies).
 * shortcut: handles text/ping/close frames needed by local CDP; not a general WSS client.
 */
function encodeClientFrame(text) {
  const payload = Buffer.from(text, 'utf8');
  const mask = crypto.randomBytes(4);
  let header;
  if (payload.length < 126) {
    header = Buffer.alloc(2);
    header[0] = 0x81;
    header[1] = 0x80 | payload.length;
  } else if (payload.length < 65536) {
    header = Buffer.alloc(4);
    header[0] = 0x81;
    header[1] = 0x80 | 126;
    header.writeUInt16BE(payload.length, 2);
  } else {
    header = Buffer.alloc(10);
    header[0] = 0x81;
    header[1] = 0x80 | 127;
    header.writeBigUInt64BE(BigInt(payload.length), 2);
  }
  const masked = Buffer.allocUnsafe(payload.length);
  for (let i = 0; i < payload.length; i++) masked[i] = payload[i] ^ mask[i & 3];
  return Buffer.concat([header, mask, masked]);
}

class CDPClient {
  constructor(wsUrl) {
    this.wsUrl = new URL(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.buf = Buffer.alloc(0);
    this.fragments = [];
  }

  connect() {
    return new Promise((resolve, reject) => {
      const key = crypto.randomBytes(16).toString('base64');
      const socket = net.connect(Number(this.wsUrl.port), this.wsUrl.hostname);
      this.socket = socket;
      let upgraded = false;

      socket.on('connect', () => {
        const req = [
          `GET ${this.wsUrl.pathname}${this.wsUrl.search} HTTP/1.1`,
          `Host: ${this.wsUrl.host}`,
          'Upgrade: websocket',
          'Connection: Upgrade',
          `Sec-WebSocket-Key: ${key}`,
          'Sec-WebSocket-Version: 13',
          '', ''
        ].join('\r\n');
        socket.write(req);
      });

      socket.on('data', (chunk) => {
        this.buf = Buffer.concat([this.buf, chunk]);
        if (!upgraded) {
          const idx = this.buf.indexOf('\r\n\r\n');
          if (idx === -1) return;
          const head = this.buf.subarray(0, idx).toString('utf8');
          if (!head.startsWith('HTTP/1.1 101')) {
            return reject(new Error(`WebSocket upgrade failed: ${head.split('\r\n')[0]}`));
          }
          upgraded = true;
          this.buf = this.buf.subarray(idx + 4);
          resolve();
        }
        this._drainFrames();
      });

      socket.on('error', reject);
    });
  }

  _drainFrames() {
    while (this.buf.length >= 2) {
      const b0 = this.buf[0];
      const b1 = this.buf[1];
      const fin = (b0 & 0x80) !== 0;
      const opcode = b0 & 0x0f;
      let len = b1 & 0x7f;
      let offset = 2;
      if (len === 126) {
        if (this.buf.length < 4) return;
        len = this.buf.readUInt16BE(2);
        offset = 4;
      } else if (len === 127) {
        if (this.buf.length < 10) return;
        len = Number(this.buf.readBigUInt64BE(2));
        offset = 10;
      }
      if (this.buf.length < offset + len) return;
      const payload = this.buf.subarray(offset, offset + len);
      this.buf = this.buf.subarray(offset + len);

      if (opcode === 0x8) {
        this.socket.end();
        return;
      }
      if (opcode === 0x1 || opcode === 0x0) {
        this.fragments.push(payload);
        if (fin) {
          const msg = JSON.parse(Buffer.concat(this.fragments).toString('utf8'));
          this.fragments = [];
          if (msg.id && this.pending.has(msg.id)) {
            const { resolve, reject } = this.pending.get(msg.id);
            this.pending.delete(msg.id);
            if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
            else resolve(msg.result);
          }
        }
      }
    }
  }

  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.socket.write(encodeClientFrame(JSON.stringify({ id, method, params })));
    });
  }

  close() {
    if (this.socket) this.socket.destroy();
  }
}

async function launchChromium(chromeBin, width, height) {
  const port = await getFreePort();
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'motion-craft-'));
  const proc = spawn(chromeBin, [
    '--headless=new',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${userDataDir}`,
    `--window-size=${width},${height}`,
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--disable-gpu-sandbox',
    '--hide-scrollbars',
    '--mute-audio',
    '--allow-file-access-from-files',
    'about:blank'
  ], { stdio: ['ignore', 'ignore', 'pipe'] });

  let wsUrl = null;
  for (let i = 0; i < 60; i++) {
    await new Promise((r) => setTimeout(r, 100));
    try {
      const targets = await httpGetJson(`http://127.0.0.1:${port}/json/list`);
      const page = targets.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
      if (page) { wsUrl = page.webSocketDebuggerUrl; break; }
    } catch {}
  }
  if (!wsUrl) {
    proc.kill('SIGKILL');
    throw new Error('Timed out waiting for Chromium DevTools endpoint.');
  }
  return {
    wsUrl,
    cleanup() {
      proc.kill('SIGKILL');
      try { fs.rmSync(userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 50 }); } catch {}
    }
  };
}

function runFfmpeg(ffmpegArgs) {
  return new Promise((resolve, reject) => {
    const ff = spawn('ffmpeg', ffmpegArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
    let errLog = '';
    ff.stderr.on('data', (d) => (errLog += d.toString()));
    ff.on('close', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`ffmpeg exited ${code}:\n${errLog.slice(-800)}`));
    });
    ff.on('error', reject);
  });
}

function selfTest() {
  const frame = encodeClientFrame('{"id":1}');
  if (frame[0] !== 0x81 || (frame[1] & 0x80) !== 0x80) {
    throw new Error('WebSocket client frame header/mask bit check failed');
  }
  const parsed = parseArgs(['scene.html', '--fps', '60', '--duration', '12.5', '--query', 'lang=th']);
  if (parsed.input !== 'scene.html' || parsed.fps !== 60 || parsed.duration !== 12.5 || parsed.query !== 'lang=th') {
    throw new Error('CLI argument parser check failed');
  }
  console.log('render.mjs self-test passed.');
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) { printHelp(); return; }
  if (args.selfTest) { selfTest(); return; }
  if (!args.input) { printHelp(); process.exit(1); }

  const absInput = path.resolve(args.input);
  if (!fs.existsSync(absInput)) throw new Error(`Input file not found: ${absInput}`);
  const chromeBin = findChrome(args.chrome);

  let pageUrl = pathToFileURL(absInput).href;
  if (args.query) pageUrl += `?${args.query}`;

  const chrome = await launchChromium(chromeBin, args.width, args.height);
  const cdp = new CDPClient(chrome.wsUrl);

  try {
    await cdp.connect();
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: args.width,
      height: args.height,
      deviceScaleFactor: 1,
      mobile: false
    });
    await cdp.send('Page.navigate', { url: pageUrl });
    await new Promise((r) => setTimeout(r, 400));

    // Wait for fonts and window.__MOTION contract
    const readyExpr = `(async () => {
      if (document.fonts && document.fonts.ready) await document.fonts.ready;
      if (!window.__MOTION || typeof window.__MOTION.seek !== 'function') {
        throw new Error('Scene must expose window.__MOTION.seek(t)');
      }
      return {
        duration: Number(window.__MOTION.duration || 10),
        width: Number(window.__MOTION.width || ${args.width}),
        height: Number(window.__MOTION.height || ${args.height})
      };
    })()`;
    const evalRes = await cdp.send('Runtime.evaluate', {
      expression: readyExpr,
      awaitPromise: true,
      returnByValue: true
    });
    if (evalRes.exceptionDetails) {
      throw new Error(evalRes.exceptionDetails.text || 'Scene initialization failed');
    }
    const meta = evalRes.result.value;
    const duration = Number.isFinite(args.duration) ? args.duration : meta.duration;

    async function captureAt(t) {
      await cdp.send('Runtime.evaluate', {
        expression: `window.__MOTION.seek(${t.toFixed(6)});`,
        returnByValue: true
      });
      // Two rAF ticks ensure Chromium commits layout & paint before screenshot
      await cdp.send('Runtime.evaluate', {
        expression: 'new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))',
        awaitPromise: true
      });
      const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
      return Buffer.from(shot.data, 'base64');
    }

    if (args.contactSheet) {
      const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-sheet-'));
      try {
        const count = 12;
        for (let i = 0; i < count; i++) {
          const t = count === 1 ? 0 : (i / (count - 1)) * Math.max(0.01, duration - 0.05);
          const png = await captureAt(t);
          fs.writeFileSync(path.join(tmpDir, `f_${String(i).padStart(2, '0')}.png`), png);
        }
        fs.mkdirSync(path.dirname(path.resolve(args.contactSheet)), { recursive: true });
        await runFfmpeg([
          '-y', '-framerate', '1',
          '-i', path.join(tmpDir, 'f_%02d.png'),
          '-vf', 'scale=640:-1,tile=4x3:padding=8:color=0x111111',
          '-frames:v', '1',
          args.contactSheet
        ]);
        console.log(`Contact sheet saved: ${args.contactSheet}`);
      } finally {
        fs.rmSync(tmpDir, { recursive: true, force: true });
      }
      return;
    }

    const totalFrames = Math.max(1, Math.round(duration * args.fps));
    fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });
    const ffArgs = [
      '-y',
      '-f', 'image2pipe',
      '-vcodec', 'png',
      '-framerate', String(args.fps),
      '-i', '-'
    ];
    if (args.audio) {
      ffArgs.push('-i', path.resolve(args.audio));
    }
    ffArgs.push(
      '-c:v', 'libx264',
      '-pix_fmt', 'yuv420p',
      '-r', String(Math.max(args.fps, 15)),
      '-preset', 'medium',
      '-crf', String(args.crf),
      '-movflags', '+faststart'
    );
    if (args.audio) {
      ffArgs.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
    }
    ffArgs.push(args.out);

    const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'ignore', 'pipe'] });
    let ffErr = '';
    ff.stderr.on('data', (d) => (ffErr += d.toString()));
    const ffDone = new Promise((resolve, reject) => {
      ff.on('close', (code) => {
        if (code === 0) resolve();
        else reject(new Error(`ffmpeg exited ${code}:\n${ffErr.slice(-800)}`));
      });
      ff.on('error', reject);
    });

    for (let f = 0; f < totalFrames; f++) {
      const t = f / args.fps;
      const png = await captureAt(t);
      if (!ff.stdin.write(png)) {
        await new Promise((r) => ff.stdin.once('drain', r));
      }
      if ((f + 1) % Math.max(1, args.fps * 5) === 0 || f === totalFrames - 1) {
        process.stdout.write(`\rRendered ${f + 1}/${totalFrames} frames (${((f + 1) / totalFrames * 100).toFixed(0)}%)`);
      }
    }
    process.stdout.write('\n');
    ff.stdin.end();
    await ffDone;
    console.log(`Video rendered: ${args.out} (${duration.toFixed(2)}s @ ${args.fps}fps)`);
  } finally {
    cdp.close();
    chrome.cleanup();
  }
}

main().catch((err) => {
  console.error(`Error: ${err.message}`);
  process.exit(1);
});
