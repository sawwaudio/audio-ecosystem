// Keep at most five distinct mixes on this device. Local audio and filenames stay in memory.
let captureRecentSounds = () => {};
document.addEventListener('DOMContentLoaded', () => {
 const host = document.querySelector('#quickStart .qsRow');
 if (!host) return;
 const key = 'saww.recent-sounds.v1';
 const local = new WeakMap();
 function keyOf(id) {
  const u = userSounds.get(id);
  if (!u) return id;
  if (!local.has(u)) local.set(u, 'local:' + Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-'));
  return local.get(u);
 }
 const tr = (...labels) => labels[['ja','en','es','pt','de','fr','ko','zh'].indexOf(window.__i18n?.get())] || labels[1];
 const title = () => tr('最近の組み合わせ','Recent mixes','Mezclas recientes','Mixagens recentes','Letzte Mischungen','Mix récents','최근 조합','最近的组合');
 const shortcut = el('button',{type:'button',id:'recentSoundsBtn',class:'qsCard','aria-haspopup':'dialog','data-i18n-skip':''});
 const dialog = el('dialog',{id:'recentSounds','aria-labelledby':'rsTitle','data-i18n-skip':''});
 function label() {
  shortcut.setAttribute('aria-label',title());
  shortcut.replaceChildren(el('b',{text:'↶ '+tr('最近','Recent','Recientes','Recentes','Zuletzt','Récents','최근','最近')}));
 }
 label();
 document.addEventListener('saww:lang',label);
 let mixes = [];
 try {
  const list = JSON.parse(localStorage.getItem(key));
  if (Array.isArray(list)) mixes = list.filter(m => Array.isArray(m) && m.length >= 2 && m.length <= REC.size + TILE_MAX
   && new Set(m.map(s=>s?.id)).size === m.length && m.every(s => typeof s?.id==='string'
    && Number.isInteger(s.vol) && s.vol>=0 && s.vol<=100 && (s.auto==null || (Number.isFinite(s.auto) && s.auto>=0 && s.auto<=100))))
   .slice(0,5);
 } catch {}
 if (mixes.length) host.before(shortcut);
 let previous = '', pending = null, timer;
 const signature = m => JSON.stringify(m.map(s=>s.id).concat(validParts(m[0].parts)).sort());
 function save() {
  clearTimeout(timer);
  if (!pending) return;
  const id = signature(pending);
  mixes = [pending,...mixes.filter(m=>signature(m)!==id)].slice(0,5);
  pending = null;
  if (!shortcut.isConnected) host.before(shortcut);
  try {localStorage.setItem(key,JSON.stringify(mixes))} catch {}
 }
 // A single "stop all" can call renderCount repeatedly while layers are being
 // dropped. Sample only the final state, never the intermediate subsets.
 let latest = null;
 captureRecentSounds = ids => {
  if (!latest) queueMicrotask(() => { const current = latest; latest = null; capture(current.filter(isOn)) });
  latest = ids;
 };
 document.addEventListener('change', ev=>{
  if (ev.target.matches('#dockPanel input[type=range],#tileSheet input[type=range]')) captureRecentSounds(onIds());
 });
 function capture(ids) {
  if (ids.some(id=>tileState.get(id)?.loading)) return;
  if (ids.length < 2) { previous=''; save(); return }
  const next = ids.map(id => {
   const automatic = autoOn() && member(id) && !tileState.get(id)?.voice;
   const auto = automatic ? (engineKind(id)==='bio' ? speciesSettings[id].level : fieldConfig.levels[id]) : null;
   return {id:keyOf(id),vol:tst(id).vol,auto};
  });
  if (saeTransport.mix && playing) next[0].parts = savedParts();
  const state = JSON.stringify(next);
  if (state===previous) return;
  previous = state;
  pending = next;
  clearTimeout(timer);
  timer = setTimeout(save,350);
 };
 window.addEventListener('pagehide',save);
 // Previewing a combination must never start audio or change the live selection.
 function resolve(s) {
  if (s.id.startsWith('local:')) return [...userSounds.keys()].find(id=>keyOf(id)===s.id && recAllowed(id));
  if (REC.has(s.id) && rightsAllowed(s.id) && recAllowed(s.id)) return s.id;
 }
 function inUse() {
  return starting || playing || pausing || trk.playing || [...tileState.values()].some(s=>s.voice || s.loading);
 }
 function playMix(mix) {
  clearMix();
  const parts=mix[0].parts;
  const instruments=validParts(parts);
  const sounds = mix.map(s=>({...s,id:resolve(s)})).filter(s=>s.id);
  const members = new Map(sounds.filter(s=>s.auto!=null && engineKind(s.id)).map(s=>[s.id,s.auto]));
  if (members.size) {
   for (const r of recordings) {
    const id = r.id;
    if (engineKind(id)==='bio') {
     speciesSettings[id].enabled = members.has(id);
     if (members.has(id)) speciesSettings[id].level = members.get(id);
    } else if (r.fieldBed) fieldConfig.levels[id] = members.get(id) || 0;
   }
   fieldConfig.legacy = false;
   if (instruments.length) {
    for (const k of layerKeys) p[k]=instruments.includes(k)?parts[k]:0;
    for (const k of ['birds','insects','animals']) if (Number.isInteger(parts[k])&&parts[k]>0&&parts[k]<=100) p[k]=parts[k];
    ecosystem.realMix=75;
    if (!ecosystem.rate) ecosystem.rate=65;
    syncUI();restoreMix();
   }
   syncFields(); renderBio(); syncEcosystem();
  }
  for (const s of sounds) setTileVol(s.id,s.vol);
  if (members.size) $('play').click();
  for (const s of sounds) if (!members.has(s.id)) tileStart(s.id);
 }
 shortcut.addEventListener('click',()=>{
  save();
  const close=el('button',{type:'button','aria-label':tr('閉じる','Close','Cerrar','Fechar','Schließen','Fermer','닫기','关闭'),text:'×',onclick:()=>dialog.close()});
  const choices=el('div',{class:'rsChoices'}), note=el('p',{role:'status'}), play=el('button',{type:'button',class:'rsPlay'});
  dialog.replaceChildren(el('div',{class:'rsHead'},el('h3',{id:'rsTitle',text:title()}),close),choices,note,play);
  let selected=null;
  function update() {
   const busy = inUse();
   const available = selected?.some(resolve);
   play.disabled = !available || busy;
   play.textContent = '▶ '+tr('選んだ音を再生','Play selection','Reproducir selección','Tocar seleção','Auswahl abspielen','Lire la sélection','선택한 소리 재생','播放所选声音');
   note.textContent = busy ? tr('いまの演奏を停止してから再生できます。','Stop playback first.','Detén la reproducción primero.','Pare a reprodução primeiro.','Zuerst Wiedergabe stoppen.','Arrêtez la lecture en cours.','먼저 재생을 중지하세요.','请先停止播放。') :
    tr('この端末に直近5件を保存。利用できる音だけ再生します。','Last five mixes on this device. Only available sounds play.','Últimas 5 mezclas en este dispositivo. Solo se reproducirán sonidos disponibles.','Últimas 5 mixagens neste dispositivo. Apenas sons disponíveis.','Letzte 5 Mischungen auf diesem Gerät. Nur verfügbare Klänge.','5 derniers mix sur cet appareil. Seuls les sons disponibles seront lus.','이 기기에 최근 5개를 저장합니다. 사용 가능한 소리만 재생합니다.','在此设备上保留最近5组。仅播放可用声音。');
  }
  for (const mix of mixes) {
   const button=el('button',{type:'button',class:'rsChoice','aria-pressed':'false'});
   const names = mix.map(s=>{
    const id = resolve(s);
    if (!id) return (s.id.startsWith('local:') ? tr('自分の音','My sound','Mi sonido','Meu som','Mein Klang','Mon son','내 소리','我的声音') : (REC.has(s.id) ? nameOf(s.id) : '?'))+' · '+tr('利用不可','Unavailable','No disponible','Indisponível','Nicht verfügbar','Indisponible','사용 불가','不可用');
    const name = (userSounds.has(id) || window.__i18n?.get()==='ja') ? nameOf(id) : window.__i18n?.x(nameOf(id)) || nameOf(id);
    return name+' '+s.vol+'%';
   });
   for (const k of validParts(mix[0].parts)) names.push(instrumentName(k)+' '+mix[0].parts[k]+'%');
   const kind = mix.some(s=>s.auto!=null) ? tr('自律演奏','Auto','Auto','Auto','Auto','Auto','자동','自动') : tr('手動','Manual','Manual','Manual','Manuell','Manuel','수동','手动');
   const badge = el('small',{text:kind});
   button.append(badge,el('span',{text:names.join(' ＋ ')}));
   button.onclick=()=>{
    selected=mix;
    for (const b of choices.children) {
     b.setAttribute('aria-pressed',String(b===button));
     b.firstChild.textContent=b.firstChild.textContent.replace(/^✓ /,'');
    }
    badge.textContent='✓ '+kind;
    update();
   };
   choices.append(button);
  }
  play.onclick=()=>{
   if (!selected || !selected.some(resolve) || inUse()) return update();
   dialog.close();
   playMix(selected);
  };
  update();
  if (!dialog.isConnected) document.body.append(dialog);
  dialog.showModal();
 });
});
