# 版式函数速查（scripts/svglib.py）

画布 1280×720。所有文字的 y 是**基线**。文字不会自动缩小：断言报"太长/太多"时删屏幕字或拆页，细节挪进讲稿。

```python
import os, sys
sys.path.insert(0, '<skill>/scripts')      # new_project.sh 已替换好
from svglib import *
d = Deck(os.path.dirname(os.path.abspath(__file__)))   # 右上角放 logo：Deck(..., logo='logo.png')，图放 images/
...
d.run()
```

`name` 是页名：只用小写字母、数字、下划线，全稿不重复（链接和文件名都用它）。
`pill` 是页眉淡紫胶囊里的章节名，惯例写 `'01　章节名'`（中间是全角空格）。
`notes` 用 `notes()` 拼，每页都要写，少于 40 字导出时会报"缺讲稿"。

## 封面 / 章节 / 结尾

| 函数 | 参数 | 限制 |
|---|---|---|
| `d.cover(tag_text, title_lines, speaker='', nav=(), art='art_cover.png', box=None, size=76, notes=None)` | `title_lines` 最多 2 行；`nav` 是封面底部的目录小字 | 每行约 6 个汉字（76 号字） |
| `d.section(name, small, big, sub='', art=None, box=None, notes=None)` | `small` 是编号如 `'01'`；`big` 章节名；`sub` 一句导语；`art` 不填时按顺序轮换 4 张章节插画 | 章节名 ≤4 字；导语约 20 字 |
| `d.ending(big='谢谢', sub='欢迎提问交流', art='art_end.png', notes=None)` | | |

`art` 可换成你自己的图（放 `images/`）；`box=(x, y, w, h)` 可手动指定位置，否则自动等比放进右半区。

## 正文版式

所有正文页都有：`src='来源说明'`（页脚来源行）、`chip='标签'`（页眉胶囊右侧的小标签）、`notes=`。标题 ≤ 约 18 个字。

| 函数 | 用途 | 参数要点 |
|---|---|---|
| `d.points(name, pill, title, items, lead=None, size=22, art=None)` | 要点列表 | `items` 是字符串列表，或 `('文字', {'fill': RED, 'bold': True})`；`lead` 标题下一句引言；`art=('图.png', SLOT_RIGHT)` 时文字自动让出右侧 |
| `d.two(name, pill, title, left, right, size=20, art=None, top=248)` | 两栏对比 | `left/right = [('小标题', ['要点', …]), …]`，小标题可为 `None` |
| `d.cards(name, pill, title, cards, foot=None)` | 两张并排卡片 | `cards = [(标题, 标题色, 底色, 标记, [条目…]) ×2]`；标记 `'tick'` 绿勾 / `'x'` 红叉 / `'num'` 编号 / `'dot'` 圆点；`foot=('标签', '一句话')` 底部提示条 |
| `d.three(name, pill, title, cols, size=19)` | 三栏 | `cols = [('栏名', ['要点'…]) ×3]`，编号 01/02/03 自动加 |
| `d.qa(name, pill, title, pairs, art=None)` | 问答 | 最多 4 组 `(问题, 回答)` |
| `d.table(name, pill, title, head, rows, widths=None, size=19)` | 表格 | `widths` 每列宽，合计 1060；单元格可写 `('文字', {'fill','bold','size','serif'})` |
| `d.quote(name, pill, title, big, small='', art='art_onedoor.png')` | 金句 | 左侧大字 + 右侧一扇门 |
| `d.page(name, pill, title, groups, art=None, ground=None)` | 自由排版（高密度页都用它） | `groups` 是 `GA(...)` 列表，见下；`art` 可以是一个 `(图, 空位)`，也可以是列表放多张；内容多时 `ground=False` |
| `d.raw(name, role, svg)` | 整页手写 SVG | 页码要自己写 |

常用组合：`cards` 的配色 `(RED, ROSEL, 'x')` 对 `(GRN, MINT, 'tick')` 做"以前/以后""错误/正确"对比。

## 插画空位

