// v0.93 みんなの声 — 名前と文章だけを送れる。使用感は横に流れる帯に表示、改善案は公開せず開発（Claude の毎日の自動更新）に届く。
// 課金サーバーの /voices（server/voices.mjs）。サーバーが答えない間は、欄ごと出さない。
// 投稿の中身（名前・本文）は利用者が書いたものなので、翻訳しない（data-i18n-skip）・文字として入れる（textContent）。
(()=>{'use strict';
const $=id=>document.getElementById(id),api=p=>BILL.apiBase.replace(/\/$/,'')+p;
const el=(t,cls,txt)=>{const n=document.createElement(t);if(cls)n.className=cls;if(txt!=null)n.textContent=txt;return n};
const ERR={link:'リンク・URL・メールアドレス・@名前は書けません。',digits:'電話番号などの長い数字は書けません。',words:'人を傷つける言葉は送れません。',short:'もう少し書いてください（4文字以上）。',name:'名前を入れてください（ニックネームで構いません）。',limit:'送れる回数の上限です。少し時間をおいてください。',long:'長すぎます。'};
const LINKISH=/(https?\s*:|:\s*\/\s*\/|www\s*\.|[a-z0-9-][.。．](com|net|org|jp|io|co|me|ly|app|dev|xyz|info|site|shop)\b|[a-z0-9._%+-]+\s*@\s*[a-z0-9.-]+|@\s*[a-z0-9_.]{2,})/i;
let kind='voice',data=null,drift=0,paused=false,busy=false;
const fmtDate=t=>{const d=new Date(t*1000);return d.getFullYear()+'/'+String(d.getMonth()+1).padStart(2,'0')+'/'+String(d.getDate()).padStart(2,'0')};
function card(v){const c=el('figure','voiceCard');c.setAttribute('role','listitem');const q=el('blockquote','voiceText',v.text);q.dataset.i18nSkip='';const f=el('figcaption','voiceWho');const n=el('span','voiceName',v.name);n.dataset.i18nSkip='';const d=el('span','voiceDate',fmtDate(v.at));d.dataset.i18nSkip='';f.append(n,d);c.append(q,f);return c}
function render(){const sec=$('voicesSection');if(!sec||!data)return;sec.hidden=false;const tr=$('voicesTrack');tr.textContent='';for(const v of data.items)tr.append(card(v));$('voicesEmpty').hidden=data.items.length>0;tr.hidden=!data.items.length;
 const dn=$('voicesDone'),dl=$('voicesDoneList');dl.textContent='';for(const x of data.done||[]){const li=el('li');const s=el('span',null,x.note);s.dataset.i18nSkip='';const m=el('span','micro',' '+fmtDate(x.at)+(x.ver?' · '+x.ver:''));m.dataset.i18nSkip='';li.append(s,m);dl.append(li)}dn.hidden=!(data.done&&data.done.length)}
// 自動テスト（webdriver）の中では、テスト用の課金設定に宛先（apiBase）がある時だけ本物の代わりのサーバーへ問い合わせる（本番のサーバーに触らない）
const testOnly=()=>{try{return navigator.webdriver&&!(JSON.parse(localStorage.getItem('saww.billingTest')||'null')||{}).apiBase}catch(e){return !!navigator.webdriver}};
async function load(){if(!BILL.apiBase||testOnly())return null;try{const r=await fetch(api('/voices'));const j=await r.json().catch(()=>({}));if(!r.ok||!j.ok)return null;data=j;render();return j}catch(e){return null}}
function setKind(k){kind=k;for(const b of document.querySelectorAll('.voiceKind'))b.setAttribute('aria-pressed',String(b.dataset.kind===k));$('voiceHintVoice').hidden=k!=='voice';$('voiceHintIdea').hidden=k!=='idea';$('voiceSend').textContent=k==='voice'?'声を送る':'改善案を送る'}
const say=t=>{const m=$('voiceMsg');m.textContent='';m.append(document.createTextNode(t))};
function count(){const t=$('voiceText').value;const c=$('voiceCount');c.textContent=[...t].length+' / 400'}
async function send(){if(busy)return;const name=$('voiceName').value.trim(),text=$('voiceText').value.trim();
 if(!name)return say(ERR.name);if([...text].length<4)return say(ERR.short);if(LINKISH.test((name+' '+text).normalize('NFKC')))return say(ERR.link);
 busy=true;$('voiceSend').disabled=true;say('送っています…');
 try{const r=await fetch(api('/voices'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind,name,text,hp:$('voiceHp').value,lang:document.documentElement.lang||''})});const j=await r.json().catch(()=>({}));
  if(r.ok&&j.ok){$('voiceText').value='';count();if(kind==='voice'){say('ありがとうございます。みんなの声に載りました。');if(j.item&&data&&!j.dup){data.items.unshift(j.item);render();$('voicesTrack').scrollLeft=0}else load()}else say('ありがとうございます。開発に届きました。直したら「声から直したこと」に載せます。')}
  else say(ERR[j.error]||'送れませんでした。')}catch(e){say('送れませんでした。電波を確かめてください。')}
 busy=false;$('voiceSend').disabled=false}
// 横にゆっくり流れる（触っている間・読んでいる間・動きを減らす設定の時は止まる）
function tick(){const tr=$('voicesTrack');if(tr&&!paused&&!tr.hidden&&tr.scrollWidth>tr.clientWidth+4&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&document.visibilityState==='visible'){drift+=.35;if(drift>=1){const s=Math.floor(drift);drift-=s;if(tr.scrollLeft+tr.clientWidth>=tr.scrollWidth-2){paused=true;setTimeout(()=>{tr.scrollTo({left:0,behavior:'smooth'});setTimeout(()=>{paused=false},1600)},2500)}else tr.scrollLeft+=s}}requestAnimationFrame(tick)}
function wire(){const s=$('voiceSend');if(!s||s.dataset.w)return;s.dataset.w='1';s.onclick=send;for(const b of document.querySelectorAll('.voiceKind'))b.onclick=()=>setKind(b.dataset.kind);$('voiceText').addEventListener('input',count);
 const tr=$('voicesTrack');const stop=()=>{paused=true},go=()=>{paused=false};for(const e of ['pointerenter','focusin','touchstart'])tr.addEventListener(e,stop,{passive:true});for(const e of ['pointerleave','focusout'])tr.addEventListener(e,go);tr.addEventListener('touchend',()=>setTimeout(go,4000),{passive:true});
 setKind('voice');count();requestAnimationFrame(tick)}
document.addEventListener('saww:lang',()=>setTimeout(()=>{render();setKind(kind)},0));
// 読み込みは、ページの下の方（この欄の手前）まで来た時だけ（最初の表示を軽くする）
const boot=()=>{wire();const sn=$('voicesSentinel');if(sn&&'IntersectionObserver' in window){const io=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){io.disconnect();load()}},{rootMargin:'800px 0px'});io.observe(sn)}else load();setInterval(()=>{if(document.visibilityState==='visible'&&data)load()},180000)};if(document.readyState==='complete')setTimeout(boot,0);else window.addEventListener('load',()=>setTimeout(boot,0));
window.__voices={load,send,setKind,state:()=>data};
})();
