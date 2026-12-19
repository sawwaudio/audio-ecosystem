# 課金を始める手順（Stripe の月額・無料版と PRO の区別・領収書の自動メール）
v0.57（2026-11-07）、v0.59 で特商法の表記と定期購入の表示を追加。アプリ側とサーバーは作ってテスト済み。ここに書いた**アカウントの作成・ログイン・鍵の入力は、オーナーが行う**（Claude はパスワードや鍵を入力しない）。

## 全体の流れ
```
お客さん ──「PRO にする」──▶ Stripe の支払いリンク（月額）
                                  │ 支払い完了
                                  ▼
          課金の確認サーバー /activate ◀── Stripe の知らせ（Webhook）
          （Cloudflare Workers）          支払い・更新・解約
                                  │ 署名付きの「PRO の証明」
                                  ▼
                     アプリ（公開鍵で証明を確かめて PRO を開放）
領収書・請求書のメール：Stripe が自動で送る（下の 1）
解約・カードの変更：Stripe の顧客ポータル（下の 2）
ほかの端末：購入したメールアドレスにログイン用のリンクを送る（Resend、下の 4）
```

## 1. 領収書を自動でメールする（Stripe の設定だけ）
1. Stripe の Dashboard →「設定」→「ビジネス」→「カスタマーへのメール」（Customer emails）→「決済」の **「支払いの成功」（Successful payments）をオン**。毎月の更新の支払いでも、領収書と請求書の PDF が付いたメールが届く。
2. 「設定」→「ビジネス」→「ビジネスの詳細」の公開情報に、次の4つを入れる。どれも、領収書に必ず載る項目。
   - 正式な事業者名
   - サポートの住所
   - サポートのメールアドレス
   - プライバシーポリシーの URL
3. （任意）「設定」→「Billing」→「サブスクリプションおよびメール」で、次の2つをオン。
   - 「カード決済が失敗した時のメール」
   - 「定期支払いの請求書を送る」
4. （任意）「設定」→「ブランディング」→「メールの領収書」に、ロゴ（正方形の PNG、128px 以上・512KB 以下）を入れる。assets/brand/logo-512.webp を PNG にしたものが使える。
- 注意：**テスト用の支払いでは、領収書のメールは自動で送られない**。確かめる時は、支払いの画面から「領収書を送る」で手動で送る。
- インボイス制度の登録番号がある場合は、請求書の設定に入れる。税の扱いは税理士に確認する。

## 2. 解約・カードの変更（Stripe の顧客ポータル）
1. 「設定」→「Billing」→「カスタマーポータル」で「リンクを有効化」を押す。
2. 設定で次の3つを許可する。
   - 解約
   - 支払い方法の更新
   - 請求書の履歴
3. 出てきたログイン用のリンク（https://billing.stripe.com/p/login/…）を、Claude に渡す。アプリの data/product_tiers.json の checkout.portalLink に入れ、PRO の人に「支払い・領収書・解約の管理」として出す。

## 3. 課金の確認サーバー（Cloudflare Workers、無料枠で足りる）
パソコンの「ターミナル」で、このリポジトリの server フォルダに入ってから行う。
```
cd server
cp wrangler.toml.example wrangler.toml
npx wrangler login                          # ブラウザで Cloudflare にログイン（アカウントがなければ作る）
npx wrangler kv namespace create SAWW_KV    # 出てきた id を wrangler.toml に書く
node keygen.mjs                             # 鍵の組を作る（秘密の鍵と公開鍵が表示される）
npx wrangler secret put ENT_PRIVATE_JWK     # 表示された「秘密の鍵」を貼る
npx wrangler secret put MAGIC_SECRET        # 長い乱数（例：openssl rand -hex 32 の結果）
npx wrangler secret put STRIPE_SECRET_KEY   # 下の「制限付きキー」
npx wrangler secret put STRIPE_WEBHOOK_SECRET   # 下の 3-2 で出る whsec_…
npx wrangler secret put RESEND_API_KEY      # 4 の Resend のキー
npx wrangler secret put MAIL_FROM           # 例：saww audio ecosystem <login@あなたのドメイン>
npx wrangler deploy                         # https://saww-billing.<名前>.workers.dev が出る
```
- **3-1 Stripe の制限付きキー**：「開発者」→「API キー」→「制限付きのキーを作成」。次の3つを「読み取り」だけにする。
  - Checkout Sessions
  - Subscriptions
  - Customers

  秘密の鍵（sk_live_…）そのものは使わない。
