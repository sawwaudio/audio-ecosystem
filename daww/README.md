# saww DAWW（SAE のサイト内で公開）

**2026-12-11 統合：saww DAWW = SAE の DAW。** DAW の画面と操作の正本は SAE の `build/src_daw.js`（1つだけ）。
DAWW のエンジン（音の正しさの部分）の正本は sawwaudio/daww の `next/src`。ここにはその生成物を置く。

公開 URL：https://sawwaudio.github.io/audio-ecosystem/daww/

**このフォルダは生成物です。ここを直接直さないでください。**
正本は非公開リポジトリ sawwaudio/daww の `next/`（`node next/tools/build.mjs` が `next/dist/` を作る）。
直す時は daww 側で直してビルドし、`next/dist/sdk/`・`inbox.html`・`integrity-lab.html` をここへ写します（`index.html` は入口なので写さない）。

| ファイル | 中身 |
|---|---|
| index.html | 入口：SAE の DAW（= saww DAWW 本体、`build/src_daw.js`）を全画面で開く（`../?open=daw`） |
| inbox.html | SAE / SSA から届いた素材の受け取り箱 |
| integrity-lab.html | 2つの WAV の劣化を調べる Integrity Lab |
| sdk/saww-handoff.js | SSA・他のアプリから素材を DAWW へ渡すための小さな SDK |
| sdk/saww-core.js | DAWW のエンジン（WAV 読み書き・素材の検証・受け取り箱・BS.1770 音量・レート変換）。DAW が必要な時だけ読む |

- 同じ sawwaudio.github.io なので、SAE の PRO（localStorage `saww.pro`）と素材の受け渡し（IndexedDB `saww-materials`）をそのまま共有します。サーバーへの送信はありません。
- 写した元：sawwaudio/daww claude/core-sdk（PR を参照）
