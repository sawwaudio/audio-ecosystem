// saww audio ecosystem — デスクトップ版（Mac・Windows）。v1.00（2026-12-03 オーナー「マック、ウィンドウズでも開けるやつ作る」）
// ・中身は公開中の Web 版（https://sawwaudio.github.io/audio-ecosystem/）をそのまま開く。更新は Web 版と同時に届く。
// ・一度鳴らした音は Web 版と同じ Service Worker でこの端末に保存され、電波がなくても鳴る。つながらず保存もない時は offline.html。
// ・購入はブラウザーで（Stripe の画面は外のブラウザーで開く）。マイクは録音の時だけ許可する。
'use strict';
const { app, BrowserWindow, Menu, shell, session, dialog } = require('electron');
const path = require('path');
const fs = require('fs');

const APP_URL = process.env.SAWW_URL || 'https://sawwaudio.github.io/audio-ecosystem/';
const ORIGIN = new URL(APP_URL).origin;
const SCOPE = new URL(APP_URL).pathname; // /audio-ecosystem/
const START = APP_URL + (APP_URL.includes('?') ? '&' : '?') + 'app=desktop';
const JA = (app.getLocale() || 'ja').startsWith('ja');
const T = (ja, en) => (JA ? ja : en);

app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
app.setName('saww audio ecosystem');

// 同じアプリ内で開いてよい URL（アプリ本体と、その下のページ）
function inApp(u) {
  try { const x = new URL(u); return x.origin === ORIGIN && x.pathname.startsWith(SCOPE); } catch (e) { return false; }
}
// 外のブラウザーで開いてよい URL（http・https・mailto だけ）
function openOutside(u) {
  try { const x = new URL(u); if (['http:', 'https:', 'mailto:'].includes(x.protocol)) shell.openExternal(x.href); } catch (e) {}
}

// 窓の大きさを覚える
const stateFile = () => path.join(app.getPath('userData'), 'window.json');
function loadState() { try { return JSON.parse(fs.readFileSync(stateFile(), 'utf8')); } catch (e) { return { width: 1280, height: 860 }; } }
function saveState(win) { try { if (win.isMinimized()) return; const b = win.getNormalBounds(); fs.writeFileSync(stateFile(), JSON.stringify({ ...b, max: win.isMaximized() })); } catch (e) {} }

let win = null;
function createWindow() {
  const st = loadState();
  win = new BrowserWindow({
    width: st.width || 1280, height: st.height || 860, x: st.x, y: st.y, minWidth: 360, minHeight: 560,
    backgroundColor: '#141a16', title: 'saww audio ecosystem', show: false, autoHideMenuBar: process.platform !== 'darwin',
    icon: path.join(__dirname, 'build', 'icon.png'),
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false, backgroundThrottling: false, spellcheck: false },
  });
  if (st.max) win.maximize();
  win.webContents.setUserAgent(win.webContents.getUserAgent() + ' SawwDesktop/' + app.getVersion());
  win.once('ready-to-show', () => win.show());
  ['resize', 'move', 'close'].forEach(e => win.on(e, () => saveState(win)));

  // 新しい窓：アプリ内のページ（クレジット・特商法など）はアプリ内、それ以外は外のブラウザー
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('blob:') || url.startsWith('data:')) return { action: 'allow' };
    if (inApp(url)) { win.loadURL(url); return { action: 'deny' }; }
    openOutside(url); return { action: 'deny' };
  });
  win.webContents.on('will-navigate', (e, url) => { if (!inApp(url) && !url.startsWith('file:')) { e.preventDefault(); openOutside(url); } });

  // つながらない時（Service Worker の保存もない時）
  win.webContents.on('did-fail-load', (e, code, desc, url, isMain) => {
    if (!isMain || code === -3) return; // -3：中断（ページ内の移動など）
    win.loadFile(path.join(__dirname, 'offline.html'), { query: { u: START } });
  });
  win.loadURL(START);
}