`art=(图片名, 空位)` 把 `images/` 里的透明 PNG 等比放进空位：

| 空位 | 位置 | 适合的画面宽高比 |
|---|---|---|
| `SLOT_TOP_RIGHT` | 标题右侧细长条 | ≈3:1 |
| `SLOT_RIGHT` | 右半栏 | ≈1.1:1 |
| `SLOT_BOTTOM_RIGHT` | 右下角 | ≈2.5:1 |

也可以自己写 `(x, y, w, h, 'rb')`：对齐码第一位 `r` 靠右 / `c` 居中，第二位 `b` 底对齐 / `m` 垂直居中。插画最宽 420（`d.cap` 可改）。

自带插画（`images/art_*.png`，纯线稿＋紫门，不含文字）：cover、end、end_left、onedoor、fork3（三岔路三扇门）、steps3（三级台阶）、timeline（时间线）、sec1_path / sec2_doors / sec3_fork / sec4_steps（章节页）、ground（正文页底部地平线，自动加）。还想要同类母题可用 `zine_art.py` 重画，见 illustration.md。

## 高密度组件

整页怎么搭配见 `references/recipes.md`。这些函数都返回 `(元素, 底边 y)`，用底边 y 接着往下排，再用 `GA('组名', 元素)` 放进 `d.page()`。

| 函数 | 作用 | 参数要点 |
|---|---|---|
| `chain(y, items, x=120, w=880, shift=60, rowh=82, step=96, hot=-1, size=20)` | 阶梯推导条 | `items=[(标签, 说明)…]` 最多 4 行，说明最多两行；`hot` 高亮哪一行（默认最后一行） |
| `card(x, y, w, head, items, tone='paper', mark=None, size=18, lead=None, gap=12, h=None, head_size=22, stroke=False)` | 卡片 | 条目是字符串或 `(加粗小标题, 说明)`；`mark` 为 `'tick'`/`'x'`/`'dot'`/`None`；两张并排时第二张传 `h=第一张底边-y` 等高 |
| `frame(x, y, w, label, items, tone='rose', mark='x', size=17, lead=None, h=None)` | 带标签的大框 | `items=[(粗体短句, 解释)…]`，适合误区、风险 |
| `tip(x, y, w, head, text, tone='amber', size=17, lead=None)` | 左色条提示卡 | 两张上下叠：第二张 `y=第一张底边+14` |
| `band(y, label, text)` | 淡紫结论条 | 返回 `(元素, 底边 y)` |
| `vtimeline(x, y, w, items, head=None, label_w=150, size=17, lead=None, tone='lav')` | 竖时间线 | `items=[(节点名, 说明)…]`；`head` 顶部小标题 |
| `timeline(y, nodes, x1=140, x2=1140, size=20)` | 横时间线 | `nodes=[(节点名, ['第一行', '第二行'])…]`，3–5 个 |
| `tiles(y, items, x=120, w=1060, cols=None, gap=14, tone='paper', mark=None, size=16, lead=None, head_size=22, h=None)` | 一排小卡 | `items=[(小标题, 说明)…]`；`cols` 默认等于条数 |
| `stackbar(x, y, w, parts, h=44, size=16, note=None)` | 比例条 | `parts=[(占比0–1, 颜色, 标签)…]`；`note` 条下一行小字 |
| `hbars(x, y, rows, w=480, label_w=150, h=26, gap=20, size=18, fill=ACC, unit='')` | 横条形图 | `rows=[(名, 数值[, 颜色])…]`；`unit` 数值后缀 |
| `photo(img, x, y, w, h, caption=None, rot=0, tape='#C9B8F0')` | 拍立得照片 | 返回元素列表（不是二元组）；放进页面用 `G('photo', 'x y w h', 元素)` 手写边界，边界要包住相框和说明 |
| `strip(y, items, x=120, w=1060, h=170, gap=16, size=16)` | 一排照片 | `items=[(图, 说明)…]`；返回 `(元素, 说明基线)` |

