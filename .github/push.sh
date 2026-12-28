#!/usr/bin/env bash
# 自動更新のコミットを送る。ほかの自動更新と重なって断られたら、相手の変更を取りこんでから送り直す
# 使い方: bash .github/push.sh [ブランチ名]（なければ main）
set -euo pipefail
branch=${1:-main}
tries=6
for i in $(seq "$tries"); do
  # 同じ場所を両方が変えたときは、待っても直らないのでここで失敗させる
  git fetch -q origin "$branch" && { git rebase -q FETCH_HEAD || { git rebase --abort; echo "::error::ほかの更新と同じ場所が変わっていて、合わせられない"; exit 1; }; git push && exit 0; }
  [ "$i" = "$tries" ] && break
  echo "ほかの更新と重なったので、少し待ってやり直す（$i 回目）"
  sleep $((i * ${WAIT:-2} + RANDOM % 3))
done
echo "::error::$tries 回やっても送れなかった"
exit 1
