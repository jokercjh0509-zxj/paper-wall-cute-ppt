---
name: paper-wall-cute-ppt
description: 制作"纸墙可爱风"中文 PPT（暖白纸底、纸墙紫门线稿、绘本风可爱插画、宋体标题），输出可编辑 PPTX（带讲稿）和 PDF。用户说"做一份纸墙风/可爱风 PPT""用 paper-wall-cute 风格做演示""按这个风格做课件/分享/汇报"时使用。依赖 ppt-master skill 做质量检查和导出。
---

# 纸墙可爱风 PPT

用 Python 写 `deck.py` 描述每一页 → 生成 SVG → ppt-master 检查并导出可编辑 PPTX（含讲稿）→ 渲染 PDF。

**目标水准**：每张正文页 = 标题 + 章节胶囊 + 右上角一张有主角的可爱插画 + 2–4 个内容块（推导链、卡片、误区框、时间线、提示条、小图表），内容铺到页面下沿附近；封面和章节页是大场景插画。只摆一列要点、下半页空着，就没达到这套风格的水准。插画由 Codex 按同一张主角定妆图逐张生成；自带纸墙线稿只用于占位或用户不想花额度时兜底。

下文 `<skill>` 指本 skill 所在目录，`$PY` 指 `check_env.sh` 打印的 Python。

## 流程

1. **检查环境**：`bash <skill>/scripts/check_env.sh`。缺什么就按提示直接替用户装（ppt-master、librsvg、ghostscript、imagemagick），装完重跑，全部 OK 才继续。用户不用提前装依赖。机器上没有 Homebrew 时，安装要输入开机密码，请用户自己在终端运行 https://brew.sh 首页那条命令，装好后你再继续。
2. **问清内容**（缺了才问，一次问完）：主题和听众、时长或页数、章节划分、分享人署名、插画主角是谁（一只猫、一个小人、吉祥物……）、成品文件名。用户已给大纲或文稿就直接用。
3. **建项目**：`bash <skill>/scripts/new_project.sh <英文项目名> <父目录>`。会建好 `<项目名>_ppt169_<日期>/`，复制自带插画，并放一份 10 页示例 `deck.py`（6 种高密度正文页）。
4. **写 deck.py**：把示例换成真实内容。每张正文页先从 `references/recipes.md` 选一个配方再填内容；函数参数见 `references/layouts.md`，风格和文字规则见 `references/style.md`。插画位先放自带线稿占位。
5. **预览**：在项目目录运行 `$PY deck.py --preview`，看 `preview/*.png`。报"太长/太多/出界/重叠"就删字或拆页，**不要缩小字号**；提示"页面偏空"就按配方补内容块（不阻断，但原版每页都是满的）。
6. **画插画**（按 `references/illustration.md`）：先算总张数（定妆图 1 + 封面 1 + 章节页 + 正文页），连同"每张约 2–5 分钟、用你自己的 Codex 额度"告诉用户，得到同意再画。顺序：`scenes.json` 写 `cast` + `cast_sheet` → 出主角定妆图给用户确认 → 存进 `ref/` → 每页一个场景（正文页 `ratio`≈3 放 `SLOT_TOP_RIGHT`，封面/章节页≈1.3）→ 先出一张正文插画确认风格 → 再逐张出图，替换占位图。用户不想花额度时，保留自带线稿并说明效果会弱于原版。
7. **写出并导出**：`$PY deck.py --write`，然后 `bash <skill>/scripts/export.sh <项目> <成品名> [--hide 页码,页码]`。成品在 `<项目>/delivery/`：`成品名.pptx`、`成品名.pdf`、`成品名_压缩版.pdf`。
8. **交付前检查**：看一遍 PDF（每页都要过目），确认导出日志里"坏链接 无""缺讲稿的页 无"。告诉用户三个文件的路径。

## 硬规则

- 字号不缩小，内容放不下就删屏幕字、细节进讲稿。每页都写讲稿（`notes()`，≥40 字）。
- ppt-master 的检查不通过时改 `deck.py`，**不要修改或绕过 ppt-master 的检查脚本和 attribution_guard**。
- 紫色只给门和链接；插画里不出现任何文字。
- 用户要改某几页时，只改那几页并重新预览那几页；不要顺手重排别的页。
- 屏幕上的数据、法规、引文要有真实来源（`src=`），没核实的不上屏。
- 自带插画和风格参考图只在本 skill 内使用。

## 文件

| 路径 | 内容 |
|---|---|
| `scripts/check_env.sh` | 环境检查 |
| `scripts/new_project.sh` | 新建项目 |
| `scripts/svglib.py` | 版式库（`Deck` 及各版式函数、检查、预览） |
| `scripts/export.sh` | 检查 + 导出 PPTX/PDF/压缩版 PDF |
| `scripts/post_pptx.py` | 导出后修整：文字框加宽（防 WPS 换行）、链接、隐藏页、讲稿检查 |
| `scripts/make_prompts.py` / `gen_illus.sh` / `cutout.sh` | 插画提示词、Codex 出图、抠透明底 |
| `scripts/zine_art.py` / `zine_style.py` | 重画纸墙线稿母题 |
| `assets/art/` | 自带线稿插画与纸底 |
| `assets/style_ref/` | 插画风格参考图 |
| `assets/prompts/00_common_style.md` | 插画公共风格提示词 |
| `references/example_deck.py` | 10 页示例，含 6 种高密度正文页（new_project 会复制成 deck.py） |
| `references/recipes.md` | 页面配方与密度标准（做正文页先看这个） |
| `references/layouts.md` | 版式函数速查 |
| `references/style.md` | 风格与文字规则 |
| `references/illustration.md` | 插画生成流程 |

## 常见问题

- 找不到 ppt-master：设置 `export PPT_MASTER_DIR=/path/to/ppt-master` 后重跑。
- 预览里中文字体和最终 PPT 不同：预览用本机字体，PPTX 指定 SimSun / 微软雅黑；Mac 上没有这两种字体时 PowerPoint/Keynote 会替换，版面以 PDF 为准。
- 导出报 `--quick-generate requires a passing final SVG quality report`：先跑 `deck.py --write`，再用 `export.sh` 导出（它会先生成检查报告）。
