// node scripts/render.mjs final | stills | preview | frames 12,300 [--w=540] [--s=16] [--out=dossier]
import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url), { chromium } = require('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), args = process.argv.slice(2), opt = Object.fromEntries(args.filter(a => a.startsWith('--')).map(a => a.slice(2).split('=')));
export const STILLS = [['plan-1-la-ville-vit', 30], ['plan-2-l-extinction', 150], ['plan-3-le-silence', 208], ['plan-4-la-revelation', 336], ['plan-5-la-signature', 449]];
const mode = args[0], cfg = { final: { w: 1080, s: 0, out: 'out/final' }, stills: { w: 1080, s: 64, out: 'previz/images' }, preview: { w: 360, s: 6, out: 'out/preview' }, frames: { w: 540, s: 8, out: 'out/test' } }[mode];
const W = +(opt.w || cfg.w), S = +(opt.s || cfg.s), out = path.resolve(root, opt.out || cfg.out); fs.mkdirSync(out, { recursive: true });
let list = mode === 'stills' ? STILLS.map(([n, f]) => [n, f]) : mode === 'preview' || mode === 'final' ? Array.from({ length: 450 }, (_, i) => [String(i).padStart(4, '0'), i]) : args[1].split(',').map(f => ['f' + f.padStart(3, '0'), +f]);
if (opt.from) list = list.filter(([, f]) => f >= +opt.from && f <= +(opt.to || 449)); if (opt.only) list = list.filter(([n]) => n.includes(opt.only)); if (opt.part) { const [a, b] = opt.part.split('/').map(Number); list = list.filter((_, i) => i % b === a); }
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!p.startsWith(root) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.setHeader('content-type', mime[path.extname(p)] || 'application/octet-stream'); r.end(fs.readFileSync(p)); });
await new Promise(k => srv.listen(0, k));
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), pg = await b.newPage({ viewport: { width: 400, height: 700 } });
pg.on('console', m => { const x = m.text(); if (/GPU stall|GL Driver/.test(x)) return; console.log(x.slice(0, 3000)); if (/Shader Error/.test(x)) process.exit(1); }); pg.on('pageerror', e => { console.log('ERREUR', e.message); process.exit(1); });
await pg.goto(`http://localhost:${srv.address().port}/index.html?w=${W}`); await pg.waitForFunction('window.ready', null, { timeout: 120000 });
const samples = f => S || (f < 285 ? 24 : 40); // plus de sous-images dans la chambre : pénombres et profondeur de champ
let k = 0; for (const [n, f] of list) { const file = path.join(out, n + '.png'); if (mode === 'final' && fs.existsSync(file)) continue; // reprise après interruption
  const r = await pg.evaluate(([f, s]) => shot(f, s), [f, samples(f)]); fs.writeFileSync(file + '.tmp', Buffer.from(r.png, 'base64')); fs.renameSync(file + '.tmp', file); k++; if (!['preview', 'final'].includes(mode) || k % 10 === 1) console.log(n, `image ${f}`, (r.ms / 1000).toFixed(1) + ' s', 'd=' + r.d.toFixed(2), k === 1 ? JSON.stringify(r.info) : ''); }
await b.close(); srv.close();
