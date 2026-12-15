/* AXIOM VISION のプレビュー小窓（共通）：OPEN_FULL・ENSURE・URL0・TX を差し込んで使う */
let axpBox=null,axpBig=false,axpWatch=null;
function axpPlace(){
 if(!axpBox)return;
 // Reserve the space the player and tab bar actually occupy, including safe-area insets.
 let bottom=12;
 for(const bar of document.querySelectorAll('#miniPlay,#dock,.jump')){
  const r=bar.getBoundingClientRect();
  if(r.height&&getComputedStyle(bar).position==='fixed')bottom=Math.max(bottom,innerHeight-r.top+8);
 }
 axpBox.style.bottom=bottom+'px';
 const available=innerHeight-bottom-12;
 axpBox.style.maxHeight=Math.max(0,available)+'px';
 axpBox.hidden=available<70;
 axpBox.style.display=axpBox.hidden?'none':'flex';
}
function axpClose(){
 axpWatch?.disconnect();axpWatch=null;window.removeEventListener('resize',axpPlace);
 if(axpBox){axpBox.remove();axpBox=null}const b=document.getElementById('axlPreviewBtn');if(b)b.setAttribute('aria-pressed','false')}
function axpOpen(){
 if(axpBox){axpClose();return}
 const box=document.createElement('div');box.id='axlPreview';box.setAttribute('role','region');box.setAttribute('aria-label','AXIOM VISION preview');
 const W=()=>axpBig?'min(560px,calc(100vw - 24px))':'min(340px,calc(100vw - 24px),max(292px,70vw))';
 box.style.cssText='position:fixed;right:12px;bottom:'+(typeof AXP_BOTTOM!=='undefined'?AXP_BOTTOM:'12px')+';z-index:9998;width:'+W()+';background:#05080a;border:1px solid #5d6b62;border-radius:12px;overflow:hidden;box-shadow:0 10px 40px #000a;display:flex;flex-direction:column';
 const head=document.createElement('div');head.style.cssText='display:flex;align-items:center;gap:6px;padding:5px 8px;font:12px/1.2 system-ui,sans-serif;color:#dfe8e1;background:#0d1411';
 const ttl=document.createElement('span');ttl.textContent='◎ AXIOM VISION';ttl.style.cssText='flex:1;letter-spacing:.06em';
 const mk=(t,fn,label)=>{const b=document.createElement('button');b.type='button';b.textContent=t;if(label)b.setAttribute('aria-label',label);b.style.cssText='font:12px system-ui,sans-serif;padding:3px 8px;border-radius:6px;border:1px solid #5d6b62;background:transparent;color:#dfe8e1;cursor:pointer;min-height:44px;min-width:44px';b.onclick=fn;return b};
 const size=mk('⤢',()=>{axpBig=!axpBig;box.style.width=W();size.textContent=axpBig?'−':'⤢';size.setAttribute('aria-label',axpBig?TX(2):TX(1));size.title=axpBig?TX(2):TX(1)},TX(1));size.title=TX(1);
 const full=mk('↗',()=>{OPEN_FULL()},TX(3));full.title=TX(3);
 const x=mk('×',()=>axpClose(),TX(4));
 for(const b of [size,full,x])b.style.fontSize='20px';
 head.append(ttl,size,full,x);
 const fr=document.createElement('iframe');fr.title='AXIOM VISION preview';fr.src=URL0+(URL0.includes('?')?'&':'?')+'mode=preview';
 fr.style.cssText='display:block;width:100%;aspect-ratio:16/9;border:0;background:#000';fr.setAttribute('loading','eager');
 box.append(head,fr);document.body.appendChild(box);axpBox=box;
 fr.style.minHeight='0';box.style.overflow='auto';
 axpPlace();
 window.addEventListener('resize',axpPlace);
 if(window.ResizeObserver){
  axpWatch=new ResizeObserver(axpPlace);
  for(const bar of document.querySelectorAll('#miniPlay,#dock,.jump'))axpWatch.observe(bar);
 }
 const b=document.getElementById('axlPreviewBtn');if(b)b.setAttribute('aria-pressed','true');
 ENSURE().then(s=>{if(s&&s.embed&&fr.contentWindow)s.embed(fr)}).catch(e=>{ttl.textContent='◎ AXIOM VISION — '+(e.message||e)});
}