- **3-2 Webhook**：「開発者」→「Webhook」→「エンドポイントを追加」。
  - URL：`https://saww-billing.<名前>.workers.dev/stripe/webhook`
  - 受け取るイベント：checkout.session.completed、customer.subscription.created、customer.subscription.updated、customer.subscription.deleted、invoice.paid
  - 作成後に表示される「署名シークレット」（whsec_…）を STRIPE_WEBHOOK_SECRET に入れる。
- **3-3 支払いリンクの「支払い後」**：今の支払いリンク（https://buy.stripe.com/7sY00jfWlfNp9SX8inbZe07）を編集し、「支払い後」→「カスタマーを自分のウェブサイトにリダイレクト」を選んで、次を入れる。
  `https://saww-billing.<名前>.workers.dev/activate?session_id={CHECKOUT_SESSION_ID}`
  （{CHECKOUT_SESSION_ID} はそのまま入力。Stripe が支払いごとの番号に置き換える）
- 公開鍵と workers.dev の URL を Claude に渡せば、Claude が data/product_tiers.json に次を入れて公開する。この時点で無料版と PRO の区別が始まる。
  - checkout.status = "live"
  - apiBase
  - publicKey
  - portalLink

## 4. ほかの端末でのログイン（Resend、無料枠で足りる）
- https://resend.com でアカウントを作り、送り元のドメインを確認する（DNS に記録を足す）。
- API キーを作って RESEND_API_KEY に入れる。
- ドメインがまだない時は、Resend のテスト用の送り元で自分宛てだけ試せる。
- このサーバーが送るメールは「ログイン用のリンク」だけ（20分・1回だけ有効）。会員でないアドレスには送らず、返事は同じにしている（登録の有無を漏らさない）。

## 5. 特定商取引法に基づく表記と定期購入の表示（v0.59 で組み込み済み）
- **ページ**：legal.html（https://sawwaudio.github.io/audio-ecosystem-sounds-1/legal.html）。中身は data/legal.json から build/make_legal.py が作る。
- **アプリ**：プランの欄にページへのリンク。販売中は、購入ボタンの上に「お申し込みの前に（定期購入の内容）」を出す。中身は次のとおり。
  - 内容・価格・契約期間と自動更新
  - 支払いの時期と方法・提供の時期
  - 解約の方法・返品と返金・動作環境

  確認のチェックを入れるまで、購入ボタンは押せない。
- **オーナーが決めて Claude に渡すもの**：data/legal.json の null の項目。**全部埋まるまで、checkout.status を live にしても課金は始まらない。**
  - 販売事業者（氏名または法人名）
  - 運営統括責任者
  - 所在地・電話番号（個人事業主は「請求があれば遅滞なく開示」にできる）
  - メールアドレス
  - 月額（Stripe の価格と同じ金額）
- 返金なし・月の途中の解約は期間の終わりまで使える、などの方針は案として入れてある。違う場合は Claude に伝える。
- **Stripe でオーナーがすること**：
  1. 「設定」→「ビジネス」→「ビジネスの詳細」の「特定商取引法に基づく表記」に、legal.html の URL を入れる。Stripe の決済画面からリンクされる。
  2. 支払いリンクを編集し、「カスタムテキスト」の「支払いボタンの近く」に次を貼る（定期購入の最終確認の画面に出す内容）。
     `毎月自動で更新され、解約の手続きをするまで続きます（毎回同じ金額）。解約はいつでも、アプリの「支払い・領収書・解約の管理」からできます。次の更新日の前日までに解約すると、次回以降は請求されません。お支払い後の返金はありません。`
  3. 顧客ポータルの解約は「請求期間の終了時にキャンセル」にする（表記の「支払い済みの期間の終わりまで PRO を使えます」と合わせる）。
- Claude は法律の専門家ではないので、文面は消費者庁の資料や専門家で確認する。

