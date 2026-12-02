#!/usr/bin/env python3
"""v0.97：ページの一番下（Instagram の入り口・管理者）と、管理者の引き出し（build/src_admin.js）を index.html に入れる（idempotent）。
- Instagram：@saww_audio_ecosystem（オーナー 2026-12-03）。リンクは新しいタブ・noopener。
- URL に ?admin を付けると、従来の ?setup=device と同じ「このブラウザーを管理者端末に登録」の画面になる。
"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P=os.path.join(ROOT,'index.html')
h=open(P,encoding='utf-8').read()
IG='https://www.instagram.com/saww_audio_ecosystem/'
old='<div class="footer">saww audio ecosystem — nature as an instrument.</div>'
new=('<footer class="footer siteFoot" id="siteFoot"><a class="footIg" id="footIg" href="'+IG+'" target="_blank" rel="noopener">'
     '<span class="footIgName" data-i18n-skip>@saww_audio_ecosystem</span><span class="footIgText">Instagram で、自然の音の新しい動画を見る</span></a>'
     '<div class="footLine"><span>saww audio ecosystem — nature as an instrument.</span><a id="footAdmin" class="footAdmin" href="?admin#planAccount">管理者</a></div></footer>')
if old in h:h=h.replace(old,new)
o2="const deviceSetup = new URLSearchParams(location.search).get('setup')==='device';"
if o2 in h:h=h.replace(o2,"const deviceSetup = new URLSearchParams(location.search).get('setup')==='device'||new URLSearchParams(location.search).has('admin'); // v0.97：?admin でも登録の画面へ")
JS=open(os.path.join(ROOT,'build/src_admin.js'),encoding='utf-8').read().rstrip()+'\n'
if '/*<ae-admin>*/' in h:
    a=h.index('/*<ae-admin>*/\n')+len('/*<ae-admin>*/\n');b=h.index('/*</ae-admin>*/');h=h[:a]+JS+h[b:]
else:
    mk='/*</ae-voices>*/\n';assert h.count(mk)==1;h=h.replace(mk,mk+'/*<ae-admin>*/\n'+JS+'/*</ae-admin>*/\n')
CSS=('.siteFoot{display:flex;flex-direction:column;align-items:center;gap:10px;padding:22px 12px 28px}'
 '.footIg{display:flex;flex-direction:column;align-items:center;gap:2px;padding:12px 22px;border:1px solid var(--edge);border-radius:14px;background:linear-gradient(135deg,#f9a8d41a,#fbbf241a,#a78bfa1a);color:var(--ink);text-decoration:none;min-height:44px;max-width:100%;box-sizing:border-box}'
 '.footIg:hover,.footIg:focus-visible{border-color:var(--accent)}.footIgName{font-weight:700;font-size:15px;overflow-wrap:anywhere}.footIgText{font-size:12px;opacity:.8}'
 '.footLine{display:flex;gap:14px;align-items:center;flex-wrap:wrap;justify-content:center;font-size:12px;opacity:.75}.footAdmin{color:inherit;font-size:11px;opacity:.7}'
 '.admFab{position:fixed;right:14px;bottom:calc(14px + env(safe-area-inset-bottom));z-index:60;min-height:44px;padding:8px 16px;border-radius:22px;border:1px solid var(--accent);background:var(--panel);color:var(--ink);font-weight:700;box-shadow:0 4px 18px #0006}'
 '.admDrawer{position:fixed;inset:0;z-index:70;background:#0008;display:flex;justify-content:flex-end}.admSheet{width:min(460px,100vw);height:100%;overflow:auto;background:var(--bg,#0d1311);border-left:1px solid var(--edge);padding:0 14px 40px;box-sizing:border-box}'
 '.admHead{position:sticky;top:0;display:flex;align-items:center;gap:10px;padding:14px 0 10px;background:inherit;z-index:1}.admHead strong{font-size:18px}.admClose{margin-left:auto;min-width:44px;min-height:44px;font-size:22px}'
 '.admTabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}.admTabs button{min-height:40px}.admTabs button[aria-pressed="true"]{border-color:var(--accent);color:var(--accent)}'
 '.admItem{border:1px solid var(--edge);border-radius:10px;padding:8px 10px;margin:8px 0}.admItem[data-status="new"]{border-color:var(--accent)}.admItem[data-hidden="true"]{opacity:.55}'
 '.admMeta{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.admBadge{font-size:11px;padding:1px 7px;border-radius:9px;border:1px solid var(--edge)}.admText{margin:6px 0;white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px;line-height:1.6}'
 '.admSub{margin:14px 0 4px;font-size:13px}.admBtns button,.admItem>button,.admReload{min-height:40px}html.admOpen{overflow:hidden}')
if '.admFab{' not in h:h=h.replace('.pdTop{',CSS+'.pdTop{',1)
tag='<script id="ae-i18n">';A=h.index(tag);seg=h[A:]
E={'Instagram で、自然の音の新しい動画を見る':'See new nature-sound videos on Instagram','管理者':'Admin'}
add=[k for k in E if "'"+k+"':" not in seg]
if add:
    i=h.index('const EXACT={',A)+len('const EXACT={');h=h[:i]+'\n// v0.97 ページの一番下\n'+','.join("'"+k+"':'"+E[k]+"'" for k in add)+',\n'+h[i:]
open(P,'w',encoding='utf-8').write(h)
A=h.index(tag)+len(tag);B=h.index('</script>',A);open(os.path.join(ROOT,'build/src_i18n.js'),'w',encoding='utf-8').write(h[A:B])
print('ok',add)
