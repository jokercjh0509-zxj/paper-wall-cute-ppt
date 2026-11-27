"""
紫色纸墙风格 PPT 素材生成器（16:9，1920x1080）
用法：python3 zine_style.py          -> 生成 out/ 下全部页面的 SVG + PNG（整页预览）
      以及 out/art/ 下不含文字、不含纸底的透明插画层（给可编辑 PPT 用）
依赖：Python 3；PNG 导出需要 rsvg-convert（macOS: brew install librsvg）
"""
import random, os, subprocess, shutil

W, H = 1920, 1080
# ---------- 设计令牌（不要改动，保持整套一致） ----------
C = dict(
    paper="#F6F2EB",   # 暖白纸
    ink="#2C2731",     # 墨色：小人、地平线、细线
    wall="#ABA6A0",    # 纸墙暖灰
    rim1="#DAD6D0", rim2="#BDB8B2", rim_line="#4A4550",  # 撕纸边三层灰阶
    wall_mark="#7E7973",
    violet="#5F2AAE",  # 唯一高饱和色：门
    title="#3A2A55",   # 标题深紫
    sub="#4B3F63",     # 副标题/编号
    body="#3D3744",    # 正文
    gray="#6B6577",    # 辅助文字、页码
    rule="#9C978F",    # 正文分隔细线
)
SERIF = "'Songti SC','STSong','SimSun','Noto Serif CJK SC','Noto Serif SC',serif"   # 标题：宋体
SANS = "'Microsoft YaHei','PingFang SC','Noto Sans CJK SC',sans-serif"             # 正文：微软雅黑
BASE = 800  # 插画地平线 y

def defs(seed):
    return f'''<defs>
<filter id="grain" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="{seed}" result="n"/>
 <feColorMatrix in="n" type="matrix" values="0 0 0 0 0.35  0 0 0 0 0.31  0 0 0 0 0.28  0 0 0 0.10 0"/>
</filter>
<filter id="fiber" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency="0.012 0.18" numOctaves="2" seed="{seed+3}" result="n"/>
 <feColorMatrix in="n" type="matrix" values="0 0 0 0 0.45  0 0 0 0 0.40  0 0 0 0 0.36  0 0 0 0.05 0"/>
</filter>
<filter id="ink" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
 <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="2" seed="{seed+7}" result="t"/>
 <feDisplacementMap in="SourceGraphic" in2="t" scale="4" xChannelSelector="R" yChannelSelector="G" result="d"/>
 <feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="1" seed="{seed+9}" result="s"/>
 <feColorMatrix in="s" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 1.75" result="m"/>
 <feComposite in="d" in2="m" operator="in"/>
</filter>
</defs>'''

def paper():
    return (f'<rect width="{W}" height="{H}" fill="{C["paper"]}"/>'
            f'<rect width="{W}" height="{H}" filter="url(#fiber)"/><rect width="{W}" height="{H}" filter="url(#grain)"/>')

# ---------- 基础笔画 ----------
def torn(x0, x1, y, amp, step, r):
    pts, x = [], x0
    while x < x1:
        pts.append((x, y + r.uniform(-amp, amp))); x += r.uniform(step*.4, step*1.3)
    pts.append((x1, y + r.uniform(-amp, amp)))
    return pts

def broken_line(x0, y0, x1, y1, r, color, w, gaps=4):
    cuts = sorted(r.uniform(.05, .95) for _ in range(gaps)); b = [0]+cuts+[1]; out = ''
    for i in range(len(b)-1):
        a = b[i]+(.012 if i else 0); e = b[i+1]-(.012 if i < len(b)-2 else 0)
        out += (f'<line x1="{x0+(x1-x0)*a:.1f}" y1="{y0+(y1-y0)*a+r.uniform(-1.2,1.2):.1f}" '
                f'x2="{x0+(x1-x0)*e:.1f}" y2="{y0+(y1-y0)*e+r.uniform(-1.2,1.2):.1f}" stroke="{color}" '
                f'stroke-width="{w*r.uniform(.8,1.2):.2f}" stroke-linecap="round"/>')
    return out

