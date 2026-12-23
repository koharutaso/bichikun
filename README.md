# せきゆ びちくん

日本の石油備蓄日数を見やすく表示する非公式サイト（bichikun.com）。

- `public/` … サイト本体。`data.csv` が日次データ
- `update.py` … 資源エネルギー庁の速報PDFを読んで `data.csv` を更新。おかしな数字なら書き込まずに失敗する
- `.github/workflows/update.yml` … 毎日2回の自動更新

出典：資源エネルギー庁「石油備蓄の状況（推計値の速報）」
