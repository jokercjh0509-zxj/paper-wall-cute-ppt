#!/bin/bash
# 用 Codex 生成插画并抠成透明底。用法：bash gen_illus.sh <项目目录> <图片名> [图片名…]
# 先运行 make_prompts.py 写好 logs/<名>.prompt.txt。每张图约 2–5 分钟，消耗本人 Codex 额度。
# 结果：images/<名>.png（原图）和 images/<名>_t.png（透明底，排版时用这张）
# 可选：CODEX_MODEL=xxx 指定模型；FUZZ=3% 调抠图容差；JOBS=2 同时跑几张（默认 1）
source "$(dirname "$0")/_env.sh"
P="$(cd "$1" && pwd)"; shift
command -v codex >/dev/null || { echo "找不到 codex 命令"; exit 1; }
one() {
  n="$1"; cd "$P" || return 1
  [ -f "logs/$n.prompt.txt" ] || { echo "$n 缺 logs/$n.prompt.txt，先跑 make_prompts.py"; return 1; }
  args=(); while read -r r; do [ -n "$r" ] && args+=(-i "$r"); done < "logs/$n.refs"
  codex exec ${CODEX_MODEL:+-m "$CODEX_MODEL"} --skip-git-repo-check -s workspace-write -C "$P" \
    -o "logs/$n.last.txt" "${args[@]}" < "logs/$n.prompt.txt" > "logs/$n.log" 2>&1
  if [ -s "images/$n.png" ]; then
    bash "$SKILL_DIR/scripts/cutout.sh" "images/$n.png" "images/${n}_t.png" && echo "$n OK $(date +%H:%M:%S)"
  else
    echo "$n 失败：没有生成 images/$n.png，看 logs/$n.log"
  fi
}
J=${JOBS:-1}; i=0
for n in "$@"; do
  one "$n" &
  i=$((i+1)); [ $((i % J)) = 0 ] && wait
done
wait
