#!/usr/bin/env node
// open-backlink-checker for Node.js 18+, zero dependencies. Same commands as check_authority.py:
//   node check-authority.mjs authority stripe.com notion.so [--offline-sample] [--json]
//   node check-authority.mjs backlinks stripe.com [--limit 50]
//   node check-authority.mjs anchors stripe.com [--limit 50]
//   node check-authority.mjs site-intel stripe.com
//   node check-authority.mjs badge stripe.com [--format markdown|html|url]
// Live calls read SPECSTREAM_API_KEY. Free $2 credit, no card: https://specstream.ai/workspace
import { readFileSync, realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const API = process.env.SPECSTREAM_API_BASE || 'https://api.specstream.ai/v1';
const BADGE = 'https://api.specstream.ai/v1/badge/authority';
const CHECKER = 'https://specstream.ai/tools/backlink-checker';

export function cleanDomain(raw) {
  let t = String(raw || '').trim().toLowerCase();
  if (!t.includes('://')) t = 'http://' + t;
  let host;
  try { host = new URL(t).hostname.replace(/^www\./, '').replace(/\.$/, ''); } catch { host = ''; }
  if (!/^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/.test(host)) throw new Error(`not a domain: ${raw}`);
  return host;
}

export function loadSample() {
  const path = join(dirname(fileURLToPath(import.meta.url)), 'sample_top_500.csv');
  const [, ...lines] = readFileSync(path, 'utf8').trim().split('\n');
  return new Map(lines.map((l) => {
    const [domain, rank, raw, da, country] = l.split(',');
    return [domain, { domain, known: true, domain_authority: Number(da), global_rank: Number(rank), authority_raw: Number(raw), country: country || null, source: 'offline-sample' }];
  }));
}

export function badgeSnippet(domain, format = 'markdown') {
  const d = cleanDomain(domain);
  const img = `${BADGE}?domain=${d}`;
  const link = `${CHECKER}?domain=${d}`;
  if (format === 'html') return `<a href="${link}"><img src="${img}" alt="SpecStream DA"></a>`;
  if (format === 'url') return img;
  return `[![SpecStream DA](${img})](${link})`;
}

async function get(path, params) {
  const key = process.env.SPECSTREAM_API_KEY;
  if (!key) throw new Error('no API key: set SPECSTREAM_API_KEY (free $2 credit, no card: https://specstream.ai/workspace), or try --offline-sample');
  const res = await fetch(`${API}${path}?${new URLSearchParams(params)}`, {
    headers: { Authorization: `Bearer ${key}`, Accept: 'application/json', 'User-Agent': 'open-backlink-checker/1.0.0' },
  });
  if (!res.ok) throw new Error(`HTTP ${res.status} on ${path}: ${(await res.text()).slice(0, 300)}`);
  const body = await res.json();
  return body.data ?? body;
}

async function main(argv) {
  const flags = new Map();
  const pos = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--offline-sample' || a === '--json') flags.set(a, true);
    else if (a.startsWith('--')) flags.set(a, argv[++i]);
    else pos.push(a);
  }
  const [cmd, ...args] = pos;
  const limit = flags.get('--limit') || 50;
  if (cmd === 'authority') {
    const domains = [...new Set(args.map(cleanDomain))];
    let rows;
    if (flags.get('--offline-sample')) {
      const s = loadSample();
      rows = domains.map((d) => s.get(d) || { domain: d, known: false, domain_authority: null, global_rank: null, source: 'offline-sample' });
    } else {
      rows = [];
      for (let i = 0; i < domains.length; i += 100) {
        const data = await get('/authority', { domains: domains.slice(i, i + 100).join(',') });
        rows.push(...(data.results || []).map((r) => ({ ...r, source: 'live' })));
      }
    }
    if (flags.get('--json')) console.log(JSON.stringify(rows, null, 2));
    else console.table(rows.map((r) => ({ domain: r.domain, DA: r.known ? r.domain_authority : '-', rank: r.global_rank || '-', source: r.source })));
  } else if (cmd === 'backlinks' || cmd === 'anchors') {
    console.log(JSON.stringify(await get(`/${cmd}`, { target: cleanDomain(args[0]), limit }), null, 2));
  } else if (cmd === 'site-intel') {
    console.log(JSON.stringify(await get('/site-intel', { domain: cleanDomain(args[0]) }), null, 2));
  } else if (cmd === 'badge') {
    console.log(badgeSnippet(args[0], flags.get('--format')));
  } else {
    console.log('usage: node check-authority.mjs authority|backlinks|anchors|site-intel|badge <domain...> [--offline-sample] [--json]');
    return cmd ? 1 : 0;
  }
  return 0;
}

if (process.argv[1] && realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1])) {
  main(process.argv.slice(2)).then((c) => process.exit(c), (e) => { console.error(`error: ${e.message}`); process.exit(1); });
}
