// みんなの声（server/voices.mjs）のテスト。KV はメモリ。
// 使い方：node server/test_voices.mjs
import worker from './worker.js';
import { hasLink } from './voices.mjs';
const { subtle } = crypto;
const R = {}, fail = []; const ok = (k, c) => { R[k] = !!c; if (!c) fail.push(k) };
const T = () => Math.floor(Date.now() / 1000);
const b64u = b => Buffer.from(b).toString('base64url');
const studio = await subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
const studioPub = await subtle.exportKey('jwk', studio.publicKey);
const AUD = 'https://app.example/';
const kv = new Map();
const KV = {
  get: async k => { const e = kv.get(k); return e ? e.v : null },
  put: async (k, v, o = {}) => { kv.set(k, { v, m: o.metadata, ttl: o.expirationTtl }) },
  delete: async k => kv.delete(k),
  list: async ({ prefix = '', cursor } = {}) => { const keys = [...kv.keys()].filter(k => k.startsWith(prefix)).sort().map(name => ({ name, metadata: kv.get(name).m })); return { keys, list_complete: true } }
};
const env = { SAWW_KV: KV, APP_URL: AUD, ALLOWED_ORIGINS: 'https://app.example', MAGIC_SECRET: 'magic-secret-0123456789',
  STUDIO_PUBLIC_KEY_JWK: JSON.stringify({ kty: 'EC', crv: 'P-256', x: studioPub.x, y: studioPub.y }), STUDIO_AUDIENCES: AUD };
const passHdr = async () => { const body = b64u(JSON.stringify({ role: 'studio-admin', aud: AUD, iat: T(), exp: T() + 600 })); return 'pass.' + body + '.' + b64u(await subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, studio.privateKey, Buffer.from(body))) };
let ipN = 1;
const call = async (method, path, body, { ip, admin } = {}) => { const headers = { Origin: 'https://app.example', 'Content-Type': 'application/json', 'CF-Connecting-IP': ip || '10.0.0.' + (ipN++) }; if (admin) headers['X-Saww-Admin'] = await passHdr();
  const r = await worker.fetch(new Request('https://billing.example' + path, { method, headers, body: body && JSON.stringify(body) }), env); return { status: r.status, body: await r.json(), cors: r.headers.get('Access-Control-Allow-Origin') } };
const post = (b, o) => call('POST', '/voices', b, o);

// 送る：使用感はすぐ見える
let r = await post({ kind: 'voice', name: 'そうた', text: '雨の音にディレイをかけると気持ちいい。' });
ok('voice_ok', r.status === 200 && r.body.ok && r.body.item.name === 'そうた');
r = await call('GET', '/voices');
ok('voice_listed', r.status === 200 && r.body.items.length === 1 && r.body.items[0].text.startsWith('雨の音') && r.cors === 'https://app.example' && !('who' in r.body.items[0]));
// 改善案は公開されない
r = await post({ kind: 'idea', name: 'A', text: 'ルーパーのボタンを大きくしてほしい' });
ok('idea_ok', r.status === 200 && r.body.ok);
r = await call('GET', '/voices');
ok('idea_private', r.body.items.length === 1 && !JSON.stringify(r.body).includes('ルーパーのボタン') && r.body.ideas.received === 1);
// リンク・メール・@・ドメイン・電話番号・長すぎ・空・悪い言葉
const bad = [
  ['link_http', { name: 'x', text: 'see https://example.com now' }], ['link_www', { name: 'x', text: 'www.example.jp を見て' }], ['link_domain', { name: 'x', text: 'example.com で売ってる' }],
  ['link_fullwidth', { name: 'x', text: 'ｈｔｔｐｓ：／／ｅｘａｍｐｌｅ．ｃｏｍ' }], ['link_dot_word', { name: 'x', text: 'example ドット com へ' }], ['mail', { name: 'x', text: 'mail me a.b@example.org ok' }],
  ['handle', { name: 'x', text: 'follow @someone_here' }], ['link_in_name', { name: 'site.com', text: 'とても良いアプリです' }], ['phone', { name: 'x', text: '電話 090-1234-5678 まで' }],
  ['short', { name: 'x', text: 'あ' }], ['noname', { name: '', text: 'とても良いアプリです' }], ['words', { name: 'x', text: 'しね、つまらない' }], ['kind', { kind: 'spam', name: 'x', text: 'とても良いアプリです' }]];
