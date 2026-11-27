"""纸墙可爱插画风 PPT 的 SVG 排版库（1280×720，配合 ppt-master 导出可编辑 PPTX）。

用法（在项目的 deck.py 里）：
    import sys; sys.path.insert(0, '<skill>/scripts')
    from svglib import *
    d = Deck('<项目目录>')
    d.cover('主题', ['标题第一行', '第二行'], speaker='分享人　某某', nav=['第一部分', '第二部分'])
    d.points('p1', '01　第一部分', '页面标题', ['要点一', '要点二'], notes='这页要讲的话……')
    d.ending()
    d.run()          # python3 deck.py            只检查
                     # python3 deck.py --preview  检查 + 渲染 preview/*.png
                     # python3 deck.py --write    检查 + 写 svg_output/ 和 notes/

所有文字 y 坐标是基线。文字不自动缩小：放不下就删屏幕字、把细节挪进讲稿。
"""
import glob, html, os, re, shutil, struct, subprocess, sys
import xml.etree.ElementTree as ET

# ---------- 配色与字体 ----------
PAPER = '#F6F2EB'
DARK, ACC, BODY, SEC = '#3A2A55', '#4B3F63', '#3D3744', '#6B6577'
INK, RULE, WALL = '#2C2731', '#9C978F', '#ABA6A0'
LINK = '#5F2AAE'                      # 门的紫，也是链接色
EMG, RED = '#B23A26', '#E0664F'
LAV, LAV2 = '#EEEDFE', '#CECBF6'
CREAM, CREAM2 = '#F3E9D8', '#FFF8EC'
CARD, CARDL = '#FBF8F2', '#D8D3CA'
MINT, SAND, ROSE, ROSEL = '#DDEFE5', '#F6E9C8', '#F7DCD4', '#FBEDEA'
GRN, AMB = '#4E8F68', '#C98E2B'
SERIF = 'SimSun, Times New Roman, Noto Serif CJK SC'
SANS = 'Microsoft YaHei, Arial, Noto Sans CJK SC'
HAND = 'KaiTi, STKaiti, Kaiti SC, serif'

# 自带素材的默认摆放（x, y, w, h）
ART = {
    'art_cover.png': (668, 215.5, 591, 325.5),
    'art_sec1_path.png': (648, 381.5, 557.5, 159),
    'art_sec2_doors.png': (634.5, 261.5, 570.5, 279.5),
    'art_sec3_fork.png': (648, 384.5, 526.5, 156.5),
    'art_sec4_steps.png': (648.5, 193, 515.5, 348),
    'art_timeline.png': (115, 462.5, 1064, 64),
    'art_onedoor.png': (781.5, 355, 409.5, 252),
    'art_steps3.png': (114.5, 230, 1064, 396),
    'art_fork3.png': (115, 278.5, 550, 337),
    'art_end_left.png': (108.5, 442.5, 656, 185),
    'art_end.png': (668.5, 263, 533, 277.5),
    'art_ground.png': (114.5, 606, 1051, 50),
}
SECTION_ART = ['art_sec1_path.png', 'art_sec2_doors.png', 'art_sec3_fork.png', 'art_sec4_steps.png']
# 常用插画空位（x, y, w, h, 对齐）：r/c = 靠右/居中，b/m = 底对齐/垂直居中
SLOT_TOP_RIGHT = (830, 96, 354, 120, 'rm')      # 标题右侧
SLOT_RIGHT = (790, 240, 394, 360, 'cb')         # 右半栏
SLOT_BOTTOM_RIGHT = (720, 470, 464, 182, 'rb')  # 右下角


# ---------- 基本元素 ----------
def esc(s):
    return html.escape(str(s), quote=False)


def wunits(s):
    """估算宽度（以字号为单位）：ASCII 0.55，其余 1"""
    return sum(0.55 if ord(c) < 128 else 1 for c in s)


def T(x, y, s, size=20, fill=BODY, bold=False, anchor=None, serif=False, ls=None, family=None):
    a = f'<text x="{x:g}" y="{y:g}"'
    if serif or family:
        a += f' font-family="{family or SERIF}"'
    a += f' font-size="{size:g}"'
    if bold:
        a += ' font-weight="bold"'
    a += f' fill="{fill}"'
    if anchor:
        a += f' text-anchor="{anchor}"'
    if ls:
        a += f' letter-spacing="{ls:g}"'
    return a + f'>{esc(s)}</text>'


def LK(x, y, parts, size=16, fill=SEC, anchor=None, bold=False):
    """一行带链接的文字。parts: 字符串或 (文字, 链接)；页内跳转用 deck.SL('页名')"""
    a = f'<text x="{x:g}" y="{y:g}" font-size="{size:g}"'
    if bold:
        a += ' font-weight="bold"'
    a += f' fill="{fill}"'
    if anchor:
        a += f' text-anchor="{anchor}"'
    a += '>'
    for p in parts:
        if isinstance(p, tuple):
            a += f'<a href="{esc(p[1])}"><tspan fill="{LINK}">{esc(p[0])}</tspan></a>'
        else:
            a += f'<tspan>{esc(p)}</tspan>'
    return a + '</text>'


def R(x, y, w, h, fill='none', stroke=None, sw=None, rx=None, dash=None):
    a = f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}"'
    if rx:
        a += f' rx="{rx:g}"'
    a += f' fill="{fill}"'
    if stroke:
        a += f' stroke="{stroke}" stroke-width="{sw or 1:g}"'
    if dash:
        a += f' stroke-dasharray="{dash}"'
    return a + '/>'


def LN(x1, y1, x2, y2, stroke=RULE, sw=1, dash='4.02 6'):
    a = f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{stroke}" stroke-width="{sw:g}"'
    if dash:
        a += f' stroke-dasharray="{dash}"'
    return a + '/>'


def C(cx, cy, r, fill='none', stroke=None, sw=None):
    a = f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" fill="{fill}"'
    if stroke:
        a += f' stroke="{stroke}" stroke-width="{sw or 1:g}"'
    return a + '/>'


