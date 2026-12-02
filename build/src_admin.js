// v0.97 管理者を使いやすく（オーナー 2026-12-03「管理者は簡単に管理者モード入って使えるようにする、クオリティ上げる」）
// - 管理者（登録済みの端末・管理者パス）の間は、右下に「⚙ 管理」がいつも出る。押すと管理の画面（引き出し）が開く。Esc・外側で閉じる。
// - 引き出しの中：いまの状態とプランの見え方（従来の adminPanel）・みんなの声と改善案（一覧・既読・直した・対象外・非表示）・録音の審査・運用のリンク。
// - 登録していないブラウザーは、ページの一番下の「管理者」か、URL に ?admin を付けると登録の画面へ（従来の ?setup=device と同じ）。
// - 権限の確かめ方は変えない：端末の証明書（署名）か、署名付きの管理者パス。サーバーの /admin/… も同じ署名で確かめる。
(()=>{'use strict';
const $=id=>document.getElementById(id);
const mk=(t,cls,txt)=>{const n=document.createElement(t);if(cls)n.className=cls;if(txt!=null)n.textContent=txt;return n};
let fab=null,drawer=null,lastAdmin=null;
const fmt=t=>{const d=new Date(t*1000);return d.getFullYear()+'/'+String(d.getMonth()+1).padStart(2,'0')+'/'+String(d.getDate()).padStart(2,'0')+' '+String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')};
const ST={new:['新着','New'],seen:['既読','Seen'],done:['直した','Done'],skip:['対象外','Skipped']};
function voicesPanel(){const box=mk('section','admSec');box.id='admVoices';box.append(mk('h3','adminH',L('みんなの声と改善案','Voices & ideas')));
 const msg=mk('p','micro');msg.setAttribute('role','status');const list=mk('div','admVoiceList');box.append(msg,list);
 const load=async()=>{if(!BILL.apiBase){msg.textContent=L('課金の確認サーバーが設定されていません。','The billing server is not configured.');return}msg.textContent=L('読み込んでいます…','Loading…');
  try{const r=await adminFetch('GET','/admin/voices');const j=await r.json().catch(()=>({}));if(!r.ok||!j.ok){msg.textContent=L('読み込めませんでした（','Could not load (')+r.status+')';return}
   list.textContent='';const ideas=j.ideas||[],voices=j.voices||[];const nNew=ideas.filter(x=>x.status==='new').length;
   msg.textContent=L('改善案 '+ideas.length+' 件（新着 '+nNew+'）・使用感 '+voices.length+' 件','Ideas: '+ideas.length+' ('+nNew+' new) · Voices: '+voices.length);
   const ih=mk('h4','admSub',L('改善案（公開されない）','Ideas (private)'));list.append(ih);
   if(!ideas.length)list.append(mk('p','micro',L('まだありません。','None yet.')));
   for(const x of ideas.slice(0,80)){const c=mk('article','admItem');c.dataset.status=x.status;const h=mk('div','admMeta');const nm=mk('strong',null,x.name);nm.dataset.i18nSkip='';const tm=mk('span','micro',fmt(x.at)+' · ');tm.dataset.i18nSkip='';const st=mk('span','admBadge',L(...ST[x.status]||ST.new));h.append(nm,tm,st);
    const tx=mk('p','admText',x.text);tx.dataset.i18nSkip='';c.append(h,tx);if(x.note){const n=mk('p','micro',L('対応：','Note: ')+x.note);c.append(n)}
    const row=mk('div','buttons admBtns');for(const s of ['seen','done','skip']){if(x.status===s)continue;const b=mk('button',null,L(...ST[s]));b.type='button';b.dataset.act=s;b.onclick=async()=>{let note=x.note||'';if(s==='done'){note=window.prompt(L('「声から直したこと」に載せる1行（空なら載せない）','One line for “Changed thanks to your voices” (leave empty to skip)'),note)||'';}
      b.disabled=true;const r2=await adminFetch('POST','/admin/ideas/'+x.id,{status:s,note,ver:(document.title.match(/v\d+\.\d+/)||[''])[0]});if(r2.ok)load();else{b.disabled=false;msg.textContent=L('変えられませんでした','Could not update')}};row.append(b)}
    c.append(row);list.append(c)}
   list.append(mk('h4','admSub',L('使用感（公開中・新しい順）','Voices (public, newest first)')));
   for(const v of voices.slice(0,80)){const c=mk('article','admItem');c.dataset.hidden=String(!!v.hidden);const h=mk('div','admMeta');const nm=mk('strong',null,v.name);nm.dataset.i18nSkip='';const tm=mk('span','micro',fmt(v.at));tm.dataset.i18nSkip='';h.append(nm,tm);if(v.hidden)h.append(mk('span','admBadge',L('非表示','Hidden')));
    const tx=mk('p','admText',v.text);tx.dataset.i18nSkip='';const b=mk('button',null,v.hidden?L('表示に戻す','Show again'):L('非表示にする','Hide'));b.type='button';
    b.onclick=async()=>{b.disabled=true;const r2=await adminFetch('POST','/admin/voices/'+v.id+'/hide',{hidden:!v.hidden});if(r2.ok)load();else{b.disabled=false;msg.textContent=L('変えられませんでした','Could not update')}};c.append(h,tx,b);list.append(c)}
  }catch(e){msg.textContent=L('読み込めませんでした（通信）','Could not load (network)')}};
 const re=mk('button','admReload',L('読み込み直す','Reload'));re.type='button';re.onclick=load;box.insertBefore(re,msg);load();return box}
function open(){if(!isAdmin())return;close();drawer=mk('div','admDrawer');drawer.id='adminDrawer';drawer.setAttribute('role','dialog');drawer.setAttribute('aria-modal','true');drawer.setAttribute('aria-label',L('管理','Admin'));
 const sheet=mk('div','admSheet');const head=mk('div','admHead');head.append(mk('strong',null,L('管理','Admin')),mk('span','micro',(document.title.match(/v\d+\.\d+/)||[''])[0]));const x=mk('button','admClose','×');x.type='button';x.setAttribute('aria-label',L('閉じる','Close'));x.onclick=close;head.append(x);
 const nav=mk('nav','admTabs');const body=mk('div','admBody');sheet.append(head,nav,body);drawer.append(sheet);
 const tabs=[['status',L('状態・見え方','Status & preview'),()=>adminPanel()],['voices',L('声と改善案','Voices & ideas'),voicesPanel],['rec',L('録音の審査','Recordings'),()=>adminRecordingsPanel()]];
 const show=k=>{body.textContent='';for(const b of nav.children)b.setAttribute('aria-pressed',String(b.dataset.tab===k));const t=tabs.find(t=>t[0]===k);let n=t[2]();if(k==='status'){const rp=n.querySelector('#adminRec');if(rp)rp.remove()}body.append(n);try{sessionStorage.setItem('saww.adminTab',k)}catch(e){}};
 for(const [k,t] of tabs){const b=mk('button',null,t);b.type='button';b.dataset.tab=k;b.onclick=()=>show(k);nav.append(b)}
 drawer.addEventListener('click',e=>{if(e.target===drawer)close()});document.body.append(drawer);document.documentElement.classList.add('admOpen');
 let k0='status';try{k0=sessionStorage.getItem('saww.adminTab')||'status'}catch(e){}show(tabs.some(t=>t[0]===k0)?k0:'status');x.focus()}
function close(){if(drawer){drawer.remove();drawer=null;document.documentElement.classList.remove('admOpen');if(fab)fab.focus()}}
function sync(){const a=typeof isAdmin==='function'&&isAdmin();if(a===lastAdmin)return;lastAdmin=a;
 if(a&&!fab){fab=mk('button','admFab','⚙ '+L('管理','Admin'));fab.id='adminFab';fab.type='button';fab.setAttribute('aria-haspopup','dialog');fab.onclick=open;document.body.append(fab)}
 if(!a){if(fab){fab.remove();fab=null}close()}
 const fl=$('footAdmin');if(fl){fl.textContent=a?L('管理を開く','Open admin'):L('管理者','Admin');fl.href=a?'#':'?admin#planAccount';fl.onclick=a?e=>{e.preventDefault();open()}:null}}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&drawer)close()});
document.addEventListener('saww:lang',()=>{lastAdmin=null;if(fab){fab.remove();fab=null}sync();if(drawer){close();open()}});
setInterval(sync,800);setTimeout(sync,0);
window.__admin={open,close,sync,isOpen:()=>!!drawer};
})();
