#!/bin/bash
# 检查做这套 PPT 需要的工具。用法：bash check_env.sh
source "$(dirname "$0")/_env.sh"
ok=1
say() { printf '%-16s %s\n' "$1" "$2"; }
if [ -n "$PPT_MASTER_DIR" ] && [ -f "$PPT_MASTER_DIR/scripts/svg_to_pptx.py" ]; then
  say ppt-master "OK  $PPT_MASTER_DIR"
else
  say ppt-master "缺：git clone --depth 1 https://github.com/hugohe3/ppt-master ~/ppt-master-src && mkdir -p ~/.codex/skills && cp -R ~/ppt-master-src/skills/ppt-master ~/.codex/skills/ppt-master && cd ~/.codex/skills/ppt-master && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt（已装在别处就设置 PPT_MASTER_DIR）"; ok=0
fi
if "$PY" -I -c 'import PIL, numpy, pptx' 2>/dev/null; then say python "OK  $PY"; else
  say python "缺 Pillow/numpy/python-pptx：$PY -m pip install pillow numpy python-pptx（或按 ppt-master 说明建 .venv）"; ok=0; fi
for t in rsvg-convert:librsvg gs:ghostscript; do
  c=${t%%:*}; p=${t##*:}
  if command -v "$c" >/dev/null; then say "$c" OK; else say "$c" "缺：brew install $p"; ok=0; fi
done
if command -v magick >/dev/null || command -v convert >/dev/null; then say imagemagick OK; else say imagemagick "缺：brew install imagemagick"; ok=0; fi
if command -v codex >/dev/null; then say codex "OK（用于生成插画；不画新插画可不装）"; else say codex "未找到（只用自带插画可以忽略）"; fi
fc-list 2>/dev/null | grep -qi -E 'simsun|songti|noto serif cjk' || say 字体 "提示：预览用系统宋体/苹方替代；PPT 在 Windows 上会用 SimSun/微软雅黑"
if [ $ok = 1 ] && [ -f "$PPT_MASTER_DIR/scripts/attribution_guard.py" ]; then
  "$PY" -I "$PPT_MASTER_DIR/scripts/attribution_guard.py" >/dev/null 2>&1 && say attribution OK || { say attribution "ppt-master 的 attribution_guard 未通过，请按它的提示处理"; ok=0; }
fi
[ $ok = 1 ] && echo "环境就绪" || { echo "请先补齐上面缺的项"; exit 1; }
