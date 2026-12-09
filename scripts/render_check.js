// DOM stub 渲染检查：在 Node 里跑一遍页面脚本，统计书架/主题/速读的渲染结果。
// 用法: node render_check.js "D:/lib/速读平台"
const fs = require('fs');
const path = require('path');

const platform = process.argv[2];
if (!platform) { console.error('缺少平台路径'); process.exit(1); }

function El() {
  return {
    innerHTML: '', textContent: '', style: {}, dataset: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false } },
    appendChild() {}, setAttribute() {}, getAttribute() { return null },
    querySelector() { return null }, querySelectorAll() { return [] },
    addEventListener() {}, removeEventListener() {}, scrollIntoView() {},
    focus() {}, remove() {}, onclick: null, offsetWidth: 300, clientWidth: 300, children: []
  };
}

const els = {};
global.document = {
  getElementById(id) { if (!els[id]) els[id] = El(); return els[id]; },
  querySelector() { return null }, querySelectorAll() { return []; },
  createElement() { return El(); }, createElementNS() { return El(); },
  addEventListener() {}, removeEventListener() {}, body: El(), documentElement: El()
};
const location = { hash: '' };
global.location = location;
global.window = { addEventListener() {}, removeEventListener() {}, location, innerWidth: 1200, innerHeight: 800, scrollTo() {} };
global.history = { replaceState() {}, pushState() {}, back() {} };
let rafN = 0;
global.requestAnimationFrame = f => { if (rafN++ < 8) return f(0); return 0; };

const html = fs.readFileSync(path.join(platform, 'index.html'), 'utf8');
const m = html.match(/<script[^>]*type="application\/json"[^>]*>([\s\S]*?)<\/script>/);
if (!m) { console.error('未找到内嵌 JSON'); process.exit(1); }
const lib = JSON.parse(m[1]);
els['lib-data'] = { textContent: JSON.stringify(lib) };

const blocks = [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)]
  .filter(b => !/application\/json/.test(b[1]) && !/src=/.test(b[1]))
  .map(b => b[2]);
if (!blocks.length) { console.error('未找到页面脚本'); process.exit(1); }
eval(blocks.join('\n;\n'));

const count = (h, re) => (String(h).match(re) || []).length;
let bad = 0;

const cards = count(els['view'].innerHTML, /<article class="card"/g);
const expect = lib.books.length;
console.log(`书架卡片: ${cards} / 期望 ${expect}`);
if (cards !== expect) bad++;

const newBadges = count(els['view'].innerHTML, /new-ribbon/g);
console.log(`NEW 角标: ${newBadges}`);
if (expect > 0 && newBadges !== 1) bad++;

// 每本书的速读首页能否渲染
for (const b of lib.books) {
  location.hash = `#/b/${b.id}/s`;
  route();
  const hit = Object.values(els).some(e => (e.innerHTML || '').includes(b.slides[0].title.slice(0, 8)));
  if (!hit) { console.log(`  ✗ ${b.id} 速读首页未渲染`); bad++; }
}

// 主题详情
location.hash = '#/themes';
route();
const themeItems = count(els['t-themes'].innerHTML, /class="t-item(?:"| )/g)
  || count(els['view'].innerHTML, /class="t-item(?:"| )/g);
console.log(`主题列表项: ${themeItems} / 期望 ${(lib.themes || []).length}`);
if (themeItems !== (lib.themes || []).length) bad++;

const t0 = (lib.themes || [])[0];
if (t0) {
  location.hash = `#/themes/${t0.id}`;
  route();
  const rows = count(els['t-detail'].innerHTML, /t-book-row/g) || count(els['view'].innerHTML, /t-book-row/g);
  console.log(`主题「${t0.name}」书行: ${rows} / 期望 ${t0.books.length}`);
  if (rows !== t0.books.length) bad++;
}

console.log(bad === 0 ? '渲染检查通过' : `渲染检查发现 ${bad} 处异常`);
process.exit(bad === 0 ? 0 : 1);