def ground(r, x0, x1, gaps=2):
    return '<g>' + broken_line(x0, BASE+2, x1, BASE+1, r, C["ink"], 2.4, gaps) + '</g>'

def wall(r, x0, x1, top, base=BASE):
    top, base = int(top), int(base)
    tp = torn(x0, x1, top, 8, 26, r)
    pl = ([(x0, base)] + [(x0+r.uniform(-4,4), y) for y in range(base-60, top+20, -70)] + tp
          + [(x1+r.uniform(-5,5), y) for y in range(top+40, base-20, 65)] + [(x1, base)])
    out = ''
    for off, col in [(13, C["rim1"]), (8, C["rim2"])]:
        band = [(a, c-off) for a, c in tp] + [(a, c+2) for a, c in tp][::-1]
        out += f'<polygon points="{" ".join(f"{a:.1f},{c:.1f}" for a,c in band)}" fill="{col}"/>'
    out += f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in pl)}" fill="{C["wall"]}"/>'
    out += (f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in tp)}" fill="none" stroke="{C["rim_line"]}" '
            f'stroke-width="2.2" opacity=".75"/>')
    for _ in range(int((x1-x0)*(base-top)/9000)):
        out += (f'<rect x="{r.uniform(x0+20,x1-40):.0f}" y="{r.uniform(top+30,base-30):.0f}" '
                f'width="{r.uniform(6,22):.0f}" height="1.6" fill="{C["wall_mark"]}" opacity=".5"/>')
    return out

def door(x, w, top, base=BASE, sill=True):
    d = f'M{x},{base} L{x},{top+w/2} A{w/2},{w/2} 0 0 1 {x+w},{top+w/2} L{x+w},{base} Z'
    out = f'<path d="{d}" fill="{C["violet"]}"/>'
    if sill: out += f'<rect x="{x-8}" y="{base-6}" width="{w+16}" height="6" fill="#5A5560"/>'
    return out

def figure(fx, fy=BASE, s=1.0, flip=False):
    t = f'translate({fx},{fy}) scale({-s if flip else s},{s}) translate({-fx},{-fy})'
    return (f'<g fill="{C["ink"]}" transform="{t}"><circle cx="{fx+3}" cy="{fy-66}" r="8.5"/>'
            f'<path d="M{fx-8},{fy-55} Q{fx+4},{fy-60} {fx+11},{fy-52} L{fx+9},{fy-26} L{fx+6},{fy} L{fx+1},{fy} '
            f'L{fx+1},{fy-24} L{fx-3},{fy} L{fx-8},{fy} L{fx-6},{fy-28} Z"/></g>')

def stairs(r, x, y, n, run=(34,46), rise=(20,28), w=2.2):
    d = f'M{x},{y}'
    for _ in range(n):
        x += r.uniform(*run); d += f' L{x:.1f},{y:.1f}'
        y -= r.uniform(*rise); d += f' L{x:.1f},{y:.1f}'
    return f'<path d="{d}" fill="none" stroke="{C["ink"]}" stroke-width="{w}" stroke-linecap="round"/>', (x, y)

def tick(x, y):
    return f'<rect x="{x:.1f}" y="{y-14:.1f}" width="3" height="14" fill="{C["ink"]}"/>'

# ---------- 插画母题（右半区，x≈960–1820，地平线 y=800） ----------
def motif_cover(r):          # 封面：一面墙、一扇门、门口的人，右侧分出两条路
    x0, x1 = 1150, 1590
    s = wall(r, x0, x1, 350) + door(1312, 138, 548) + ground(r, 1010, x0) + figure(1252)
    st, end = stairs(r, x1+6, BASE-2, 6); s += st + tick(end[0]+8, end[1])
    s += (f'<path d="M{x1+6},{BASE+1} C{x1+96},{BASE+3} {x1+176},{BASE-6} {x1+281},{BASE-2}" fill="none" '
          f'stroke="{C["ink"]}" stroke-width="2.2" stroke-dasharray="64 9 30 12 90 10"/>')
    return s + tick(x1+289, BASE-2)

