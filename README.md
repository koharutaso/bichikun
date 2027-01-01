# せきゆ びちくん

日本の石油備蓄日数を見やすく表示する非公式サイト（bichikun.com）。

- `public/` … サイト本体。`data.csv` が日次データ
- `public/naze.css` … 3ページ共通のコーナー「なんでためるの？」「いつから始まったの？」の見た目。文章と絵は `public/index.html`、`world/page.html`、`gaika/page.html` の `id="naze"` にある
- `public/index.html` の `YASUMI` … 祝日や年末年始で国の発表が止まっている間に出す、時期に合わせたことば。休みの日は計算で出す。休みあけに平日が2日すぎても新しい数字がなければ「更新が遅れています」に戻る
- `update.py` … PDFから読み取った数字を確かめて `data.csv` に足す（`add`）、形と新しさを調べる（`check`）
- `hitokoto.py` … 大きな数字の下の吹き出し「ひとこと答え」の文と見た目。各ページの `build.py` が使い、数字が変わると文も変わる。石油のページだけは `public/index.html` に同じものがある
- `og.py` … Xなどに貼ったときに出る画像 `og.png` を作る（数字が変わるたびにGitHubで自動実行）
- `world/` … 姉妹ページ「世界のせきゆ びちくん」（bichikun.com/world）の材料。`update.py` が数字を取り、`build.py` が `public/world/index.html` を組み立てる
- `.github/workflows/world.yml` … 日本とヨーロッパの29か国を毎日取り直す。米EIAの7か国は3か月ごとに手で足す（`python3 world/update.py eia …` のあと `python3 world/build.py`）
- `gaika/` … 姉妹ページ「外貨準備、あとどれくらい？」（bichikun.com/gaika）の材料。`update.py` が財務省と税関の数字を取り、`build.py` が `public/gaika/index.html` を、`og.py` がシェア用画像を作る
- `.github/workflows/gaika.yml` … 外貨準備のページを毎月8日に取り直す（公表が遅い月だけ13日にもう一度）。おかしいときだけ失敗する
- `kome/` … 姉妹ページ「備蓄米、あとどれくらい？」（bichikun.com/kome）の材料。農水省の会議資料（PDF）から `stock.csv`（年ごとの在庫）と `now.json`（年産別と計画）に手で写し、`build.py` と `og.py` で組み立てる。更新は年1回、例年7月末の会議資料が出たあと
- `.github/workflows/kome.yml` … 備蓄米のページの年1回の更新を忘れないための見張り。8月から12月の10日に、その年の数字がまだなければ失敗する
- `nenkin/` … 姉妹ページ「年金の積立金、あとどれくらい？」（bichikun.com/nenkin-tsumitate）の材料。`update.py` がGPIFの数字を取り、`build.py` がページを、`og.py` がシェア用画像を作る。年金総額と人口は `page.html` の `PAY` と `POP`（年1回、手で直す）
- `.github/workflows/nenkin.yml` … GPIFのページを毎日見に行く。変わったときだけ保存し、おかしいときだけ失敗する
- `gomi/` … 「ごみの埋立地、あと何年で満杯？」（bichikun.com/gomi）の材料。`update.py` が環境省のPDFを読み（`.github/workflows/gomi.yml` で週1回）、`build.py` と `og.py` で組み立てる。`area.csv`（首都圏などの年数）と `page.html` の産業廃棄物の年数は、年1回手で足す。ほかのページからのリンクは貼らない
- `gaika-sekai/` … 姉妹ページ「世界の外貨準備、どの国にどれだけ？」（bichikun.com/gaika-sekai）の材料。`update.py` が世界銀行の数字を取り、`build.py` が `public/gaika-sekai/index.html` を、`og.py` がシェア用画像を作る。地図は `world/map.json`、円のレートと日本の新しい金額は `gaika/` のものを使う
- `.github/workflows/gaika-sekai.yml` … 世界の外貨準備のページを年1回、11月20日に取り直す。取れなかったら12月20日にもう一度。それでもだめなときと、数字がおかしいときは失敗する。すぐ取り直したいときは、手動で動かす
- 世界の2ページの「国別ランキング」の表は、`world/build.py` と `gaika-sekai/build.py` がはじめからHTMLに書きこむ（検索エンジンが読めるように）。数字の書きかたは `page.html` の関数とそろえる
- `gas/` … 姉妹ページ「天然ガス、あとどれくらい？」（bichikun.com/gas）の材料。資源エネルギー庁のPDFを週1回読み、`update.py` で確かめて足す。`build.py` がページを、`og.py` がシェア用画像を作る。発電用LNGの年間消費は `build.py` の `YEAR_USE`（手で直す）
- `.github/workflows/gas.yml` … 天然ガスの数字が変わったらページを作り直す。毎日見張り、更新が止まったときだけ失敗する
- `kaikyo/` … 姉妹ページ「世界の今の海峡通行量」（bichikun.com/kaikyo）の材料。`update.py` がIMF PortWatchの公式APIから最近4週間分だけを取り、`build.py` がページを、`og.py` がシェア用画像を作る。地図の `map.json` は `map.py` が `world/map.json` から作る（海峡を変えたときだけ）。`about.html` は運営者情報のページで、まだ出していない（`build.py` の `ABOUT`）
- `.github/workflows/kaikyo.yml` … 海峡通行量のページを週1回（水曜の朝）更新する。おかしいときだけ失敗する。2027年1月から3月は、データ元の更新停止の予定があるので古くても失敗にしない
- `all/` … まとめのページ「日本の備蓄ぜんぶ」（bichikun.com/all）の材料。このページだけのデータはなく、`build.py` が石油・天然ガス・備蓄米・外貨準備・年金のCSVを読んで `public/all/index.html` を、`og.py` がシェア用画像を作る
- `.github/workflows/all.yml` … 5つの数字のどれかが更新されたら、まとめのページを作り直す
- `denki/` … 「電気、いま足りてる？」（bichikun.com/denki）の材料。`page.html` を `build.py` が `public/denki/index.html` に組み立てる。数字は入れず、開いたときに `/denki/now` から読む。シェア用画像は数字なしの1枚で、見た目を変えたときだけ `og.py` で作る
- `functions/denki/now.js` … `/denki/now` の中身。Cloudflare Pages Functions で動き、電力広域的運営推進機関の「広域予備率Web公表システム」のCSVを読んで、10分使いまわす。30分ごとにサイトを作り直すと無料枠（月500回）をこえるので、この形にした
- `.github/workflows/denki.yml` … 電気の数字の見張り。1日1回 `/denki/now` を見て、止まっているときだけ失敗する
- `.github/push.sh` … 自動更新のコミットを送る共通の処理。ほかの自動更新と重なって断られたら、取りこみ直して送り直す
- `.github/workflows/watch.yml` … 毎日の見張り。更新が止まったときだけ失敗する

出典：資源エネルギー庁「石油備蓄の状況（推計値の速報）」をもとに加工
