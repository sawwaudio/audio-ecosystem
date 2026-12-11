# saww DAWW（SAE のサイト内で公開）

公開 URL：https://sawwaudio.github.io/audio-ecosystem/daww/

**このフォルダは生成物です。ここを直接直さないでください。**
正本は非公開リポジトリ sawwaudio/daww の `next/`（`node next/tools/build.mjs` が `next/dist/` を作る）。
直す時は daww 側で直してビルドし、`next/dist/` の中身をここへ写します（daww.html → index.html）。

| ファイル | 中身 |
|---|---|
| index.html | DAWW 本体（アレンジ画面） |
| inbox.html | SAE / SSA から届いた素材の受け取り箱 |
| integrity-lab.html | 2つの WAV の劣化を調べる Integrity Lab |
| sdk/saww-handoff.js | SAE / SSA から素材を DAWW へ渡すための小さな SDK |

- 同じ sawwaudio.github.io なので、SAE の PRO（localStorage `saww.pro`）と素材の受け渡し（IndexedDB `saww-materials`）をそのまま共有します。サーバーへの送信はありません。
- 写した元：sawwaudio/daww `4987d77`（ブランチ claude/resample）