for (const [k, b] of bad) { const q = await post({ kind: 'voice', ...b }); ok('reject_' + k, q.status === 400 && !q.body.ok) }
ok('ordinary_dot_ok', !hasLink('音が良い。com の話ではない') && !hasLink('v0.92 になって良くなった') && !hasLink('3.5秒のディレイ')&&!hasLink('I love it. to be honest')&&!hasLink('so calm. me and my cat')&&!hasLink('the timeline: nice')&&hasLink('LINE ID: abc'));
// 長さは切りそろえる（名前24文字・本文400文字）
r = await post({ kind: 'voice', name: 'あ'.repeat(30), text: 'い'.repeat(450) });
ok('clip', r.status === 200 && r.body.item.name.length === 24 && r.body.item.text.length === 400);
// 隠しの入力欄：受け付けたふりで捨てる
const before = (await call('GET', '/voices')).body.items.length;
r = await post({ kind: 'voice', name: 'bot', text: 'buy cheap things here', hp: 'x' });
ok('honeypot', r.status === 200 && r.body.ok && (await call('GET', '/voices')).body.items.length === before);
// 同じ人：1時間に3件まで
const same = { ip: '192.0.2.7' }; const st = [];
for (let i = 0; i < 4; i++) st.push((await post({ kind: 'voice', name: 'B', text: '良い音ですね その' + i }, same)).status);
ok('rate_limit', st.join() === '200,200,200,429');
ok('ip_not_stored', ![...kv.values()].some(e => String(e.v).includes('192.0.2.7')) && ![...kv.keys()].some(k => k.includes('192.0.2.7')));
// 同じ内容の二重送信は1件
await post({ kind: 'voice', name: 'C', text: '二重に押してしまった' }); await post({ kind: 'voice', name: 'C', text: '二重に押してしまった' });
ok('dedupe', (await call('GET', '/voices')).body.items.filter(x => x.text === '二重に押してしまった').length === 1);
// 管理者：一覧・隠す・戻す・改善案を「直した」にする
ok('admin_needs_pass', (await call('GET', '/admin/voices')).status === 401);
r = await call('GET', '/admin/voices', null, { admin: true });
ok('admin_list', r.status === 200 && r.body.ideas.length === 1 && r.body.voices.length >= 5);
const vid = (await call('GET', '/voices')).body.items.find(x => x.name === 'そうた').id;
await call('POST', '/admin/voices/' + vid + '/hide', {}, { admin: true });
ok('hide', !(await call('GET', '/voices')).body.items.some(x => x.id === vid));
await call('POST', '/admin/voices/' + vid + '/hide', { hidden: false }, { admin: true });
ok('unhide', (await call('GET', '/voices')).body.items.some(x => x.id === vid));
const iid = r.body.ideas[0].id;
r = await call('POST', '/admin/ideas/' + iid, { status: 'done', note: 'ルーパーのボタンを大きくしました', ver: 'v0.94' }, { admin: true });
const pubv = (await call('GET', '/voices')).body;
ok('idea_done', r.status === 200 && pubv.done[0].note === 'ルーパーのボタンを大きくしました' && pubv.ideas.done === 1 && pubv.done[0].ver === 'v0.94');
// 他の経路を壊していない
ok('root_still_ok', (await worker.fetch(new Request('https://billing.example/'), env)).status === 200);
console.log(JSON.stringify(R, null, 1)); console.log(fail.length ? 'FAIL: ' + fail.join(', ') : 'ALL PASS'); process.exit(fail.length ? 1 : 0);
