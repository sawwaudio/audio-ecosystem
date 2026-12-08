# v1.12（2026-12-08 オーナー「姉妹アプリ作った…saeのサイトとかアプリに導線作りたい」）
# 姉妹アプリ sound archeology への導線：プランの欄に「SEMI-PRO・PRO は姉妹アプリでも使える」、ページの下に姉妹アプリの帯。
# wire_v105 → wire_v106 → wire_v110 の後に流す。何度流しても同じ結果になる。
import os
ROOT=os.path.join(os.path.dirname(__file__),'..');P=os.path.join(ROOT,'index.html');h=open(P,encoding='utf-8').read()
SA='https://sawwaudio.github.io/sound-archeology/';UTM='utm_source=sae_app&amp;utm_medium=referral&amp;utm_campaign=sister'
PLAN=f'<p class="micro sisterPlan" id="sisterPlan"><span>SEMI-PRO・PRO は姉妹アプリでもそのまま使えます：</span> <a href="{SA}home.html?{UTM}" target="_blank" rel="noopener" data-i18n-skip>sound archeology</a></p>'
if 'id="sisterPlan"' not in h:
    a='<div id="plansBody"></div>';assert h.count(a)==1;h=h.replace(a,PLAN+a)
MARK='<svg class="footSisterMark" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="28" height="28" aria-hidden="true"><circle cx="24" cy="42" r="10" fill="#ff4f86"/><path d="M34 41 V12" stroke="#f4f3ff" stroke-width="4.2" stroke-linecap="round"/><path d="M34 12 C42 15 47 20 46 29" stroke="#f4f3ff" stroke-width="4.2" fill="none" stroke-linecap="round"/><path d="M15.40 54.29 A15 15 0 0 1 11.71 33.40" stroke="#2fe0c6" stroke-width="2.6" fill="none" stroke-linecap="round"/><path d="M12.53 58.38 A20 20 0 0 1 7.62 30.53" stroke="#ffbf2e" stroke-width="2.6" fill="none" stroke-linecap="round"/></svg>'  # sound archeology のマーク（外のファイルを読まないように埋め込む）
FOOT=f'<a class="footIg footSister" id="footSister" href="{SA}home.html?{UTM}" target="_blank" rel="noopener">'+MARK+f'<span class="footIgName" data-i18n-skip>sound archeology</span><span class="footIgText">姉妹アプリ：著作権の切れた名曲を、実録の楽器で鳴らす</span></a>'
import re
h=re.sub(r'<a class="footIg footSister".*?</a>','',h,flags=re.S)  # 作り直す
if 'id="footSister"' not in h:
    a='<div class="footApp" id="footApp">';assert h.count(a)==1;h=h.replace(a,FOOT+a)
CSS='<style id="ae-sister-css">.sisterPlan{margin:6px 0 12px}.sisterPlan a{color:#ff7aa3;font-weight:600}.footSister{background:linear-gradient(135deg,#2e2a6c,#191640);border-color:rgba(155,150,211,.35)}.footSister .footIgName{color:#f4f3ff}.footSister .footIgText{color:#c6c2ef}.footSisterMark{width:28px;height:28px;flex:none}</style>'
if 'id="ae-sister-css"' not in h: h=h.replace('</head>',CSS+'</head>',1)
# 英語の画面に切り替えた時の文言（ae-i18n の EXACT に足す）
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'SEMI-PRO・PRO は姉妹アプリでもそのまま使えます：':'SEMI-PRO and PRO also work in the sister app:','姉妹アプリ：著作権の切れた名曲を、実録の楽器で鳴らす':'Sister app: public-domain masterpieces on real recorded instruments'}
q=lambda x:x.replace('\\','\\\\').replace("'","\\'")
add=[k for k in E if "'"+q(k)+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v1.12\n'+','.join("'"+q(k)+"':'"+q(E[k])+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('sister ok')