色调 `tone`：`lav` / `green` / `amber` / `rose` / `paper` / `white`。一页最多两种，红色只给误区和风险。

## 自由排版的积木

`d.page()` 和 `d.raw()` 里用：

| 函数 | 作用 |
|---|---|
| `T(x, y, s, size=20, fill=BODY, bold=False, anchor=None, serif=False, ls=None)` | 一行文字；`anchor='middle'/'end'`，`ls` 字距 |
| `H(x, y, s, size=24, fill=DARK)` | 宋体加粗小标题 |
| `para(x, y, s, w, size=19, lead=None, fill=BODY, bold=False)` | 自动断行段落 → `(元素, 最后一行基线, 行数)` |
| `BL(x, y, items, maxw, size=20, gap=10)` | 圆点要点 → `(元素, 末行基线, 下一项 y)` |
| `COL(x, y, w, sections, size=20)` | 一栏多段 → `(元素, 末行基线)` |
| `numbered(x, y, items, maxw)` | 编号列表 |
| `TBL(y, cols, rows, head=None, size=20)` | 表格，`cols=[(x, 宽)…]` |
| `band(y, label, text)` | 淡紫提示条 → `(元素, 底边 y)` |
| `steps(y, [(步骤名, 说明)…])` | 一行三四步 |
| `tick / xmark / pin(x, y[, n])` | 绿勾 / 红叉 / 编号圆 |
| `tag(x, y, s)` | 小标签 |
| `R / LN / C / IMG` | 矩形 / 虚线 / 圆 / 图片（`IMG('名.png', x, y, w, h)`） |
| `LK(x, y, ['文字', ('链接字', d.SL('页名')), …])` | 带页内跳转的一行字；外链直接写网址 |
| `GA(gid, items)` | 把元素打成一组并自动算边界（ppt-master 检查要用），`gid` 页内唯一 |
| `G(gid, 'x y w h', items)` | 手写边界的分组 |

```python
d.page('roles', '02　分工', '谁做什么', [
    GA('left', BL(120, 260, ['主持人：控时间', '记录人：记待办'], 480)[0]),
    GA('right', [H(700, 260, '小提示'), *para(700, 300, '待办写清"谁、做什么、哪天交"。', 460)[0]]),
], art=('art_steps3.png', SLOT_BOTTOM_RIGHT), notes=notes('……', minutes=1))
```

## 配色常量

| 名称 | 值 | 用途 |
|---|---|---|
| `PAPER` | #F6F2EB | 纸底 |
| `DARK` | #3A2A55 | 标题深紫 |
| `ACC` | #4B3F63 | 副标题、编号 |
| `BODY` | #3D3744 | 正文 |
| `SEC` | #6B6577 | 辅助文字、页码、来源 |
| `LINK` | #5F2AAE | 门的紫，也是链接色；正文里不要大面积用 |
| `LAV / LAV2` | #EEEDFE / #CECBF6 | 淡紫底（胶囊、提示条） |
| `RED / ROSE / ROSEL` | #E0664F / #F7DCD4 / #FBEDEA | 错误、风险 |
| `GRN / MINT` | #4E8F68 / #DDEFE5 | 正确、建议 |
| `AMB / SAND` | #C98E2B / #F6E9C8 | 注意 |
| `CREAM / CREAM2 / CARD` | 米白系 | 卡片底 |
| `SERIF / SANS / HAND` | 宋体 / 雅黑 / 楷体 | 字体族 |

## 讲稿

```python
notes('这页要讲的话……', minutes=1.5, transition='下一页看……', sources=['某某报告，2025'])
```

写到 `notes/NN_页名.md`，导出时进 PPTX 的备注栏。

## 运行

| 命令 | 作用 |
|---|---|
| `$PY deck.py` | 只检查：出界、重叠、压图、缺图、字号过小 |
| `$PY deck.py --preview` | 再渲染 `preview/*.png` 看效果 |
| `$PY deck.py --write` | 写 `svg_output/` 和 `notes/`；有问题会拒绝写，确认无碍可加 `--force` |
