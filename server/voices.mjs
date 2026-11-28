// v0.93 みんなの声（2026-11-29 オーナー「みんなの声というものを募集する … 名前と文字だけ、投稿できるようにする … 改善案は … あなたが管理できるように」）
// 誰でも（ログインなしで）名前と文章だけを送れる。
//   kind 'voice' … 使用感。すぐにアプリの「みんなの声」に表示される（新しい順・最大200件）。
//   kind 'idea'  … 改善してほしいこと。公開しない。Claude（毎日の自動更新）が読み、直したら「声から直したこと」に短く書く。
// 書けないもの：リンク・URL・ドメイン・メールアドレス・@名前・長い数字（電話番号など）。HTML は表示側で文字として扱う（textContent）。
// 迷惑対策：同じ人（IP を秘密の値と合わせて SHA-256 にした短い値。IP そのものは保存しない）から 1時間に3件・1日に8件まで。全体で1日300件まで。隠しの入力欄（hp）に何か入っていたら、受け付けたふりをして捨てる。
//
// KV のキー
//   voices:pub            公開中の使用感の配列 [{id,name,text,at}]（新しい順・最大200件）
//   voice:<id>            使用感の記録（hidden を付けると表示から外れる）
//   idea:<時刻12桁>:<id>   改善案 {id,name,text,at,lang,status:'new'|'seen'|'done'|'skip',note}
//   ideas:done            声から直したこと [{note,at,ver}]（公開。Claude が書く。最大30件）
//   vrl:<hash>:<時>・vrd:<hash>:<日>・vday:<日>   送信数の数え（期限つき）
// 経路
//   GET  /voices                      {ok, items, done, ideas:{received,done}}
//   POST /voices                      {kind, name, text, hp?, lang?}
//   GET  /admin/voices                管理者：使用感（隠したものも）と改善案の全部
//   POST /admin/voices/<id>/hide      管理者：使用感を表示から外す（{hidden:false} で戻す）
//   POST /admin/ideas/<id>            管理者：{status, note, ver}。status 'done' かつ note があれば「声から直したこと」に足す
import { verifyAdmin } from './recordings.mjs';

export const VOICE_LIMITS = { name: 24, text: 400, minText: 4, perHour: 3, perDay: 8, globalPerDay: 300, pub: 200, done: 30 };
const enc = new TextEncoder();
const out = (obj, status, h) => new Response(JSON.stringify(obj), { status: status || 200, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...(h || {}) } });
function corsFor(env, req) {
  const origin = req.headers.get('Origin') || '';
  const allow = String(env.ALLOWED_ORIGINS || (env.APP_URL ? new URL(env.APP_URL).origin : '')).split(',').map(s => s.trim()).filter(Boolean);
  if (env.TEST_ORIGIN) allow.push(env.TEST_ORIGIN);
  return allow.includes(origin) ? { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type, X-Saww-Admin', 'Access-Control-Max-Age': '600', Vary: 'Origin' } : {};
}
// 文字の整え：NFKC（全角の英数字・記号を半角に）、制御文字を消す、空白を詰める
export const tidy = (v, n) => String(v == null ? '' : v).normalize('NFKC').replace(/[\u0000-\u0009\u000b-\u001f\u007f​-‏‪-‮⁠-⁯﻿]/g, '').replace(/[ \t　]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim().slice(0, n);
const TLD = 'com|net|org|jp|io|co|me|ly|gg|app|dev|xyz|info|biz|tv|link|site|online|shop|store|page|fm|to|cc|us|uk|de|fr|cn|kr|ru|in|ai|be|gl|sh|tk|top|club|live|work|world|blog|art|news|ink|asia|tokyo';
const LINKY = new RegExp('(https?|ftp|ttps?)\\s*:|:\\s*/\\s*/|www\\s*\\.|[a-z0-9-](\\.|。|．)(' + TLD + ')\\b|[a-z0-9-]\\s*(\\(dot\\)|\\[dot\\]| dot |ドット|どっと)\\s*(' + TLD + ')\\b|\\[\\s*url|<\\s*a\\s|@\\s*[a-z0-9_.]{2,}|[a-z0-9._%+-]+\\s*@\\s*[a-z0-9.-]+|\\b(line|discord|telegram|whatsapp|wechat)\\s*(id\\b|:)|bit\\s*\\.\\s*ly', 'i');
export const hasLink = s => LINKY.test(String(s).normalize('NFKC'));
export const hasLongDigits = s => /(\d[\s-]?){10,}/.test(String(s).normalize('NFKC'));
const BAD = ['死ね', 'しね', '殺す', 'ころす', 'kill yourself', 'kys'];
export const hasBad = s => { const t = String(s).normalize('NFKC').toLowerCase(); return BAD.some(w => t.includes(w)); };
async function hashIp(req, env) {
  const ip = req.headers.get('CF-Connecting-IP') || req.headers.get('X-Forwarded-For') || 'none';
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode((env.MAGIC_SECRET || 'saww') + '|voices|' + ip)));
  return Array.from(d.slice(0, 10), b => b.toString(16).padStart(2, '0')).join('');
}
const dayJST = (t = Date.now()) => new Date(t + 9 * 3600e3).toISOString().slice(0, 10);
const hourJST = (t = Date.now()) => new Date(t + 9 * 3600e3).toISOString().slice(0, 13);
async function getJSON(env, k, d) { const v = await env.SAWW_KV.get(k); if (!v) return d; try { return JSON.parse(v); } catch (e) { return d; } }
async function bump(env, k, ttl) { const n = Number(await env.SAWW_KV.get(k)) || 0; await env.SAWW_KV.put(k, String(n + 1), { expirationTtl: ttl }); return n + 1; }
async function listAll(env, prefix) { const keys = []; let cursor; do { const r = await env.SAWW_KV.list({ prefix, cursor }); keys.push(...r.keys); cursor = r.list_complete ? null : r.cursor; } while (cursor); return keys; }

