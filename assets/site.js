// OS に合わせてダウンロードのボタンを変える・ブラウザーからのインストール
(()=>{const ua=navigator.userAgent,pf=(navigator.userAgentData&&navigator.userAgentData.platform)||navigator.platform||'';
const ios=/iPhone|iPad|iPod/.test(ua)||(/Mac/.test(pf)&&navigator.maxTouchPoints>1),android=/Android/.test(ua),mac=!ios&&/Mac/.test(pf+ua),win=/Win/.test(pf+ua);
const os=new URLSearchParams(location.search).get('os')||(ios?'ios':android?'android':mac?'mac':win?'win':'other');
document.documentElement.dataset.os=os;
const h=document.getElementById('heroDl');if(h&&(os==='mac'||os==='win')){h.href=h.dataset[os];h.querySelector('span').textContent=h.dataset['label'+(os==='mac'?'Mac':'Win')]}
document.querySelectorAll('.dlc').forEach(a=>{const k=a.dataset.os;if(k===os||(k==='mobile'&&(os==='ios'||os==='android')))a.classList.add('mine')});
const b=document.getElementById('autoBtn');if(b){try{const A=JSON.parse(b.dataset.auto),Lk=JSON.parse(b.dataset.links);const v=A[os]||A.other;b.href=Lk[os]||Lk.other;document.getElementById('autoLabel').textContent=v[0];document.getElementById('autoSub').textContent=v[1]}catch(e){}}
let ev=null;const ib=document.getElementById('installBtn');
addEventListener('beforeinstallprompt',e=>{ev=e});
if(ib)ib.addEventListener('click',e=>{if(!ev)return;e.preventDefault();ev.prompt();ev=null});
})();
