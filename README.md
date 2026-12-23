# せきゆ びちくん

日本の石油備蓄日数を見やすく表示する非公式サイト（bichikun.com）。

- `public/` … サイト本体。`data.csv` が日次データ
- `update.py` … PDFから読み取った数字を確かめて `data.csv` に足す（`add`）、形と新しさを調べる（`check`）
- `og.py` … Xなどに貼ったときに出る画像 `og.png` を作る（数字が変わるたびにGitHubで自動実行）
- `.github/workflows/watch.yml` … 毎日の見張り。更新が止まったときだけ失敗する

出典：資源エネルギー庁「石油備蓄の状況（推計値の速報）」をもとに加工