def motif_path(r):           # 01 来路：远处一小段墙和门，身后一条断续的路，人已走到这里
    s = wall(r, 1060, 1250, 600) + door(1112, 76, 680)
    s += '<g>' + broken_line(1250, BASE+1, 1640, BASE+1, r, C["ink"], 2.2, 6) + '</g>'
    s += ground(r, 980, 1060, 1) + ground(r, 1640, 1800, 1)
    return s + figure(1650)

def motif_doors(r):          # 02 差异：同一面墙上两扇一样的门，人站在中间
    s = wall(r, 1110, 1700, 420) + door(1220, 118, 600) + door(1470, 118, 600)
    return s + ground(r, 960, 1110) + ground(r, 1700, 1800, 1) + figure(1396)

def motif_fork(r):           # 03 取舍：路在脚下分成两条，两头各有一扇一样的小门
    s = ground(r, 980, 1300, 2) + figure(1290)
    st, (ex, ey) = stairs(r, 1306, BASE-2, 5)
    s += st + door(ex+10, 54, ey-96, base=ey, sill=False)
    s += (f'<path d="M1306,{BASE+1} C1420,{BASE+4} 1560,{BASE-5} 1690,{BASE-1}" fill="none" stroke="{C["ink"]}" '
          f'stroke-width="2.2" stroke-dasharray="70 10 40 12 80 10"/>')
    return s + door(1700, 54, BASE-96, sill=False)

def motif_steps(r):          # 04 建议：一段台阶，人在第一级，台阶尽头是门
    s = ground(r, 980, 1200, 2)
    st, (ex, ey) = stairs(r, 1200, BASE-2, 8, run=(46,52), rise=(32,36))
    s += st + wall(r, ex-6, ex+150, ey-210, base=ey) + door(ex+40, 70, ey-130, base=ey)
    return s + figure(1236, BASE-2)

MOTIFS = {"cover": motif_cover, "path": motif_path, "doors": motif_doors, "fork": motif_fork, "steps": motif_steps}

# ---------- 版式 ----------
def svg(body, seed, with_paper=True):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + defs(seed) + (paper() if with_paper else '') + body + '</svg>')

def rule(x, y): return f'<rect x="{x}" y="{y}" width="64" height="2" fill="{C["title"]}"/>'
def pageno(n): return f'<text x="1740" y="1000" font-family="{SANS}" font-size="22" fill="{C["gray"]}" letter-spacing="2">{n:02d}</text>'

def cover_text(title, subtitle, speaker, org):
    x, y = 176, 520
    return (rule(x, y-150)
        + f'<text x="{x-6}" y="{y}" font-family="{SERIF}" font-size="118" font-weight="600" fill="{C["title"]}" letter-spacing="6">{title}</text>'
        + f'<text x="{x-2}" y="{y+92}" font-family="{SERIF}" font-size="54" fill="{C["sub"]}" letter-spacing="8">{subtitle}</text>'
        + f'<text x="{x}" y="{y+250}" font-family="{SANS}" font-size="26" fill="{C["gray"]}" letter-spacing="3">{speaker}</text>'
        + f'<rect x="{x+112}" y="{y+228}" width="1" height="28" fill="{C["gray"]}" opacity=".6"/>'
        + f'<text x="{x+138}" y="{y+250}" font-family="{SANS}" font-size="26" fill="{C["gray"]}" letter-spacing="3">{org}</text>')

def section_text(num, name, line, page):
    return (rule(180, 330)
        + f'<text x="176" y="440" font-family="{SERIF}" font-size="64" fill="{C["sub"]}" letter-spacing="4">{num:02d}</text>'
        + f'<text x="170" y="640" font-family="{SERIF}" font-size="190" font-weight="600" fill="{C["title"]}" letter-spacing="30">{name}</text>'
        + f'<text x="180" y="740" font-family="{SANS}" font-size="30" fill="{C["gray"]}" letter-spacing="4">{line}</text>'
        + pageno(page))

