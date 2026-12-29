#!/usr/bin/env node
/**
 * larpmax Visual & Motion De-Slop Linter (MIT, zero deps)
 * Adapted from Motion Craft deslop-scan.mjs with Mayer Coherence, subtitle-width, and 6-line code block gates.
 */
import fs from 'node:fs';
import assert from 'node:assert/strict';

const RULES = [
  { id: 'S1', mode: 'PURGE', re: /\b(slide|step|part)\s*[:.\-]?\s*\d+\b|\b\d+\s*(of|\/)\s*\d+\b/i, msg: 'Progress/stepper counter on canvas' },
  { id: 'S2', mode: 'PURGE', re: /\b(chapter|tip|principle)\s*#?\s*\d+\b/i, msg: 'Meta-label / administrative tag' },
  { id: 'S3', mode: 'PURGE', re: /watermark|sfx-label/i, msg: 'Production chrome / watermark inside export' },
  { id: 'S7', mode: 'PURGE', re: /timing-function\s*:\s*linear|animation\s*:[^;]*\blinear\b/i, msg: 'Linear animation timing' },
  { id: 'S8', mode: 'PURGE', re: /\b(whoosh|swoosh|cartoon-pop|applause|laugh-track)\b/i, msg: 'Banned cheap SFX' },
  { id: 'S9', mode: 'PURGE', re: /\b(eq-bars|fake-waveform|spectrum-visualizer)\b/i, msg: 'Fake audio meter / visualizer' },
  { id: 'S14', mode: 'PURGE', re: /feTurbulence/i, msg: 'Heavy per-frame SVG filter (S14 render perf)' }
];

const SUBTITLE_RE = /data-subtitle="([^"]+)"|"subtitle"\s*:\s*"([^"]+)"/g;
const CODE_TAG_RE = /<(pre|code)\b[^>]*>([\s\S]*?)<\/\1>/gi;

export function scanText(text, filename = 'input') {
  const findings = [];
  const lines = text.split(/\r?\n/);

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    for (const r of RULES) {
      if (r.re.test(line)) {
        findings.push({
          id: r.id,
          mode: r.mode,
          location: `${filename}:${i + 1}`,
          msg: r.msg,
          snippet: line.trim().slice(0, 90)
        });
      }
    }
    SUBTITLE_RE.lastIndex = 0;
    let m;
    while ((m = SUBTITLE_RE.exec(line)) !== null) {
      const sub = m[1] || m[2] || '';
      if (sub.length > 48) {
        findings.push({
          id: 'M-SUB',
          mode: 'PURGE',
          location: `${filename}:${i + 1}`,
          msg: `Subtitle exceeds 48-char Mayer limit (${sub.length} chars)`,
          snippet: sub.slice(0, 60)
        });
      }
    }
  }

  // M-CODE: enforce <= 6 lines inside any <pre> or <code> block
  CODE_TAG_RE.lastIndex = 0;
  let cm;
  while ((cm = CODE_TAG_RE.exec(text)) !== null) {
    const bodyLines = cm[2].trim().split(/\r?\n/).filter((l) => l.trim().length > 0);
    if (bodyLines.length > 6) {
      const lineNo = text.slice(0, cm.index).split(/\r?\n/).length;
      findings.push({
        id: 'M-CODE',
        mode: 'PURGE',
        location: `${filename}:${lineNo}`,
        msg: `Code block exceeds 6-line Mayer Code Lens limit (${bodyLines.length} lines)`,
        snippet: bodyLines[0].trim().slice(0, 90)
      });
    }
  }

  return {
    verdict: findings.length === 0 ? 'CLEAN' : 'PURGE_REQUIRED',
    count: findings.length,
    findings
  };
}

function runSelfTest() {
  const clean = scanText('<div data-subtitle="Trace one payload end to end.">OK</div><pre>a\nb\nc</pre>', 'clean.html');
  assert.equal(clean.verdict, 'CLEAN');

  const dirty = scanText(
    '<div>STEP 01</div>' +
      '<div data-subtitle="This subtitle is deliberately way longer than forty eight characters."></div>' +
      '<pre>l1\nl2\nl3\nl4\nl5\nl6\nl7</pre>',
    'dirty.html'
  );
  assert.equal(dirty.verdict, 'PURGE_REQUIRED');
  assert.ok(dirty.findings.some((f) => f.id === 'S1'));
  assert.ok(dirty.findings.some((f) => f.id === 'M-SUB'));
  assert.ok(dirty.findings.some((f) => f.id === 'M-CODE'));
  console.log('deslop_scan.mjs self-test passed.');
}

const arg = process.argv[2];
if (arg === '--self-test') {
  runSelfTest();
} else if (arg && arg !== '--help') {
  const res = scanText(fs.readFileSync(arg, 'utf8'), arg);
  console.log(JSON.stringify(res, null, 2));
  process.exit(res.verdict === 'CLEAN' ? 0 : 1);
} else {
  console.log('Usage: node scripts/deslop_scan.mjs <file> | --self-test');
}
