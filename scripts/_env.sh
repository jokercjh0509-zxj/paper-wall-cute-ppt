# 被其他脚本 source：定位 ppt-master 和 Python。可用环境变量覆盖：PPT_MASTER_DIR、PY
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -z "$PPT_MASTER_DIR" ]; then
  for d in "$HOME/.codex/skills/ppt-master" "$HOME/.agents/skills/ppt-master" "$HOME/.claude/skills/ppt-master"; do
    [ -f "$d/scripts/svg_to_pptx.py" ] && PPT_MASTER_DIR="$d" && break
  done
fi
if [ -z "$PY" ]; then
  if [ -x "$PPT_MASTER_DIR/.venv/bin/python3" ]; then PY="$PPT_MASTER_DIR/.venv/bin/python3"; else PY="$(command -v python3)"; fi
fi
export PPT_MASTER_DIR PY SKILL_DIR
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.npm-global/bin:$PATH"