def IMG(name, x, y, w, h):
    return (f'<image href="../images/{name}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'preserveAspectRatio="xMidYMid meet"/>')


def G(gid, bounds, items, role=None):
    r = f' data-pptx-role="{role}"' if role else ''
    return f'  <g id="{gid}"{r} data-pptx-bounds="{bounds}">\n' + ''.join(f'    {i}\n' for i in items) + '  </g>\n'


def _bbox(el):
    el = el.strip()
    num = r'([\d.\-]+)'
    if el.startswith('<text'):
        m = re.match(rf'<text x="{num}" y="{num}"', el)
        x, y = float(m[1]), float(m[2])
        size = float(re.search(r'font-size="([\d.]+)"', el)[1])
        an = re.search(r'text-anchor="(\w+)"', el)
        ls = re.search(r'letter-spacing="([\d.]+)"', el)
        txt = html.unescape(re.sub(r'<[^>]+>', '', el))
        # 宽度按 ppt-master 检查器的估算放宽（中文约 1.06–1.11 倍字号/字 + 字距），否则分组边界会被判溢出
        w = wunits(txt) * size * 1.12 + (float(ls[1]) if ls else 0) * len(txt)
        if an and an[1] == 'middle':
            x -= w / 2
        elif an and an[1] == 'end':
            x -= w
        return (x, y - size, x + w, y + 0.3 * size)
    g = lambda k: float(re.search(rf' {k}="{num}"', el)[1])
    if el.startswith('<rect') or el.startswith('<image'):
        return (g('x'), g('y'), g('x') + g('width'), g('y') + g('height'))
    if el.startswith('<circle'):
        return (g('cx') - g('r'), g('cy') - g('r'), g('cx') + g('r'), g('cy') + g('r'))
    if el.startswith('<line'):
        return (min(g('x1'), g('x2')), min(g('y1'), g('y2')), max(g('x1'), g('x2')), max(g('y1'), g('y2')))
    return None


def GA(gid, items, pad=6, role=None):
    """自动计算 data-pptx-bounds 的分组"""
    bb = [b for b in map(_bbox, items) if b]
    x0, y0 = int(min(b[0] for b in bb) - pad), int(min(b[1] for b in bb) - pad)
    x1, y1 = int(max(b[2] for b in bb) + pad + 1), int(max(b[3] for b in bb) + pad + 1)
    return G(gid, f'{x0} {y0} {x1 - x0} {y1 - y0}', items, role)


# ---------- 断行 ----------
CLOSE = '，。、；：）”’》！？％'
OPEN = '（“‘《'


def wrap(s, n):
    """按 n 个字宽断行；英文/数字串不拆，句末标点不放行首"""
    raw = re.findall(r'[A-Za-z0-9][A-Za-z0-9,\.\-–/%]*|.', s)
    toks, pre = [], ''
    for t in raw:
        if t in OPEN:
            pre += t
            continue
        if t in CLOSE and toks and not pre:
            toks[-1] += t
            continue
        toks.append(pre + t)
        pre = ''
    if pre:
        toks.append(pre)
    lines, cur = [], ''
    for t in toks:
        if cur and wunits(cur + t) > n:
            lines.append(cur.rstrip())
            cur = t.lstrip()
        else:
            cur += t
    if cur:
        lines.append(cur)
    # 避免最后一行只剩 1–2 个字
    for k in (1, 2, 3):
        if len(lines) > 1 and wunits(lines[-1]) < 3:
            alt = wrap_plain(toks, n - k)
            if len(alt) == len(lines):
                lines = alt
        else:
            break
    return lines


def wrap_plain(toks, n):
    lines, cur = [], ''
    for t in toks:
        if cur and wunits(cur + t) > n:
            lines.append(cur.rstrip())
            cur = t.lstrip()
        else:
            cur += t
    if cur:
        lines.append(cur)
    return lines


# ---------- 内容块（返回元素列表，自己放进 GA 分组） ----------
def H(x, y, s, size=24, fill=DARK):
    """小标题：宋体加粗"""
    return T(x, y, s, size, fill, bold=True, serif=True)


def para(x, y, s, w, size=19, lead=None, fill=BODY, bold=False):
    """一段自动断行的文字 → (元素, 最后一行基线, 行数)"""
    lead = lead or size + 8
    lines = wrap(s, w / size)
    return [T(x, y + i * lead, ln, size, fill, bold) for i, ln in enumerate(lines)], y + (len(lines) - 1) * lead, len(lines)


def BL(x, y, items, maxw, size=20, gap=10, lead=None, dot=True, fill=BODY):
    """要点列表 → (元素, 最后一行基线, 下一项 y)。item 可写成 (文字, {'fill':..., 'bold':True})"""
    lead = lead or size + 9
    out, last = [], y
    ind = 18 if dot else 0
    for it in items:
        opt = {}
        if isinstance(it, tuple):
            it, opt = it
        if dot:
            out.append(C(x + 4, round(y - 0.34 * size, 1), 3, fill=opt.get('fill', ACC)))
        for ln in wrap(it, (maxw - ind) / size):
            out.append(T(x + ind, y, ln, size, opt.get('fill', fill), bold=opt.get('bold', False)))
            last = y
            y += lead
        y += gap
    return out, last, y


def COL(x, y, w, sections, size=20, gap=10, hgap=38, sgap=50):
    """一栏：[(小标题或 None, [要点…]), …] → (元素, 最后一行基线)"""
    out, last = [], y
    for hd, items in sections:
        if hd:
            out.append(H(x, y, hd))
            y += hgap
        els, last, _ = BL(x, y, items, w, size, gap)
        out += els
        y = last + sgap
    return out, last


def numbered(x, y, items, maxw, size=22, nsize=28, step=16):
    out, last = [], y
    for i, it in enumerate(items, 1):
        out.append(T(x, y, str(i), nsize, ACC, bold=True, serif=True))
        for ln in wrap(it, (maxw - 40) / size):
            out.append(T(x + 40, y, ln, size, BODY))
            last = y
            y += size + 9
        y += step
    return out, last


def TBL(y, cols, rows, head=None, size=20, pad=10, lead=None, x1=None, rule=True):
    """表格。cols: [(x, 宽)]；单元格: 字符串或 (字符串, {'fill','bold','size','serif'}) → (元素, 最后一行基线)"""
    lead = lead or size + 8
    out = []
    xl = cols[0][0]
    xr = x1 or (cols[-1][0] + cols[-1][1])
    if head:
        for (x, w), h in zip(cols, head):
            out.append(T(x, y, h, 18, SEC, bold=True))
        out.append(LN(xl, y + 12, xr, y + 12, stroke=SEC, dash=None))
        y += 12 + pad + size
    last = y
    for ri, r in enumerate(rows):
        n = 1
        for (x, w), cell in zip(cols, r):
            opt = {}
            if isinstance(cell, tuple):
                cell, opt = cell
            sz = opt.get('size', size)
            lines = wrap(cell, w / sz)
            for i, ln in enumerate(lines):
                out.append(T(x, y + i * lead, ln, sz, opt.get('fill', BODY), bold=opt.get('bold', False),
                             serif=opt.get('serif', False)))
            n = max(n, len(lines))
        last = y + (n - 1) * lead
        if rule and ri < len(rows) - 1:
            out.append(LN(xl, last + 14, xr, last + 14))
        y = last + 14 + pad + size
    return out, last


def tick(x, y, r=11):
    return [C(x, y, r, fill=GRN), LN(x - 5, y, x - 1.5, y + 4, stroke='#FFFFFF', sw=3, dash=None),
            LN(x - 1.5, y + 4, x + 5.5, y - 4.5, stroke='#FFFFFF', sw=3, dash=None)]


def xmark(x, y, r=11):
    return [C(x, y, r, fill=EMG), LN(x - 4.5, y - 4.5, x + 4.5, y + 4.5, stroke='#FFFFFF', sw=3, dash=None),
            LN(x - 4.5, y + 4.5, x + 4.5, y - 4.5, stroke='#FFFFFF', sw=3, dash=None)]


def pin(x, y, n, r=13):
    return [C(x, y, r, fill=ACC), T(x, y + 6, str(n), 17, '#FFFFFF', bold=True, anchor='middle')]


def tag(x, y, s, fill=ACC, col='#FFFFFF', size=15, h=26):
    w = wunits(s) * size + 24
    return [R(x, y, w, h, fill=fill, rx=h / 2), T(x + w / 2, y + h / 2 + size * 0.36, s, size, col, anchor='middle', bold=True)]


def band(y, label, text, h=None, x=120, w=1060, fill=LAV, size=19):
    """横向提示条：粗体标签 + 一段话 → (元素, 底边 y)"""
    lx = x + 24
    lw = wunits(label) * size + 24
    els, last, n = para(lx + lw, y + 34, text, w - lw - 48, size)
    h = h or (last - y + 26)
    return [R(x, y, w, h, fill=fill, rx=10), T(lx, y + 34, label, size, DARK, bold=True)] + els, y + h


def steps(y, items, x=120, w=1060):
    """一行三(四)步：[(步骤名, 说明)…] → 元素"""
    n = len(items)
    gap = 20
    bw = (w - gap * (n - 1)) / n
    out = []
    for i, (lab, txt) in enumerate(items):
        bx = x + i * (bw + gap)
        out += [R(bx, y, bw, 38, fill='#FFFFFF', rx=8, stroke=CARDL),
                T(bx + 14, y + 25, lab, 15, SEC, bold=True),
                T(bx + 14 + wunits(lab) * 15 + 12, y + 25, txt, 17, DARK, bold=True)]
    return out


# ---------- 成品级组件（照原版做法：色块卡片、侧条提示、误区框、阶梯、时间线、条形、照片） ----------
# 色调：(底色, 强调色/侧条/记号, 标题色)。一页最多用两种色调，红色只给"误区/风险"。
TONES = {
    'lav': (LAV, ACC, DARK),
    'green': (MINT, GRN, GRN),
    'amber': (SAND, AMB, '#8A5A12'),
    'rose': (ROSEL, EMG, EMG),
    'paper': (CARD, CARDL, ACC),
    'white': ('#FFFFFF', CARDL, DARK),
}


def _mark(kind, x, y, acc):
    if kind == 'tick':
        return tick(x, y)
    if kind == 'x':
        return xmark(x, y)
    if kind == 'dot':
        return [C(x, y + 2, 4, fill=acc)]
    return []


def _items(x, y, w, items, mark, acc, hc, size, lead, gap):
    """卡片里的条目：字符串，或 (加粗小标题, 说明)。→ (元素, 最后基线)"""
    out, last = [], y
    ind = 30 if mark else 0
    for it in items:
        out += _mark(mark, x + 10, y - 6, acc)
        if isinstance(it, tuple):
            hd, txt = it
            out.append(T(x + ind, y, hd, size + 1, hc, bold=True))
            pe, last, _ = para(x + ind, y + lead + 2, txt, w - ind, size, lead)
        else:
            pe, last, _ = para(x + ind, y, it, w - ind, size, lead)
        out += pe
        y = last + lead + gap
    return out, last


def card(x, y, w, head, items, tone='paper', mark=None, size=18, lead=None, gap=12, h=None, head_size=22, stroke=False):
    """带标题的色块卡片。items: 字符串或 (小标题, 说明)；mark: 'tick' / 'x' / 'dot' / None
    → (元素, 底边 y)。h 给定时固定高度（几张卡并排时用同一个 h 对齐）。"""
    fill, acc, hc = TONES[tone]
    lead = lead or size + 8
    out = [T(x + 24, y + 38, head, head_size, hc, bold=True, serif=True)]
    els, last = _items(x + 24, y + 38 + head_size + 22, w - 48, items, mark, acc, hc, size, lead, gap)
    bottom = y + h if h else last + 26
    st = dict(stroke=acc, sw=1) if stroke else {}
    return [R(x, y, w, bottom - y, fill=fill, rx=10, **st)] + out + els, bottom


def tip(x, y, w, head, text, tone='amber', size=17, lead=None):
    """左侧色条提示框：标题 + 一段话 → (元素, 底边 y)"""
    fill, acc, hc = TONES[tone]
    lead = lead or size + 9
    pe, last, _ = para(x + 26, y + 72, text, w - 50, size, lead)
    h = last - y + 24
    return [R(x, y, w, h, fill=fill, rx=10), R(x, y, 8, h, fill=acc, rx=4),
            T(x + 26, y + 40, head, 20, hc, bold=True, serif=True)] + pe, y + h


def frame(x, y, w, label, items, tone='rose', mark='x', size=17, lead=None, h=None):
    """白底描边框 + 左上角色块标签（"误区""注意""做法"）。items: (粗体一句, 解释) 或字符串，条目间有细分隔线
    → (元素, 底边 y)"""
    fill, acc, hc = TONES[tone]
    lead = lead or size + 6
    lw = wunits(label) * 19 + 40
    out = [R(x + 24, y + 18, lw, 34, fill=acc, rx=17), T(x + 24 + lw / 2, y + 42, label, 19, '#FFFFFF', bold=True, anchor='middle', ls=4)]
    yy, last = y + 84, y + 84
    for k, it in enumerate(items):
        out += _mark(mark, x + 36, yy - 6, acc)
        tx = x + 60 if mark else x + 28
        if isinstance(it, tuple):
            out.append(T(tx, yy, it[0], size + 2, hc, bold=True))
            pe, last, _ = para(tx, yy + lead + 4, it[1], x + w - 24 - tx, size, lead)
        else:
            pe, last, _ = para(tx, yy, it, x + w - 24 - tx, size, lead)
        out += pe
        if k < len(items) - 1:
            out.append(LN(x + 36, last + 16, x + w - 24, last + 16, stroke=CARDL, dash=None))
        yy = last + 44
    bottom = y + h if h else last + 26
    return [R(x, y, w, bottom - y, fill='#FFFFFF', stroke=acc, sw=2, rx=12)] + out, bottom


def chain(y, items, x=120, w=880, shift=60, rowh=82, step=96, hot=-1, size=20):
    """阶梯推导（原因 → 结果）：每行一张卡片向右错开，行间 ▼；hot 那一行（默认最后一行）高亮。
    items: [(短标签, 一两行说明)] → (元素, 底边 y)。最多 4 行。"""
    out = []
    hot = hot % len(items) if hot is not None else None
    for k, (lab, txt) in enumerate(items):
        bx, by = x + k * shift, y + k * step
        on = k == hot
        out.append(R(bx, by, w, rowh, fill=LAV if on else CARD, stroke=ACC if on else CARDL, sw=1, rx=8))
        pw = max(68, wunits(lab) * 20 + 28)
        out += [R(bx + 18, by + 24, pw, 34, fill=ACC if on else LAV, rx=17),
                T(bx + 18 + pw / 2, by + 47, lab, 20, '#FFFFFF' if on else LINK, bold=True, anchor='middle')]
        pe, last, n = para(bx + pw + 40, by + 34, txt, w - pw - 64, size, lead=size + 9)
        assert n <= 2, f'阶梯第 {k + 1} 行超过两行：{txt[:16]}'
        out += pe
        if k < len(items) - 1:
            out.append(T(bx + 18 + pw / 2, by + rowh + 14, '▼', 14, ACC, anchor='middle'))
    return out, y + (len(items) - 1) * step + rowh


def timeline(y, nodes, x1=140, x2=1140, size=20):
    """横向时间线：[(节点名, [一两行说明])] → (元素, 最后基线)。节点 3–6 个。"""
    n = len(nodes)
    sp = (x2 - x1) / n
    out = [LN(x1, y, x2, y, stroke=SEC, sw=2, dash=None)]
    last = y
    for i, (lab, lines) in enumerate(nodes):
        cx = x1 + sp * (i + 0.5)
        out += [C(cx, y, 8, fill=DARK), T(cx, y + 45, lab, 24, DARK, bold=True, anchor='middle', serif=True)]
        assert wunits(lab) * 24 <= sp - 10, f'时间线节点名太长：{lab}'
        for j, ln in enumerate([lines] if isinstance(lines, str) else lines):
            assert wunits(ln) * size <= sp - 8, f'时间线说明太长（拆成两行）：{ln}'
            out.append(T(cx, y + 80 + j * (size + 8), ln, size, BODY, anchor='middle'))
            last = max(last, y + 80 + j * (size + 8))
    return out, last


def vtimeline(x, y, w, items, head=None, label_w=150, size=17, lead=None, tone='lav'):
    """竖向时间线 / 步骤：可选色块标题条；[(时间或步骤, 说明)] → (元素, 最后基线)"""
    fill, acc, hc = TONES[tone]
    lead = lead or size + 8
    out = []
    if head:
        out += [R(x, y, w, 40, fill=fill, rx=10), T(x + 24, y + 27, head, 20, DARK, bold=True)]
        y += 80
    last = y
    for i, (lab, txt) in enumerate(items):
        pe, last, _ = para(x + label_w + 30, y, txt, w - label_w - 30, size, lead)
        out += [C(x + 32, y - 6, 9, fill=acc if i < len(items) - 1 else LINK), T(x + 52, y, lab, size + 1, DARK, bold=True)] + pe
        if i < len(items) - 1:
            out.append(LN(x + 32, y + 6, x + 32, last + 30, stroke=CARDL, sw=2, dash=None))
        y = last + lead + 8
    return out, last


def stackbar(x, y, w, parts, h=44, size=16, note=None):
    """一条分段比例条：[(比例, 颜色, 段内文字或 '')]；note 写在右下 → (元素, 底边 y)"""
    out, cx = [], x
    for f, col, lab in parts:
        sw = w * f
        out.append(R(round(cx, 1), y, round(sw, 1), h, fill=col))
        if lab:
            assert wunits(lab) * size <= sw - 8, f'比例条文字放不下：{lab}'
            out.append(T(cx + sw / 2, y + h / 2 + size * 0.36, lab, size, '#FFFFFF', bold=True, anchor='middle'))
        cx += sw
    bottom = y + h
    if note:
        out.append(T(x + w, y + h + 26, note, 15, SEC, anchor='end'))
        bottom += 30
    return out, bottom


def hbars(x, y, rows, w=480, label_w=150, h=26, gap=20, size=18, fill=ACC, unit=''):
    """横向条形图：[(标签, 数值) 或 (标签, 数值, 颜色)]，按最大值等比 → (元素, 底边 y)"""
    vmax = max(r[1] for r in rows)
    bw = w - label_w - 70
    out = []
    for r in rows:
        lab, v = r[0], r[1]
        col = r[2] if len(r) > 2 else fill
        L = max(4, bw * v / vmax)
        out += [T(x, y + h * 0.75, lab, size, BODY), R(x + label_w, y, round(L, 1), h, fill=col, rx=4),
                T(x + label_w + L + 10, y + h * 0.75, f'{v:g}{unit}', size - 2, SEC)]
        y += h + gap
    return out, y - gap


def tiles(y, items, x=120, w=1060, cols=None, gap=14, tone='paper', mark=None, size=16, lead=None, head_size=22, h=None):
    """一排(或几排)等高小卡：[(标题, 说明)]；mark='tick' 时标题前加对勾 → (元素, 底边 y)"""
    fill, acc, hc = TONES[tone]
    n = len(items)
    cols = cols or (n if n <= 4 else 3)
    tw = (w - gap * (cols - 1)) / cols
    lead = lead or size + 8
    rows = [items[i:i + cols] for i in range(0, n, cols)]
    out = []
    for row in rows:
        built, lows = [], []
        for j, (hd, txt) in enumerate(row):
            tx = x + j * (tw + gap)
            ind = 30 if mark else 0
            e = _mark(mark, tx + 30, y + 32, acc) + [T(tx + 20 + ind, y + 40, hd, head_size, hc, bold=True, serif=True)]
            pe, last, _ = para(tx + 20, y + 40 + head_size + 14, txt, tw - 40, size, lead)
            built.append((tx, e + pe))
            lows.append(last)
        th = h or (max(lows) - y + 24)
        for tx, e in built:
            out += [R(tx, y, tw, th, fill=fill, rx=8, stroke=CARDL if tone in ('paper', 'white') else None,
                      sw=1 if tone in ('paper', 'white') else None)] + e
        y += th + gap
    return out, y - gap


def photo(img, x, y, w, h, caption=None, rot=0, tape='#C9B8F0'):
    """拍立得照片：白边 + 浅影 + 顶部胶带 + 可选手写体说明；rot 为倾斜角度（±1–3°）。返回元素列表。
    照片里有人脸要先盖可爱贴纸（见 style.md）。"""
    cx, cy = x + w / 2, y + h / 2
    bh = h + (64 if caption else 26)
    it = [f'<g transform="rotate({rot:g} {cx:g} {cy:g})">',
          R(x - 8, y - 4, w + 24, bh, fill='#E4DED3', rx=3),
          R(x - 12, y - 12, w + 24, bh, fill='#FFFFFF', stroke='#DDD6CA', sw=1, rx=3),
          f'<image href="../images/{img}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" preserveAspectRatio="xMidYMid slice"/>']
    if caption:
        it.append(T(x + 4, y + h + 42, caption, 28, DARK, family=HAND))
    it += [f'<rect x="{cx - 43:g}" y="{y - 22:g}" width="86" height="24" fill="{tape}" fill-opacity="0.62" '
           f'transform="rotate({-rot * 2 + 3:g} {cx:g} {y - 10:g})"/>', '</g>']
    return it


def strip(y, items, x=120, w=1060, h=170, gap=16, size=16):
    """一排配图（产品、步骤、实物照片）：[(图片, 说明)]，图片铺满格子、说明在下 → (元素, 最后基线)"""
    n = len(items)
    iw = (w - gap * (n - 1)) / n
    out = []
    for i, (img, cap) in enumerate(items):
        ix = round(x + i * (iw + gap), 1)
        out += [R(ix, y, round(iw, 1), h, fill='#FFFFFF', stroke=CARDL, sw=1, rx=8),
                f'<image href="../images/{img}" x="{ix + 6:g}" y="{y + 6:g}" width="{iw - 12:g}" height="{h - 12:g}" preserveAspectRatio="xMidYMid meet"/>',
                T(ix + iw / 2, y + h + 28, cap, size, BODY, anchor='middle')]
        assert wunits(cap) * size <= iw, f'配图说明太长：{cap}'
    return out, y + h + 28


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    assert head[:8] == b'\x89PNG\r\n\x1a\n', f'不是 PNG：{path}'
    return struct.unpack('>II', head[16:24])


# ---------- Deck ----------
class Deck:
    def __init__(self, project, logo=None):
        self.P = os.path.abspath(project)
        self.pages = []          # [(name, role, builder, notes)]
        self.cap = 420           # 插画最大宽度
        self.logo = logo         # 右上角 logo（images/ 里的文件名，用户自己提供）；None = 不放

    # 页内跳转链接：任何位置都可以引用（包括后面才加的页）
    def SL(self, name):
        return f'#slide-@{name}@'

    def _add(self, name, role, builder, notes):
        assert re.fullmatch(r'[a-z0-9_]+', name), f'页名只用小写字母、数字、下划线：{name}'
        assert name not in [p[0] for p in self.pages], f'页名重复：{name}'
        self.pages.append((name, role, builder, notes))

    # ----- 通用页面外壳 -----
    def _shell(self, role, body, pn, header=None, ground=False):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720" lang="zh-CN" '
               f'data-pptx-page-role="{role}" font-family="{SANS}">\n',
               '  <image id="paper-bg" data-pptx-role="background" href="../images/paper_bg.png" x="0" y="0" '
               'width="1280" height="720" preserveAspectRatio="xMidYMid slice"/>\n']
        if header:
            out.append(header)
        if self.logo and role in ('content', 'section'):
            out.append(G('logo', '1046 30 158 46', [IMG(self.logo, 1050, 34, 150, 38)], role='logo'))
        out.append(body)
        if ground:
            out.append(G('ground', '114.5 606 1051 50', [IMG('art_ground.png', *ART['art_ground.png'])]))
        out.append(G('page-number', '1150 664 60 24', [T(1200, 680, f'{pn:02d}', 14, SEC, anchor='end')], role='page-number'))
        out.append('</svg>\n')
        return ''.join(out)

    def header(self, pill, title, chip=None):
        """正文页页眉：淡紫胶囊（章节名）+ 可选小标签 + 宋体大标题"""
        assert 117 + wunits(title) * 58 <= 1200, f'标题太长（约 18 个字以内）：{title}'
        w = max(100, len(pill) * 18 + 34)
        items = [R(120, 94, w, 30, fill=LAV, rx=15), T(120 + w / 2, 115, pill, 16, LINK, anchor='middle', ls=2)]
        if chip:
            label, fill, col = (chip, '#F6E9D2', '#8A5A12') if isinstance(chip, str) else chip
            cx, cw = 120 + w + 12, wunits(label) * 18 + 34
            items += [R(cx, 94, cw, 30, fill=fill, rx=15), T(cx + cw / 2, 115, label, 16, col, anchor='middle', ls=2)]
        items.append(T(117, 179, title, 48, DARK, bold=True, serif=True, ls=4))
        return G('header', '100 88 1100 108', items)

    def illus(self, img, slot):
        """把 images/ 里的一张透明 PNG 等比放进空位 slot=(x, y, w, h, 对齐)"""
        sx, sy, sw, sh, mode = slot
        iw, ih = png_size(os.path.join(self.P, 'images', img))
        k = min(min(sw, self.cap) / iw, sh / ih)
        w, h = round(iw * k, 1), round(ih * k, 1)
        x = sx + sw - w if mode[0] == 'r' else sx + (sw - w) / 2
        y = sy + sh - h if mode[1] == 'b' else sy + (sh - h) / 2
        x, y = round(x, 1), round(y, 1)
        return G('illus', f'{x - 5:g} {y - 5:g} {w + 10:g} {h + 10:g}', [IMG(img, x, y, w, h)], role='decoration')

    def page(self, name, pill, title, groups, src=None, ground=None, chip=None, art=None, notes=None, role='content'):
        """自由排版的正文页。groups: GA(...) 分组字符串列表；src: 页脚来源；art: (图片, 空位)"""
        def build(pn):
            body = ''.join(groups)
            # art: (图片, 空位)，或几组 [(图片, 空位), …]
            for k, a in enumerate([art] if art and isinstance(art[0], str) else (art or [])):
                body += self.illus(*a).replace('id="illus"', f'id="illus{k + 1}"' if k else 'id="illus"', 1)
            g = ground
            if src:
                s = '来源：' + src
                assert wunits(s) * 16 <= 1010, f'{name} 来源行太长'
                body += GA('footer', [T(120, 648, s, 16, SEC)])
                g = False if g is None else g
            return self._shell(role, body, pn, self.header(pill, title, chip), True if g is None else g)
        self._add(name, role, build, notes)

    # ----- 封面 / 章节 / 结尾 -----
    def cover(self, tag_text, title_lines, speaker='', nav=(), art='art_cover.png', box=None, size=76, notes=None, name='cover'):
        assert len(title_lines) <= 2
        for ln in title_lines:
            assert 113 + wunits(ln) * (size * 1.12 + 6) <= 650, f'封面标题一行太长：{ln}'

        def build(pn):
            tw = wunits(tag_text) * 16 + 3 * len(tag_text) + 40
            g = [G('tag', f'112 196 {tw + 10:g} 40', [R(117, 200, tw, 32, fill=LAV, rx=16),
                                                     T(117 + tw / 2, 222, tag_text, 16, LINK, anchor='middle', ls=3)])]
            ys = [322, 414] if len(title_lines) == 2 else [368]
            g.append(GA('title', [T(113, y, ln, size, DARK, bold=True, serif=True, ls=6) for y, ln in zip(ys, title_lines)]))
            if speaker:
                g.append(GA('speaker', [T(117, 533, speaker, 18, BODY, ls=2)]))
            if nav:
                items, x = [], 117
                for i, s in enumerate(nav):
                    if i:
                        items.append(T(x + 20, 600, '·', 18, SEC, anchor='middle'))
                        x += 40
                    items.append(T(x, 600, s, 18, SEC, ls=3))
                    x += wunits(s) * 18 + 3 * len(s)
                g.append(GA('nav', items))
            b = box or ART.get(art) or self._fit(art, (620, 180, 600, 400))
            g.append(G('cover-art', f'{b[0]:g} {b[1]:g} {b[2]:g} {b[3]:g}', [IMG(art, *b)]))
            return self._shell('cover', ''.join(g), pn)
        self._add(name, 'cover', build, notes)

    def section(self, name, small, big, sub='', art=None, box=None, notes=None):
        """章节页：小字编号 + 大字章节名 + 一句导语 + 右侧插画"""
        n_sec = sum(1 for p in self.pages if p[1] == 'section')
        art = art or SECTION_ART[n_sec % 4]
        assert 113 + wunits(big) * 120 <= 620, f'章节名太长（4 个字以内）：{big}'

        def build(pn):
            g = [G('section-title', '100 240 520 222', [T(117, 293, small, 43, ACC, serif=True, ls=3),
                                                        T(113, 420, big, 100, DARK, bold=True, serif=True, ls=8)])]
            if sub:
                assert 120 + wunits(sub) * 25 <= 635, f'章节导语太长：{sub}'
                # 边界按实际字宽算，避免和右侧章节插画的边界重叠（ppt-master 会报错）
                g.append(G('nav', f'110 484 {round(wunits(sub) * 22 + 24):g} 30', [T(120, 505, sub, 22, ACC)]))
            b = box or ART.get(art) or self._fit(art, (640, 200, 560, 360))
            g.append(G('section-art', f'{b[0]:g} {b[1]:g} {b[2]:g} {b[3]:g}', [IMG(art, *b)]))
            return self._shell('section', ''.join(g), pn)
        self._add(name, 'section', build, notes)

    def ending(self, big='谢谢', sub='欢迎提问交流', art='art_end.png', box=None, notes=None, name='end'):
        def build(pn):
            g = [GA('ending-title', [T(117, 360, big, 100, DARK, bold=True, serif=True, ls=8),
                                     T(120, 430, sub, 26, ACC, serif=True, ls=3)])]
            b = box or ART.get(art) or self._fit(art, (640, 220, 560, 360))
            g.append(G('ending-art', f'{b[0]:g} {b[1]:g} {b[2]:g} {b[3]:g}', [IMG(art, *b)]))
            return self._shell('ending', ''.join(g), pn)
        self._add(name, 'ending', build, notes)

    def _fit(self, img, slot):
        sx, sy, sw, sh = slot
        iw, ih = png_size(os.path.join(self.P, 'images', img))
        k = min(sw / iw, sh / ih)
        w, h = round(iw * k, 1), round(ih * k, 1)
        return (round(sx + (sw - w) / 2, 1), round(sy + (sh - h) / 2, 1), w, h)

    # ----- 常用正文版式 -----
    def points(self, name, pill, title, items, lead=None, size=22, art=None, src=None, chip=None, notes=None):
        """要点页。lead: 标题下一句引言；art=(图片, 空位) 时文字自动让出右侧"""
        maxw = 1060 if not art or art[1][0] > 1000 or art[1][1] + art[1][3] < 220 else art[1][0] - 150
        els, y = [], 250
        if lead:
            e, last, _ = para(120, 232, lead, 1060, 19, fill=SEC)
            els += e
            y = last + 52
        e, last, _ = BL(120, y, items, maxw, size, gap=14)
        assert last <= (600 if not src else 615), f'{name} 内容太多（末行 y={last}），请删字或拆页'
        groups = ([GA('lead', els)] if els else []) + [GA('points', e)]
        self.page(name, pill, title, groups, src=src, art=art, chip=chip, notes=notes)

    def two(self, name, pill, title, left, right, src=None, size=20, art=None, chip=None, notes=None, top=248):
        """双栏：left/right = [(小标题, [要点…]), …]，中间一条虚线"""
        le, ll = COL(120, top, 500, left, size)
        re_, rl = COL(670, top, 500, right, size)
        assert max(ll, rl) <= 615, f'{name} 双栏内容太多（末行 y={max(ll, rl)}）'
        groups = [GA('left', le), G('divider', f'638 220 4 {max(ll, rl) - 210:g}', [LN(640, 225, 640, max(ll, rl) + 6)]),
                  GA('right', re_)]
        self.page(name, pill, title, groups, src=src, art=art, chip=chip, notes=notes,
                  ground=None if max(ll, rl) <= 580 else False)

    def cards(self, name, pill, title, cards, foot=None, src=None, chip=None, notes=None):
        """两张并排卡片：cards = [(标题, 标题色, 底色, 标记'tick'|'x'|'dot'|'num', [条目…]), 两张]
        foot: (标签, 一句话) 底部淡紫提示条"""
        assert len(cards) == 2
        built, hs = [], []
        for i, (hd, col, fill, mark, items) in enumerate(cards):
            x = 120 + i * 540
            els, y = [H(x + 24, 272, hd, 22, col)], 312
            for j, it in enumerate(items, 1):
                if mark == 'tick':
                    els += tick(x + 32, y - 7)
                elif mark == 'x':
                    els += xmark(x + 32, y - 7)
                elif mark == 'num':
                    els += pin(x + 32, y - 7, j)
                else:
                    els.append(C(x + 32, y - 7, 4, fill=col))
                e, last, _ = para(x + 54, y, it, 440, 18, 26)
                els += e
                y = last + 40
            built.append((x, fill, els))
            hs.append(y - 236 - 10)
        h = max(hs)
        limit = 470 if foot else 600
        assert 236 + h <= limit, f'{name} 卡片内容太多（底边 y={236 + h}）'
        groups = [GA(f'card{i + 1}', [R(x, 236, 520, h, fill=fill, rx=10)] + els) for i, (x, fill, els) in enumerate(built)]
        if foot:
            e, _ = band(236 + h + 22, foot[0], foot[1])
            groups.append(GA('band', e))
        self.page(name, pill, title, groups, src=src, chip=chip, notes=notes, ground=False if foot else None)

    def three(self, name, pill, title, cols, src=None, chip=None, notes=None, size=19):
        """三栏：cols = [(栏名, [要点…]) ×3]，编号自动加"""
        assert len(cols) == 3
        groups, last = [], 0
        for i, (hd, items) in enumerate(cols):
            x = 120 + i * 360
            e = [T(x, 270, f'{i + 1:02d}', 36, ACC, serif=True), H(x, 316, hd, 28)]
            b, l, _ = BL(x, 368, items, 300, size, gap=12)
            last = max(last, l)
            groups.append(GA(f'col{i + 1}', e + b))
        assert last <= 600, f'{name} 三栏内容太多（末行 y={last}）'
        for xv in (450, 810):
            groups.append(G(f'vline{xv}', f'{xv - 2} 235 4 {last - 225:g}', [LN(xv, 240, xv, last + 6)]))
        self.page(name, pill, title, groups, src=src, chip=chip, notes=notes)

    def qa(self, name, pill, title, pairs, src=None, chip=None, art=None, notes=None):
        """问答页：pairs = [(问题, 回答), …] 最多 4 组"""
        assert len(pairs) <= 4
        maxw = 1060 if not art else art[1][0] - 150
        els, y, last = [], 262, 262
        for i, (q, a) in enumerate(pairs, 1):
            els.append(T(120, y, f'Q{i}', 22, LINK, bold=True, serif=True))
            qe, ql, _ = para(170, y, q, maxw - 50, 24, 32, fill=DARK, bold=True)
            ae, last, _ = para(170, ql + 34, a, maxw - 50, 18, 26)
            els += qe + ae
            y = last + 50
        assert last <= 600, f'{name} 问答内容太多（末行 y={last}）'
        self.page(name, pill, title, [GA('qa', els)], src=src, chip=chip, art=art, notes=notes)

    def table(self, name, pill, title, head, rows, widths=None, src=None, chip=None, notes=None, size=19):
        """表格页：head = 表头列表；rows = [[单元格…]…]；widths = 每列宽（默认均分 1060）"""
        n = len(head)
        widths = widths or [1060 / n] * n
        xs, x = [], 120
        for w in widths:
            xs.append((x, w - 20))
            x += w
        e, last = TBL(240, xs, rows, head=head, size=size, x1=1180)
        assert last <= 600, f'{name} 表格内容太多（末行 y={last}）'
        self.page(name, pill, title, [GA('table', e)], src=src, chip=chip, notes=notes)

    def quote(self, name, pill, title, big, small='', art='art_onedoor.png', notes=None):
        """金句页：左侧大字 + 右侧一扇门"""
        e, last, _ = para(120, 300, big, 600, 36, 52, fill=DARK, bold=True)
        if small:
            s, last, _ = para(120, last + 60, small, 600, 22, 32, fill=SEC)
            e += s
        b = ART.get(art) or self._fit(art, (760, 300, 430, 300))
        self.page(name, pill, title, [GA('quote', e), G('quote-art', f'{b[0]:g} {b[1]:g} {b[2]:g} {b[3]:g}', [IMG(art, *b)])],
                  ground=False, notes=notes)

    def raw(self, name, role, svg, notes=None):
        """直接放一页手写 SVG（页码请自己写）"""
        self._add(name, role, lambda pn: svg, notes)

    # ----- 检查与输出 -----
    def render(self):
        num = {p[0]: i + 1 for i, p in enumerate(self.pages)}
        out = {}
        for i, (name, role, build, notes) in enumerate(self.pages, 1):
            s = build(i)

            def sub(m):
                assert m[1] in num, f'{name}: 链接到不存在的页 {m[1]}'
                return f'#slide-{num[m[1]]}'
            out[name] = (i, re.sub(r'#slide-@([a-z0-9_]+)@', sub, s), notes)
        return out

    def lint(self, pages):
        NS = '{http://www.w3.org/2000/svg}'
        warn = 0
        for name, (i, svg, notes) in pages.items():
            root = ET.fromstring(svg)
            boxes, imgs = [], []
            for t in root.iter(NS + 'text'):
                txt = ''.join(t.itertext())
                if not txt.strip():
                    continue
                x, y, size = float(t.get('x')), float(t.get('y')), float(t.get('font-size'))
                ls = float(t.get('letter-spacing') or 0)
                w = wunits(txt) * size + ls * len(txt)
                an = t.get('text-anchor')
                x -= w / 2 if an == 'middle' else w if an == 'end' else 0
                bb = (x, y - 0.85 * size, x + w, y + 0.15 * size, txt)
                if size < 14:
                    print(f'  !! {i:02d}_{name}: 字号 {size:g} 太小：{txt[:20]}')
                    warn += 1
                if bb[2] > 1212 or bb[3] > 716 or bb[0] < 60:
                    print(f'  !! {i:02d}_{name}: 文字出界 右{bb[2]:.0f} 下{bb[3]:.0f}：{txt[:30]}')
                    warn += 1
                boxes.append(bb)
            for im in root.iter(NS + 'image'):
                h = im.get('href')
                if h.endswith(('paper_bg.png', 'art_ground.png')):
                    continue
                f = os.path.join(self.P, 'svg_output', h)
                if not os.path.exists(os.path.normpath(f)):
                    print(f'  !! {i:02d}_{name}: 缺图片 {h}')
                    warn += 1
                x, y, w, hh = (float(im.get(k)) for k in ('x', 'y', 'width', 'height'))
                imgs.append((x, y, x + w, y + hh, h))
            for a in range(len(boxes)):
                for b in range(a + 1, len(boxes)):
                    p, q = boxes[a], boxes[b]
                    if min(p[2], q[2]) - max(p[0], q[0]) > 4 and min(p[3], q[3]) - max(p[1], q[1]) > 3:
                        print(f'  !! {i:02d}_{name}: 文字重叠 [{p[4][:16]}] × [{q[4][:16]}]')
                        warn += 1
                for im in imgs:
                    p = boxes[a]
                    if min(p[2], im[2]) - max(p[0], im[0]) > 6 and min(p[3], im[3]) - max(p[1], im[1]) > 6:
                        print(f'  !! {i:02d}_{name}: 文字压到图片 {os.path.basename(im[4])}：{p[4][:16]}')
                        warn += 1
            if role_of(svg) == 'content' and not notes:
                print(f'  .. {i:02d}_{name}: 还没有讲稿 notes')
            if role_of(svg) == 'content':
                ids = [g.get('id') or '' for g in root.findall(NS + 'g')]
                blocks = [k for k in ids if k not in ('header', 'footer', 'page-number', 'logo', 'ground') and not k.startswith('illus')]
                low = max([b[3] for b in boxes if b[3] < 640] + [0])   # 不算来源行和页码
                if not any(k.startswith('illus') for k in ids):
                    print(f'  .. {i:02d}_{name}: 没有插画（成品每个正文页标题右上都有一张，见 recipes.md）')
                if (len(blocks) < 2 and low < 560) or low < 520:
                    print(f'  .. {i:02d}_{name}: 页面偏空（{len(blocks)} 个内容块，最低文字 y={low:.0f}）；成品一般 2–4 块、铺到 y≈600')
        return warn

    def run(self, argv=None):
        argv = sys.argv[1:] if argv is None else argv
        pages = self.render()
        warn = self.lint(pages)
        print(f'共 {len(pages)} 页，问题 {warn} 处')
        if '--preview' in argv:
            out = os.path.join(self.P, 'preview')
            os.makedirs(out, exist_ok=True)
            for f in glob.glob(out + '/*.svg') + glob.glob(out + '/*.png'):
                os.remove(f)
            # librsvg 不读上级目录的图片：把用到的图复制进 preview/images/，路径改成 images/
            shutil.rmtree(os.path.join(out, 'images'), ignore_errors=True)
            os.makedirs(os.path.join(out, 'images'))
            rsvg = shutil.which('rsvg-convert')
            assert rsvg, '缺 rsvg-convert：brew install librsvg'
            for name, (i, svg, _) in pages.items():
                for h in set(re.findall(r'href="\.\./images/([^"]+)"', svg)):
                    src = os.path.join(self.P, 'images', h)
                    if os.path.exists(src):
                        shutil.copy(src, os.path.join(out, 'images', h))
                f = f'{out}/{i:02d}_{name}.svg'
                open(f, 'w', encoding='utf-8').write(svg.replace('"../images/', '"images/'))
                subprocess.run([rsvg, '-w', '960', '-o', f[:-4] + '.png', f], check=True, cwd=out)
            print('预览已写到', out)
        if '--write' in argv:
            assert warn == 0 or '--force' in argv, '有问题未解决；确认无碍可加 --force'
            sv, nt = os.path.join(self.P, 'svg_output'), os.path.join(self.P, 'notes')
            os.makedirs(sv, exist_ok=True)
            os.makedirs(nt, exist_ok=True)
            for f in glob.glob(sv + '/*.svg') + glob.glob(nt + '/[0-9][0-9]_*.md'):
                os.remove(f)
            for name, (i, svg, notes) in pages.items():
                open(f'{sv}/{i:02d}_{name}.svg', 'w', encoding='utf-8').write(svg)
                if notes:
                    open(f'{nt}/{i:02d}_{name}.md', 'w', encoding='utf-8').write(notes.strip() + '\n')
            print(f'已写 {len(pages)} 页到 svg_output/，讲稿到 notes/')
        return warn


def role_of(svg):
    m = re.search(r'data-pptx-page-role="(\w+)"', svg)
    return m[1] if m else ''


def notes(talk, minutes=1, transition='', sources=()):
    """按固定格式拼讲稿：这页要讲的话 / 过渡 / 来源"""
    s = f'## 这页要讲的话（约 {minutes:g} 分钟）\n\n{talk.strip()}\n'
    if transition:
        s += f'\n过渡：{transition}\n'
    if sources:
        s += '\n## 来源\n\n' + ''.join(f'- {x}\n' for x in sources)
    return s