export async function voicesRoute(req, env) {
  const url = new URL(req.url), path = url.pathname;
  if (!(path === '/voices' || path.startsWith('/admin/voices') || path.startsWith('/admin/ideas'))) return null;
  const h = corsFor(env, req);
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: h });

  if (path === '/voices' && req.method === 'GET') {
    const items = (await getJSON(env, 'voices:pub', [])).slice(0, 60);
    const done = (await getJSON(env, 'ideas:done', [])).slice(0, 12);
    const stat = await getJSON(env, 'ideas:stat', { received: 0, done: 0 });
    return out({ ok: true, items, done, ideas: stat }, 200, { ...h, 'Cache-Control': 'public, max-age=30' });
  }

  if (path === '/voices' && req.method === 'POST') {
    let b = {}; try { b = await req.json(); } catch (e) { return out({ ok: false, error: 'body' }, 400, h); }
    const kind = b.kind === 'idea' ? 'idea' : b.kind === 'voice' ? 'voice' : '';
    const name = tidy(b.name, VOICE_LIMITS.name).replace(/\n/g, ' '), text = tidy(b.text, VOICE_LIMITS.text);
    if (!kind) return out({ ok: false, error: 'kind' }, 400, h);
    if (b.hp) return out({ ok: true, kind }, 200, h); // 機械の送信：受け付けたふりをする
    if (!name) return out({ ok: false, error: 'name' }, 400, h);
    if ([...text].length < VOICE_LIMITS.minText) return out({ ok: false, error: 'short' }, 400, h);
    if (String(b.name || '').length > VOICE_LIMITS.name * 2 || String(b.text || '').length > VOICE_LIMITS.text * 2) return out({ ok: false, error: 'long' }, 400, h);
    if (hasLink(name) || hasLink(text)) return out({ ok: false, error: 'link' }, 400, h);
    if (hasLongDigits(name) || hasLongDigits(text)) return out({ ok: false, error: 'digits' }, 400, h);
    if (hasBad(name) || hasBad(text)) return out({ ok: false, error: 'words' }, 400, h);
    const who = await hashIp(req, env), now = Date.now();
    const hk = 'vrl:' + who + ':' + hourJST(now), dk = 'vrd:' + who + ':' + dayJST(now), gk = 'vday:' + dayJST(now);
    const [nh, nd, ng] = [Number(await env.SAWW_KV.get(hk)) || 0, Number(await env.SAWW_KV.get(dk)) || 0, Number(await env.SAWW_KV.get(gk)) || 0];
    if (nh >= VOICE_LIMITS.perHour || nd >= VOICE_LIMITS.perDay || ng >= VOICE_LIMITS.globalPerDay) return out({ ok: false, error: 'limit' }, 429, h);
    await bump(env, hk, 3700); await bump(env, dk, 90000); await bump(env, gk, 90000);
    const id = now.toString(36) + Math.random().toString(36).slice(2, 8), at = Math.floor(now / 1000), lang = tidy(b.lang, 8);
    if (kind === 'voice') {
      const pub = await getJSON(env, 'voices:pub', []);
      if (pub.some(x => x.text === text && x.name === name)) return out({ ok: true, kind, id: pub.find(x => x.text === text).id, dup: true }, 200, h);
      const rec = { id, name, text, at };
      await env.SAWW_KV.put('voice:' + id, JSON.stringify({ ...rec, lang, who }));
      pub.unshift(rec);
      await env.SAWW_KV.put('voices:pub', JSON.stringify(pub.slice(0, VOICE_LIMITS.pub)));
      return out({ ok: true, kind, id, item: rec }, 200, h);
    }
    await env.SAWW_KV.put('idea:' + String(at).padStart(12, '0') + ':' + id, JSON.stringify({ id, name, text, at, lang, status: 'new', note: '' }), { metadata: { status: 'new' } });
    const stat = await getJSON(env, 'ideas:stat', { received: 0, done: 0 });
    stat.received = (stat.received || 0) + 1;
    await env.SAWW_KV.put('ideas:stat', JSON.stringify(stat));
    return out({ ok: true, kind, id }, 200, h);
  }

  if (path.startsWith('/admin/')) {
    if (!(await verifyAdmin(req, env))) return out({ ok: false, error: 'admin' }, 401, h);
    if (path === '/admin/voices' && req.method === 'GET') {
      const vk = await listAll(env, 'voice:'), ik = await listAll(env, 'idea:');
      const voices = [], ideas = [];
      for (const k of vk.slice(-300)) { const v = await getJSON(env, k.name, null); if (v) voices.push(v); }
      for (const k of ik.slice(-300)) { const v = await getJSON(env, k.name, null); if (v) ideas.push({ key: k.name, ...v }); }
      voices.sort((a, b) => b.at - a.at); ideas.sort((a, b) => b.at - a.at);
      return out({ ok: true, voices, ideas }, 200, h);
    }
    const m = path.match(/^\/admin\/voices\/([a-z0-9]{6,20})\/hide$/);
    if (m && req.method === 'POST') {
      let b = {}; try { b = await req.json(); } catch (e) {}
      const hide = b.hidden !== false, v = await getJSON(env, 'voice:' + m[1], null);
      if (!v) return out({ ok: false, error: 'not found' }, 404, h);
      v.hidden = hide; await env.SAWW_KV.put('voice:' + m[1], JSON.stringify(v));
      let pub = await getJSON(env, 'voices:pub', []);
      pub = pub.filter(x => x.id !== v.id);
      if (!hide) { pub.push({ id: v.id, name: v.name, text: v.text, at: v.at }); pub.sort((a, b) => b.at - a.at); }
      await env.SAWW_KV.put('voices:pub', JSON.stringify(pub.slice(0, VOICE_LIMITS.pub)));
      return out({ ok: true, id: v.id, hidden: hide }, 200, h);
    }
    const mi = path.match(/^\/admin\/ideas\/([a-z0-9]{6,20})$/);
    if (mi && req.method === 'POST') {
      let b = {}; try { b = await req.json(); } catch (e) {}
      const k = (await listAll(env, 'idea:')).find(x => x.name.endsWith(':' + mi[1]));
      if (!k) return out({ ok: false, error: 'not found' }, 404, h);
      const v = await getJSON(env, k.name, null), st = ['new', 'seen', 'done', 'skip'].includes(b.status) ? b.status : v.status;
      const was = v.status; v.status = st; if (b.note != null) v.note = tidy(b.note, 200);
      await env.SAWW_KV.put(k.name, JSON.stringify(v), { metadata: { status: st } });
      if (st === 'done' && was !== 'done') {
        const stat = await getJSON(env, 'ideas:stat', { received: 0, done: 0 }); stat.done = (stat.done || 0) + 1; await env.SAWW_KV.put('ideas:stat', JSON.stringify(stat));
        if (v.note) { const done = await getJSON(env, 'ideas:done', []); done.unshift({ note: v.note, at: Math.floor(Date.now() / 1000), ver: tidy(b.ver, 12) }); await env.SAWW_KV.put('ideas:done', JSON.stringify(done.slice(0, VOICE_LIMITS.done))); }
      }
      return out({ ok: true, idea: v }, 200, h);
    }
    return null;
  }
  return null;
}