## 中身
| ファイル | 内容 |
|---|---|
| worker.js | サーバー本体（Webhook の署名確認・支払いの確認・PRO の証明の発行と更新・ログイン用メール） |
| keygen.mjs | 鍵の組を作る |
| test_worker.mjs | テスト（Stripe と Resend は偽物）。`node server/test_worker.mjs` |
| wrangler.toml.example | 設定のひな形 |

アプリとの通しのテストは build/test_billing_v057.js（支払い → PRO、電波なしでも PRO、改ざんの拒否、ほかの端末でのログイン、解約で FREE、ログアウト）。

## 6. 利用の記録と Readdy の連携（v0.68・server/growth）
ChatGPT 側で作った候補コード（2026-11-11〜13）を取り込んだもの。課金の入口とは別で、D1（USAGE_DB）が無ければ 503 を返すだけ。
- `POST /api/usage/events`：アプリからの利用イベント（app_open・reels_exported など）。Origin が https://sawwaudio.github.io の時だけ受ける。個人を特定しない（ブラウザーごとの乱数）。
- `GET /api/public/{features|sounds|presets|media|releases|pricing}`：Readdy の公式サイトが読む公開カタログ（growth/catalog.json）。
- `POST /api/integrations/readdy/demo-jobs`：Readdy からのデモ生成の依頼（Bearer READDY_DEMO_KEY・Idempotency-Key・1日12件まで）。`GET …/{id}` で状態。
- `POST /api/operator/demo/claim` / `finish`：描く機械（オーナーの Mac など）が列から仕事を取る・返す（Bearer RENDER_SERVICE_KEY・15分のリース）。
- Webhook の中で `billing_fact` に、署名を確かめた Stripe の出来事（checkout_completed・subscription_activated・subscription_renewed・subscription_canceled）を記録する。
- `growth/operator/subscriptions.mjs`：読み取り専用の Stripe 鍵（STRIPE_REPORT_KEY）で PRO の契約者数と月額の総額を取る。手元で実行する（Worker では動かさない）。
- テスト：`cd server/growth && node --test`（9件）、`cd server/growth/operator && node --test`（4件）、`node server/test_worker.mjs`（課金 + 入口4件）。
- 未実装：管理者の承認・却下の画面、Durable Objects、操作履歴、Origin/CSRF の強化。候補コードの ZIP には入っていなかった（設計書で言及のみ）。

## 7. SEMI-PRO と「書き出しは PRO 専用」（v0.74・2026-11-19）
オーナー指示：リール動画の書き出しは全プランで使える（2026-11-20「リール動画の書き出しはフリーでこそ必要」）。FREE（$0）・SEMI-PRO（月額 $5／年額 $50）・PRO（月額 $9.99／年額 $99.99）。米ドル建て・税込。

| | FREE | SEMI-PRO | PRO |
|---|---|---|---|
| 音源 | 無料の音源（product_tiers.json の recordings.free・freeAmbience） | すべて | すべて |
| ミキサー・FX・トラックなどの操作 | — | ✓ | ✓ |
| サンプラー | — | — | ✓ |
| 音声ファイルの書き出し（WAV・AIFF）・プリセットの書き出し | — | — | ✓ |
| リール動画の書き出し・共有（MP4/WebM） | ✓ | ✓ | ✓ |
| ブラウザ内のプレビューと再生 | ✓ | ✓ | ✓ |

- SEMI-PRO の価格 ID：月額 `price_1UdW3YIfqi9dWAQIenmwXziF`・年額 `price_1UdW3fIfqi9dWAQIGb3FQ8ap`。Worker の `SEMI_PRICE_IDS` に両方を入れる（本番の設定変更はオーナーの承認後）。
- `PRICE_IDS` が空のまま `SEMI_PRICE_IDS` だけを入れても、SEMI 以外の価格の契約はこれまでどおり PRO（既存の契約を FREE にしない）。
- 証明（JWT）に `cap` を入れる：PRO は `["export","sampler"]`、SEMI-PRO は `[]`。アプリは plan と cap の両方を見る。
- `POST /export/authorize {token, kind}`（kind は audio・preset。video はアプリが問い合わせない＝全プラン可）：書き出しの直前にアプリが呼ぶ。証明の署名と Stripe の契約状態（KV が1時間より古ければ Stripe に聞き直す）を確かめ、PRO なら5分だけ有効な署名付きの許可（`typ:"export"`）を返す。
  FREE・解約済み・期限切れ・支払い失敗は 403（plan free）、SEMI-PRO は 403（plan semi と SEMI-PRO の証明）、偽造・許可の使い回しは 401。`past_due` は Stripe の再請求の間（期間末まで）許可する（これまでの PRO と同じ扱い）。
