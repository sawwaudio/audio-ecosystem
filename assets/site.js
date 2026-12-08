// saww audio ecosystem — 紹介サイト v2
(()=>{const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
// OS ごとのダウンロード
const ua=navigator.userAgent,pf=(navigator.userAgentData&&navigator.userAgentData.platform)||navigator.platform||'';
const ios=/iPhone|iPad|iPod/.test(ua)||(/Mac/.test(pf)&&navigator.maxTouchPoints>1),android=/Android/.test(ua),mac=!ios&&/Mac/.test(pf+ua),win=/Win/.test(pf+ua);
const os=new URLSearchParams(location.search).get('os')||(ios?'ios':android?'android':mac?'mac':win?'win':'other');document.documentElement.dataset.os=os;
for(const a of $$('[data-dl]')){const L=JSON.parse(a.dataset.dl);const v=L[os]||L.other;if(v){a.href=v[0];const t=a.querySelector('.t');if(t&&!a.hasAttribute('data-keeplabel'))t.textContent=v[1]}}
$$('.dlc').forEach(a=>{const k=a.dataset.os;if(k===os||(k==='mobile'&&(os==='ios'||os==='android')))a.classList.add('mine')});
const b=$('#autoBtn');if(b){try{const A=JSON.parse(b.dataset.auto),Lk=JSON.parse(b.dataset.links);const v=A[os]||A.other;b.href=Lk[os]||Lk.other;$('#autoLabel').textContent=v[0];$('#autoSub').textContent=v[1]}catch(e){}}
// 見出しの線
const top=$('header.top');const onS=()=>top&&top.classList.toggle('scrolled',scrollY>8);addEventListener('scroll',onS,{passive:true});onS();
// 音の形（ステージ）
const st=$('#stage');if(st&&st.querySelector('video')){const v=st.querySelector('video'),btn=st.querySelector('.sound'),nm=st.querySelector('.now b'),pl=st.querySelector('.now span'),cr=st.querySelector('.cr');const picks=$$('.pick');
 const choose=p=>{picks.forEach(x=>x.setAttribute('aria-selected',String(x===p)));v.poster=p.dataset.poster;v.src=p.dataset.src;nm.textContent=p.dataset.name;pl.textContent=p.dataset.place;cr.innerHTML=p.dataset.credit;v.muted=btn.getAttribute('aria-pressed')!=='true';v.play().catch(()=>{})};
 picks.forEach(p=>p.addEventListener('click',()=>choose(p)));
 btn.addEventListener('click',()=>{const on=btn.getAttribute('aria-pressed')!=='true';btn.setAttribute('aria-pressed',String(on));v.muted=!on;btn.querySelector('.t').textContent=on?btn.dataset.off:btn.dataset.on;if(on){v.currentTime=0;v.play().catch(()=>{})}});
 // 見えない時は止める
 if('IntersectionObserver' in window)new IntersectionObserver(es=>{for(const e of es){if(e.isIntersecting)v.play().catch(()=>{});else v.pause()}},{threshold:.15}).observe(v)}
// YouTube（押すまで読み込まない）
$$('.reel[data-yt]').forEach(r=>r.addEventListener('click',()=>{if(r.querySelector('iframe'))return;const f=document.createElement('iframe');f.src='https://www.youtube-nocookie.com/embed/'+r.dataset.yt+'?autoplay=1&playsinline=1&rel=0&modestbranding=1';f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.title=r.dataset.title||'YouTube';f.loading='lazy';r.append(f)}));
// 少しずつ見せる
if('IntersectionObserver' in window&&!matchMedia('(prefers-reduced-motion: reduce)').matches){const io=new IntersectionObserver(es=>{for(const e of es)if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}},{rootMargin:'0px 0px -8% 0px'});$$('.reveal').forEach(x=>io.observe(x))}else $$('.reveal').forEach(x=>x.classList.add('in'));
})();

// 言語切り替え：同じ場所（#見出し）とスクロール位置を保ったまま反対の言語へ
document.querySelectorAll('a[data-lsw]').forEach(a=>a.addEventListener('click',ev=>{if(a.hasAttribute('aria-current'))return;ev.preventDefault();try{sessionStorage.setItem('saww_lsw',String(window.scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight)))}catch(e){}location.href=a.getAttribute('href')+(location.hash||'')}));
try{const r=sessionStorage.getItem('saww_lsw');if(r!==null){sessionStorage.removeItem('saww_lsw');if(!location.hash)requestAnimationFrame(()=>scrollTo(0,parseFloat(r)*(document.documentElement.scrollHeight-innerHeight)))}}catch(e){}

// 音の形のショートの帯：見えている間だけ再生（音なし）
(()=>{const vs=[...document.querySelectorAll('.sr video, .sis-media video')];if(!vs.length)return;const rm=matchMedia('(prefers-reduced-motion: reduce)').matches;if(rm)return;const io=new IntersectionObserver(es=>es.forEach(en=>{const v=en.target;if(en.isIntersecting){v.preload='auto';v.play().catch(()=>{})}else v.pause()}),{threshold:.35});vs.forEach(v=>io.observe(v))})();
