#!/bin/bash
# 把纸色底的插画抠成透明底并裁掉空白。用法：bash cutout.sh 输入.png [输出.png，默认 输入_t.png]
# 从四角向内泛洪，只去掉和背景连通的纸色，人物内部的白色保留。FUZZ 默认 2%，边缘残留纸色可调到 3%–5%。
set -e
in="$1"; out="${2:-${1%.png}_t.png}"; FUZZ="${FUZZ:-2%}"
IM=magick; command -v magick >/dev/null || IM=convert
bg="$($IM "$in" -format '%[pixel:p{3,3}]' info:)"
$IM "$in" -alpha set -bordercolor "$bg" -border 2 -fuzz "$FUZZ" -fill none -draw 'color 0,0 floodfill' \
  -shave 2x2 -trim +repage "$out"
echo "$out $($IM "$out" -format '%wx%h' info:)"