def content_two_col(r, num, section, title, left, right, page):
    s = (rule(180, 128)
        + f'<text x="180" y="176" font-family="{SANS}" font-size="24" fill="{C["gray"]}" letter-spacing="4">{num:02d}　{section}</text>'
        + f'<text x="176" y="268" font-family="{SERIF}" font-size="72" font-weight="600" fill="{C["title"]}" letter-spacing="6">{title}</text>')
    rules = ''
    for cx, (name, items) in [(180, left), (1010, right)]:
        s += f'<path d="M{cx},432 L{cx},389 A17,17 0 0 1 {cx+34},389 L{cx+34},432 Z" fill="{C["violet"]}"/>'
        s += f'<text x="{cx+56}" y="428" font-family="{SERIF}" font-size="52" font-weight="600" fill="{C["title"]}" letter-spacing="10">{name}</text>'
        for i, t in enumerate(items):
            y = 540 + i*110
            s += f'<text x="{cx}" y="{y}" font-family="{SERIF}" font-size="30" fill="{C["sub"]}">{i+1:02d}</text>'
            s += f'<text x="{cx+64}" y="{y}" font-family="{SANS}" font-size="32" fill="{C["body"]}" letter-spacing="2">{t}</text>'
            rules += f'<g opacity=".55">' + broken_line(cx, y+36, cx+640, y+36, r, C["rule"], 1.4, 2) + '</g>'
    rules += '<g opacity=".7">' + broken_line(900, 360, 900, 860, r, C["ink"], 1.6, 3) + '</g>'
    return s, rules + content_art(r)

def content_art(r):  # 正文页底部：地平线 + 中线脚下的小人
    return ('<g>' + broken_line(180, 930, 1740, 930, r, C["ink"], 2.0, 5) + '</g>'
            + figure(893, 930, 0.8))

# ---------- 输出 ----------
def write(name, art, text, seed, out="out"):
    os.makedirs(f"{out}/art", exist_ok=True)
    art = f'<g filter="url(#ink)">{art}</g>'   # 所有插画统一过一次干墨滤镜
    open(f"{out}/{name}.svg", "w").write(svg(art + text, seed))
    open(f"{out}/art/{name}_art.svg", "w").write(svg(art, seed, with_paper=False))
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), f"{out}/{name}.svg", "-o", f"{out}/{name}.png"], check=True)
        subprocess.run(["rsvg-convert", "-w", str(W*2), "-h", str(H*2), f"{out}/art/{name}_art.svg", "-o", f"{out}/art/{name}_art@2x.png"], check=True)

if __name__ == "__main__":
    # 演示：生成封面、四个章节页、一页双栏正文和纸底到 ./out（文字均为占位）
    write("00_cover", motif_cover(random.Random(11)),
          cover_text("分享主题", "一句副标题", "分享人", "场合 · 日期"), 5)
    sections = [(1, "起点", "这一部分讲什么", "path"),
                (2, "对比", "两种做法有什么不同", "doors"),
                (3, "选择", "怎么选，先想清楚要什么", "fork"),
                (4, "行动", "接下来可以做的几件事", "steps")]
    for i, (n, name, line, m) in enumerate(sections):
        write(f"{n:02d}_section_{m}", MOTIFS[m](random.Random(31+n)), section_text(n, name, line, 2+i*3), 5)
    r = random.Random(47)
    text, art = content_two_col(r, 2, "对比", "两种做法",
        ("做法甲", ["要点一", "要点二", "要点三"]),
        ("做法乙", ["要点一", "要点二", "要点三"]), 6)
    write("02_content_two_col", art, text, 5)
    open("out/art/paper_bg.svg", "w").write(svg("", 5))
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), "out/art/paper_bg.svg", "-o", "out/art/paper_bg.png"], check=True)