- 書き出しのファイルはブラウザの中で作る（サーバーには書き出しのファイル・ダウンロード URL・裏で動く書き出しの仕事がない）。そのためアプリは、書き出しの直前に上の許可を確かめ、許可がなければファイルを作らない・保存しない。
  サーバーに届かない時は、端末にある署名付きの PRO の証明（最長40日・契約期間の終わりまで）で許可する。
- 管理者の無料 PRO（署名付きの管理者パス・登録済み端末）はアプリ側で確かめる。サーバーには問い合わせない。
- 限界：アプリのコードは公開されていてブラウザの中で動くため、開発者ツールでコードを書き換えれば、手元で鳴っている音や映像を取り出すことは技術的には防ぎきれない。この仕組みは、普通の操作・ボタンを隠すだけの迂回・API の直接呼び出し・解約後の証明の使い回しを止めるもの。
- テスト：`node server/test_worker.mjs`（書き出しの認可 19 件を追加）、`node build/test_export_gate_v074.js`（アプリの通し 27 件）。

## 8. 書き出しの守り（2026-12-19・人による操作の確認・1日の上限・書き出しの番号）

オーナー（2026-12-19）：「音源を持ち出しても良い。ただ、勝手に曲を作って書き出しとかされたら困る」。ボットや AI エージェントにアプリを操作させて曲を作り、書き出させることを止める。

- **人による操作の確認**：書き出しの前に Cloudflare Turnstile を出す（多くの人は何も押さずに通る）。鍵を入れるまでは今までどおり（確認は出ない）。
- **1日の上限**：PRO はアカウントごと `EXPORT_DAILY_LIMIT`（既定 200）、無料のリール動画などは IP ごと `EXPORT_ANON_DAILY_LIMIT`（既定 50）。IP はハッシュにして数えるだけ。
- **書き出しの番号**：許可ごとに番号（xid）を作り、KV の `xlog:<番号>` に「誰の（顧客 ID または IP のハッシュと端末の乱数 ID）・いつ・何を」を約13か月残す。アプリは書き出した WAV・AIFF の情報欄（WAV は LIST/INFO の ISRC＝出どころ、AIFF は ANNO）にこの番号を書き込む。音は変えない。ネットに出回った曲の情報欄に番号があれば、`npx wrangler kv key get --binding SAWW_KV xlog:<番号>` で出どころが分かる。

### 始め方（オーナーが行う。Claude は鍵を入力しない）

1. Cloudflare のダッシュボード →「Turnstile」→「ウィジェットを追加」。ホスト名に `sawwaudio.github.io`（デスクトップ版・ストア版があればそのホスト名も）、モードは「マネージド」。
2. 出てきた**秘密の鍵**を `npx wrangler secret put TURNSTILE_SECRET` で課金の確認サーバーに入れて、デプロイする。
3. 出てきた**サイトキー**（公開してよい方）を `data/product_tiers.json` の `checkout.turnstileSiteKey` に入れ、本体の `ae-tiers` に埋め込み直す（サイトキーは秘密ではないので、Claude に渡して頼んでよい）。

順番は 2 → 3（サーバーが先）。逆にすると、アプリは確認を出すが、サーバーが確認を求めない（害はない）。

### 限界（正直に）

- ブラウザーで鳴っている音は、画面録画や録音機で録れる。これは止められない。止められるのは「アプリの書き出しを、人の操作なしで自動で回すこと」。
- 情報欄の番号は、編集ソフトで消せる。消されていない時の手がかり、という位置づけ。
- アプリのコードを書き換えて確認を飛ばすことはできてしまう（判断がブラウザーの中にあるため）。サーバー側の上限と記録、規約（第6条）で抑える。
