# せきゆ びちくん

日本の石油備蓄日数を見やすく表示する非公式サイト（bichikun.com）。

- `public/` … サイト本体。`data.csv` が日次データ
- `public/naze.css` … 3ページ共通のコーナー「なんでためるの？」「いつから始まったの？」の見た目。文章と絵は `public/index.html`、`world/page.html`、`gaika/page.html` の `id="naze"` にある
- `update.py` … PDFから読み取った数字を確かめて `data.csv` に足す（`add`）、形と新しさを調べる（`check`）
- `og.py` … Xなどに貼ったときに出る画像 `og.png` を作る（数字が変わるたびにGitHubで自動実行）
- `world/` … 姉妹ページ「世界のせきゆ びちくん」（bichikun.com/world）の材料。`update.py` が数字を取り、`build.py` が `public/world/index.html` を組み立てる
- `.github/workflows/world.yml` … 日本とヨーロッパの29か国を毎日取り直す。米EIAの7か国は3か月ごとに手で足す（`python3 world/update.py eia …` のあと `python3 world/build.py`）
- `gaika/` … 姉妹ページ「外貨準備、あとどれくらい？」（bichikun.com/gaika）の材料。`update.py` が財務省と税関の数字を取り、`build.py` が `public/gaika/index.html` を、`og.py` がシェア用画像を作る
- `.github/workflows/gaika.yml` … 外貨準備のページを毎日取り直す。変わったときだけ保存し、おかしいときだけ失敗する
- `kome/` … 姉妹ページ「備蓄米、あとどれくらい？」（bichikun.com/kome）の材料。農水省の会議資料（PDF）から `stock.csv`（年ごとの在庫）と `now.json`（年産別と計画）に手で写し、`build.py` と `og.py` で組み立てる。読み終えた会議は `meetings.txt` に足す
- `.github/workflows/kome.yml` … 新しい会議資料が出ていないかを毎日見張る。2週間たっても反映されていないとき、在庫の数字が古いときだけ失敗する
- `gaika-sekai/` … 姉妹ページ「世界の外貨準備、どの国にどれだけ？」（bichikun.com/gaika-sekai）の材料。`update.py` が世界銀行の数字を取り、`build.py` が `public/gaika-sekai/index.html` を、`og.py` がシェア用画像を作る。地図は `world/map.json`、円のレートと日本の新しい金額は `gaika/` のものを使う
- `.github/workflows/gaika-sekai.yml` … 世界の外貨準備のページを毎日取り直す。変わったときだけ保存し、おかしいときだけ失敗する
- `.github/workflows/watch.yml` … 毎日の見張り。更新が止まったときだけ失敗する

出典：資源エネルギー庁「石油備蓄の状況（推計値の速報）」をもとに加工
