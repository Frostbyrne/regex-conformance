'use strict';
// V8 irregexp harness. argv[2] = "u" or "v" selects which Unicode-mode flag this impl accepts.
// Protocol: ../../../PROTOCOL.md.  Offsets converted from UTF-16 units to code points.
// fullmatch: JS has no fullmatch API. The raw pattern is compiled first (errors reported from it), then
// a sticky (y) regex `(?:re)(?![\s\S])` anchored at lastIndex 0 gives full-match-with-backtracking semantics
// independent of the m flag.
const readline = require('readline');
const MODE = process.argv[2] === 'v' ? 'v' : 'u';
const ALLOWED = new Set(['i', 'm', 's', MODE]);
const impl = `node-${process.versions.node} V8 ${process.versions.v8} irregexp (${MODE} flag; ICU ${process.versions.icu}; Unicode ${process.versions.unicode}.0)`;

function cpIndexer(s) {
  // map UTF-16 index -> code point index
  const map = new Int32Array(s.length + 1);
  let cp = 0;
  for (let i = 0; i < s.length; i++) {
    map[i] = cp;
    const c = s.charCodeAt(i);
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < s.length) {
      const d = s.charCodeAt(i + 1);
      if (d >= 0xdc00 && d <= 0xdfff) { map[i + 1] = cp; i++; }
    }
    cp++;
  }
  map[s.length] = cp;
  return (i) => map[i];
}

function run(c) {
  let fl = '';
  for (const f of c.flags || []) {
    if (!ALLOWED.has(f)) return 'err:unsupported flag ' + f;
    if (!fl.includes(f)) fl += f;
  }
  let re;
  try {
    re = new RegExp(c.re, fl);
  } catch (e) {
    return 'err:compile:' + String(e.message).slice(0, 200);
  }
  const s = c.s, mode = c.mode || 'search';
  try {
    const ms = [];
    if (mode === 'fullmatch') {
      const fre = new RegExp('(?:' + c.re + ')(?![\\s\\S])', fl + 'yd');
      fre.lastIndex = 0;
      const m = fre.exec(s);
      if (m) ms.push(m);
    } else if (mode === 'findall') {
      const g = new RegExp(c.re, fl + 'gd');
      let m;
      while ((m = g.exec(s)) !== null) {
        ms.push(m);
        if (m[0].length === 0) {
          // advance one code point per PROTOCOL.md (= matchAll AdvanceStringIndex in u/v mode; native non-u
          // matchAll would advance one UTF-16 unit)
          let li = g.lastIndex;
          const ch = s.charCodeAt(li);
          if (ch >= 0xd800 && ch <= 0xdbff && li + 1 < s.length) {
            const d = s.charCodeAt(li + 1);
            g.lastIndex = li + ((d >= 0xdc00 && d <= 0xdfff) ? 2 : 1);
          } else g.lastIndex = li + 1;
          if (li >= s.length) break;
        }
      }
    } else {
      const d = new RegExp(c.re, fl + 'd');
      const m = d.exec(s);
      if (m) ms.push(m);
    }
    const cp = cpIndexer(s);
    const sp = (p) => (p === undefined ? null : [cp(p[0]), cp(p[1])]);
    const out = { m: ms.map((m) => sp(m.indices[0])), groups: [] };
    if (ms.length) {
      const m = ms[0];
      for (let k = 1; k < m.indices.length; k++) out.groups.push(sp(m.indices[k]));
    }
    return out;
  } catch (e) {
    return 'err:runtime:' + String(e && e.message).slice(0, 200);
  }
}

// Run every case inside a vm context with a timeout: V8 services the termination interrupt inside irregexp
// backtracking, so a runaway match becomes "err:timeout" instead of hanging the batch.
const vm = require('vm');
const TIMEOUT_MS = Number(process.env.RX_TIMEOUT_MS || 10000);
const ctx = vm.createContext({});
vm.runInContext(cpIndexer.toString() + '\n' + run.toString() + '\nvar ALLOWED = new Set(' +
  JSON.stringify([...ALLOWED]) + ');', ctx);
const script = new vm.Script('run(__c)');
function runCase(c) {
  ctx.__c = c;
  try {
    return script.runInContext(ctx, { timeout: TIMEOUT_MS });
  } catch (e) {
    if (e && e.code === 'ERR_SCRIPT_EXECUTION_TIMEOUT') return 'err:timeout';
    return 'err:runtime:harness:' + String(e && e.message).slice(0, 200);
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity, terminal: false });
rl.on('line', (line) => {
  line = line.trim();
  if (!line) return;
  let resp;
  try {
    const req = JSON.parse(line);
    if (req.op === 'info') resp = { impl, flags: [...ALLOWED].sort() };
    else if (req.op === 'match') resp = { r: (req.cases || []).map(runCase) };
    else resp = { error: 'unknown op' };
  } catch (e) {
    resp = { error: 'bad json: ' + e.message };
  }
  // process.stdout is synchronous for pipes and files on Linux => flushed per line
  process.stdout.write(JSON.stringify(resp) + '\n');
});
