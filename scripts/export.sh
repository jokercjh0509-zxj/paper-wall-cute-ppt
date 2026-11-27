#!/bin/bash
# 导出：svg_output + notes → 可编辑 PPTX（含讲稿）+ PDF + 压缩版 PDF
# 用法：bash export.sh <项目目录> [成品文件名，默认项目名] [--hide 12,13]
# 先运行 deck.py --write。成品放在 <项目目录>/delivery/
set -e
source "$(dirname "$0")/_env.sh"
P="$(cd "$1" && pwd)"; shift
NAME="$(basename "$P")"
if [ -n "$1" ] && [ "${1#--}" = "$1" ]; then NAME="$1"; shift; fi
HIDE=(); [ "$1" = "--hide" ] && HIDE=(--hide "$2")
D="$P/delivery"; mkdir -p "$D"
cd "$P"
ls svg_output/*.svg >/dev/null 2>&1 || { echo "svg_output/ 里没有页面，先运行 deck.py --write"; exit 1; }

echo "== 1/5 虚线收口"
"$PY" -I "$SKILL_DIR/scripts/dashfix.py" svg_output
echo "== 2/5 ppt-master 质量检查"
"$PY" -I "$PPT_MASTER_DIR/scripts/attribution_guard.py" >/dev/null
"$PY" -I "$PPT_MASTER_DIR/scripts/svg_quality_checker.py" . --quick-generate --canonical-authoring --stage final --json > logs/checker.json 2>&1 || {
  "$PY" -I "$PPT_MASTER_DIR/scripts/svg_quality_checker.py" . --quick-generate --canonical-authoring --stage final 2>&1 | grep -E "ERROR|WARN" | head -20; echo "检查未通过：按上面提示改 deck.py 后重跑 --write 和导出（完整结果 logs/checker.json）"; exit 1; }
echo "检查通过"
echo "== 3/5 导出 PPTX"
"$PY" -I "$PPT_MASTER_DIR/scripts/svg_to_pptx.py" . --quick-generate --with-notes > logs/export.txt 2>&1 || { tail -30 logs/export.txt; exit 1; }
X="$(ls -t exports/*.pptx | head -1)"
"$PY" -I "$SKILL_DIR/scripts/post_pptx.py" "$X" "$D/$NAME.pptx" "${HIDE[@]}"
echo "== 4/5 PDF"
R="$P/logs/render"; rm -rf "$R"; mkdir -p "$R/images"
find images -maxdepth 1 -type f -name '*.png' -exec cp {} "$R/images/" \;
for f in svg_output/*.svg; do sed 's#\.\./images/#images/#g' "$f" > "$R/$(basename "$f")"; done
( cd "$R" && rsvg-convert -f pdf -o "$D/$NAME.pdf" $(ls *.svg | sort) )
echo "== 5/5 压缩版 PDF"
gs -q -dNOPAUSE -dBATCH -sDEVICE=pdfwrite -dPDFSETTINGS=/printer -dDownsampleColorImages=true -dColorImageResolution=200 \
  -dAutoFilterColorImages=false -sColorImageFilter=DCTEncode -dJPEGQ=85 -sOutputFile="$D/${NAME}_压缩版.pdf" "$D/$NAME.pdf"
ls -lh "$D"