function menu() {
  const mac = process.platform === 'darwin';
  const tpl = [
    ...(mac ? [{ label: app.name, submenu: [
      { role: 'about', label: T('saww audio ecosystem について', 'About saww audio ecosystem') }, { type: 'separator' },
      { role: 'hide', label: T('隠す', 'Hide') }, { role: 'hideOthers', label: T('ほかを隠す', 'Hide Others') }, { role: 'unhide', label: T('すべて表示', 'Show All') }, { type: 'separator' },
      { role: 'quit', label: T('終了', 'Quit') }] }] : []),
    { label: T('ファイル', 'File'), submenu: [
      { label: T('DAWW を開く', 'Open DAWW'), accelerator: 'CmdOrCtrl+Shift+D', click: () => win && win.webContents.executeJavaScript('window.__daw&&__daw.open()') },
      { label: T('最初の画面へ', 'Home'), accelerator: 'CmdOrCtrl+Shift+H', click: () => win && win.loadURL(START) },
      { type: 'separator' }, mac ? { role: 'close', label: T('窓を閉じる', 'Close Window') } : { role: 'quit', label: T('終了', 'Exit') }] },
    { label: T('編集', 'Edit'), submenu: [
      { role: 'undo', label: T('取り消す', 'Undo') }, { role: 'redo', label: T('やり直す', 'Redo') }, { type: 'separator' },
      { role: 'cut', label: T('切り取り', 'Cut') }, { role: 'copy', label: T('コピー', 'Copy') }, { role: 'paste', label: T('貼り付け', 'Paste') }, { role: 'selectAll', label: T('すべて選択', 'Select All') }] },
    { label: T('表示', 'View'), submenu: [
      { role: 'reload', label: T('読み込み直す', 'Reload') }, { type: 'separator' },
      { role: 'resetZoom', label: T('実際の大きさ', 'Actual Size') }, { role: 'zoomIn', label: T('拡大', 'Zoom In') }, { role: 'zoomOut', label: T('縮小', 'Zoom Out') }, { type: 'separator' },
      { role: 'togglefullscreen', label: T('フルスクリーン', 'Full Screen') }] },
    { role: 'windowMenu', label: T('ウインドウ', 'Window') },
    { role: 'help', label: T('ヘルプ', 'Help'), submenu: [
      { label: T('Web 版を開く', 'Open in browser'), click: () => openOutside(APP_URL) },
      { label: T('アプリ版のページ', 'App page'), click: () => openOutside(APP_URL + 'app.html') },
      { label: T('プライバシーポリシー', 'Privacy policy'), click: () => openOutside(APP_URL + 'privacy.html') },
      { label: T('問い合わせ（メール）', 'Contact (email)'), click: () => openOutside('mailto:info@saw-saww-official.com') }] },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(tpl));
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
  app.whenReady().then(() => {
    const ses = session.defaultSession;
    // アプリ本体だけに、マイク（録音）・全画面・クリップボードへの書き込み・通知を許す。ほかの許可は出さない
    const OK = new Set(['media', 'fullscreen', 'clipboard-sanitized-write', 'notifications', 'speaker-selection']);
    ses.setPermissionRequestHandler((wc, perm, cb, details) => {
      const u = (details && (details.requestingUrl || details.securityOrigin)) || wc.getURL();
      if (!OK.has(perm) || !(inApp(u) || (u && u.startsWith(ORIGIN)))) return cb(false);
      if (perm === 'media' && details && details.mediaTypes && details.mediaTypes.includes('video')) return cb(false); // カメラは使わない
      cb(true);
    });
    ses.setPermissionCheckHandler((wc, perm, origin) => { return (OK.has(perm) || perm === 'background-sync') && (origin === ORIGIN || origin === ORIGIN + '/'); });
    // 書き出し：保存先を聞く（既定はダウンロード）
    ses.on('will-download', (e, item) => { item.setSaveDialogOptions({ defaultPath: path.join(app.getPath('downloads'), item.getFilename()) }); });
    app.setAboutPanelOptions && app.setAboutPanelOptions({ applicationName: 'saww audio ecosystem', applicationVersion: app.getVersion(), copyright: '© 2026 saw', website: APP_URL });
    menu();
    createWindow();
    app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
  });
  app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
  app.on('web-contents-created', (e, wc) => { wc.on('will-attach-webview', ev => ev.preventDefault()); });
}
module.exports = { inApp, START };
