#!/bin/bash
# 新建一份纸墙可爱风 PPT 项目。用法：bash new_project.sh <项目名(英文/拼音)> [父目录，默认当前目录]
# 结果：<父目录>/<项目名>_ppt169_<日期>/，含 svg_output notes images ref prompts logs，以及 deck.py 起步稿
set -e
source "$(dirname "$0")/_env.sh"
name="$1"; parent="${2:-$PWD}"
[ -n "$name" ] || { echo "用法：bash new_project.sh <项目名> [父目录]"; exit 1; }
[ -f "$PPT_MASTER_DIR/scripts/project_manager.py" ] || { echo "找不到 ppt-master，先跑 check_env.sh"; exit 1; }
mkdir -p "$parent"
"$PY" -I "$PPT_MASTER_DIR/scripts/attribution_guard.py" >/dev/null
"$PY" -I "$PPT_MASTER_DIR/scripts/project_manager.py" init "$name" --format ppt169 --dir "$parent" --quick-generate
P="$(ls -dt "$parent/${name}_ppt169_"* | head -1)"
mkdir -p "$P/images" "$P/notes" "$P/ref" "$P/prompts" "$P/logs" "$P/svg_output"
cp -n "$SKILL_DIR"/assets/art/*.png "$P/images/"
cp -n "$SKILL_DIR"/assets/style_ref/*.png "$P/ref/"
if [ ! -f "$P/deck.py" ]; then
  sed "s#__SKILL_SCRIPTS__#$SKILL_DIR/scripts#" "$SKILL_DIR/references/example_deck.py" > "$P/deck.py"
fi
echo "项目已建好：$P"
echo "下一步：编辑 $P/deck.py，然后 cd 进去运行  \"$PY\" deck.py --preview"
