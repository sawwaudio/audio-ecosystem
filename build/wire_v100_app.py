#!/usr/bin/env python3
"""v1.00 アプリ版（2026-12-03 オーナー「appstoreとかアプリストアで扱えるようにする / マック、ウィンドウズでも開けるやつ作る」）。idempotent。
- PWA：manifest.webmanifest へのリンク、iOS のホーム画面用の meta。
- 動いている殻（shell）の判定：?app=desktop|msstore|play|ios|macstore（sessionStorage 'saww.shell' に残す）・UA の SawwDesktop・standalone 表示。
  window.__shell={name,noPurchase,standalone}・<html data-shell>。
- App Store・Google Play の版（ios・play・macstore）は、ストアの課金の決まりに合わせて購入の欄を出さない（html.noPurchase）。
  デスクトップ版（直接配布）・Microsoft Store 版（アプリは自前の決済を使える）・Web 版はこれまでどおり。
- 足元に「アプリ版」「プライバシーポリシー」と、Chrome・Edge でアプリとして入れるボタン（beforeinstallprompt が来た時だけ）。
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
# v0.99 の作り直しで、頻度の割り算が2回入っていた（頻度の効きが2乗になっていた）のを1回に戻す
D='/(window.__tune?__tune.rate(key):1)';h=h.replace(D+D,D)
HEAD='''<link rel="manifest" href="manifest.webmanifest"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="SAWW"><meta name="application-name" content="saww audio ecosystem">
<script id="ae-shell">(()=>{let s='web';try{const q=new URLSearchParams(location.search).get('app');if(q&&/^[a-z]{2,12}$/.test(q))sessionStorage.setItem('saww.shell',q);s=sessionStorage.getItem('saww.shell')||(/SawwDesktop\\//.test(navigator.userAgent)?'desktop':((window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||navigator.standalone)?'pwa':'web')}catch(e){}
const strict=['ios','play','macstore'].includes(s);window.__shell={name:s,noPurchase:strict,standalone:s!=='web'};const d=document.documentElement;d.dataset.shell=s;if(strict)d.classList.add('noPurchase')})();</script>
<style id="ae-shell-css">html.noPurchase #plansSection,html.noPurchase a[href*="buy.stripe.com"],html.noPurchase a[href*="billing.stripe.com"],html.noPurchase #billBuy{display:none!important}
.footApp{display:flex;flex-wrap:wrap;gap:8px 14px;justify-content:center;align-items:center;margin:4px 0 2px}.footApp a{color:var(--ink);opacity:.8;font-size:13px;min-height:44px;display:inline-flex;align-items:center}
.footInstall{min-height:44px;padding:8px 18px;border-radius:22px;border:1px solid var(--edge);background:transparent;color:var(--ink);font:inherit;font-size:13px;cursor:pointer}</style>
'''
if '<script id="ae-shell">' in h:
    a=h.index('<link rel="manifest"');b=h.index('</style>',h.index('<style id="ae-shell-css">'))+len('</style>\n');h=h[:a]+HEAD+h[b:]
else:
    i=h.index('<meta name="theme-color"');h=h[:i]+HEAD+h[i:]
# App Store・Google Play の版では、決済リンクを空にする（購入の欄・案内が出ない）
B="const BILL=Object.assign({status:'test',paymentLink:'',portalLink:'',apiBase:'',publicKey:null},TIERS.checkout||{});"
assert h.count(B)==1
X="\nif(window.__shell&&__shell.noPurchase)for(const k of ['paymentLink','annualPaymentLink','semiPaymentLink','semiAnnualPaymentLink','portalLink'])BILL[k]='';"
if X not in h:h=h.replace(B,B+X)
# 足元
F='<div class="footLine"><span>saww audio ecosystem — nature as an instrument.</span>'
G='<div class="footApp" id="footApp"><a id="footAppLink" href="app.html">アプリ版（Mac・Windows）</a><a id="footPrivacy" href="privacy.html">プライバシーポリシー</a><a id="footLegal" href="legal.html">特定商取引法に基づく表記</a><button type="button" class="footInstall" id="footInstall" hidden>アプリとして入れる</button></div>'
if 'id="footApp"' not in h:
    assert h.count(F)==1;h=h.replace(F,G+F)
J='''/*<ae-install>*/
(()=>{let ev=null;const b=document.getElementById('footInstall');if(!b)return;
addEventListener('beforeinstallprompt',e=>{if(window.__shell&&__shell.standalone)return;e.preventDefault();ev=e;b.hidden=false});
b.addEventListener('click',async()=>{if(!ev)return;ev.prompt();try{await ev.userChoice}catch(e){}ev=null;b.hidden=true});
addEventListener('appinstalled',()=>{b.hidden=true});
if(window.__shell&&__shell.noPurchase){const l=document.getElementById('footLegal');if(l)l.hidden=true}})();
/*</ae-install>*/
'''
if '/*<ae-install>*/' in h:
    a=h.index('/*<ae-install>*/');b=h.index('/*</ae-install>*/')+len('/*</ae-install>*/\n');h=h[:a]+J+h[b:]
else:
    mk='/*</ae-daw>*/\n';assert h.count(mk)==1;h=h.replace(mk,mk+J)
# 英語
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'アプリ版（Mac・Windows）':'App (Mac & Windows)','プライバシーポリシー':'Privacy policy','特定商取引法に基づく表記':'Legal notice (Japan)','アプリとして入れる':'Install as an app'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.00 アプリ版\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);Bq=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:Bq])
print('app ok',len(add))
