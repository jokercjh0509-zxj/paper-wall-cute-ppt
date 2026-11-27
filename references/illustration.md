# 插画：每页一张有主角的可爱插画

原版的水准来自插画：**每张正文页右上角一张、封面和每个章节页一张大场景**，同一个主角贯穿全稿。自带的纸墙线稿只用来排版阶段占位，或在用户不想花额度时兜底。

## 先算张数、告诉用户

张数 = 1（定妆图）+ 封面 1 + 章节数 + 正文页数 + 结尾 1（可选）。每张约 2–5 分钟，**消耗用户自己的 Codex 额度**。开始前把张数和大致耗时告诉用户；用户只想要一部分，就优先画封面、章节页和重点正文页，其余用自带线稿。

## 自带线稿（占位 / 兜底）

`images/art_*.png` 是纯线稿：纸墙、紫色拱门、小墨色人、断续地平线，不带文字。

想要同一套线稿的新母题（墙、门、台阶、岔路），可以改 `scripts/zine_art.py` 里的母题函数后重画：

```bash
$PY -I <skill>/scripts/zine_art.py --list
$PY -I <skill>/scripts/zine_art.py --out <项目>/images cover fork3
```

它会打印每张图在 1280×720 页面里的建议 x/y/w/h。

## 让 Codex 画可爱风插画

这类插画是有角色的绘本风（干笔墨线、淡水彩、腮红），一张一张用 Codex 的图像生成画，**每张约 2–5 分钟，消耗本人的 Codex 额度**。

### 1. 先出主角定妆图

先和用户定主角（一只猫、一个小人、吉祥物……）。用户有真实原型（如自家宠物）时，按用户的文字描述画卡通版；用真实照片当参考图要先经用户同意。在 `scenes.json` 里写 `cast`（一句英文外形描述）和 `cast_sheet`（定妆图要画什么，例如正面、侧面、两三个表情），然后：

```bash
$PY -I <skill>/scripts/make_prompts.py <项目>                 # 自动在最前面加一张 cast_model_sheet
bash <skill>/scripts/gen_illus.sh <项目> cast_model_sheet
```

把 `images/cast_model_sheet.png` 给用户看。满意后：

```bash
mkdir -p <项目>/ref && cp <项目>/images/cast_model_sheet.png <项目>/ref/cast_model_sheet.png
$PY -I <skill>/scripts/make_prompts.py <项目>                 # 重写提示词，之后每张都带上定妆图做参考
```

之后每张插画都会把定妆图当第 1 张参考图，主角才不会每张长得不一样。没有定妆图只靠文字描述，一致性明显变差。不满意就改 `cast_sheet` 重出这一张。

### 2. 写 scenes.json

放在项目目录：

```json
{
  "cast": "A small round cream-colored cat with a purple collar. Big round head, short legs.",
  "cast_sheet": "The cat from the front, from the side, and three expressions: happy, curious, sleepy.",
  "scenes": [
    {"name": "img_agenda", "topic": "会前发议题", "ratio": 3.0,
     "desc": "The cat sits at a tiny desk and drops one folded note into a mail slot in the paper wall next to the purple door."},
    {"name": "img_timer", "topic": "一分钟更新", "ratio": 1.1,
     "desc": "The cat holds up a big round kitchen timer, looking proud. A small ink silhouette person waits beside it."}
  ]
}
```

- `name`：英文、数字、下划线；生成后是 `images/<name>.png`，透明底版本 `images/<name>_t.png`。
- `ratio`：画面内容的宽高比，按要放的空位定：正文页右上角 ≈3（最常用），右下角 ≈2.5，右半栏 ≈1.1，封面、章节页 ≈1.3。
- `cast_sheet`：写了才会生成定妆图；定妆图只画主角，不带纸墙和道具。
- `desc`：英文描述主角在做这一页讲的事。不要写任何要出现在图里的文字。
- 想自己控制构图就在 `desc` 里写 `COMPOSITION: ...`，否则自动加默认构图要求。

### 3. 生成提示词、出图、抠图

```bash
$PY -I <skill>/scripts/make_prompts.py <项目>              # 写 logs/<名>.prompt.txt
bash <skill>/scripts/gen_illus.sh <项目> img_agenda         # 定妆图之后，先出一张正文插画看效果
bash <skill>/scripts/gen_illus.sh <项目> img_timer img_x    # 满意后再出其余的
```

- 生成失败看 `logs/<名>.log`。
- 抠图残留纸色边：`FUZZ=4% bash <skill>/scripts/cutout.sh images/<名>.png`。
- 同时出几张：`JOBS=2 bash gen_illus.sh …`（更快，但额度消耗一样）。

### 4. 放进页面

```python
d.page('agenda', '01　怎么做', '会前发议题', [...], art=('img_agenda_t.png', SLOT_TOP_RIGHT))  # 替换占位的 art_*.png
d.section('s1', '01', '为什么长', art='img_sec1_t.png')     # 章节页大场景
d.cover('内部分享', ['标题'], art='img_cover_t.png')        # 封面
```

### 出图的经验

- 一张一张出、一张一张看，不要一次排十几张。不满意就改那一张的 `desc` 重出，别的不动。
- 常见毛病：图里冒出字母或数字、角色变了样、紫色用到门以外、画面太满。改法是在 `desc` 末尾补一句明确的禁止（如 `No letters or numbers anywhere.`）。
- 公共风格要求在 `assets/prompts/00_common_style.md`，一般不用改；要换整体配色才改它。
