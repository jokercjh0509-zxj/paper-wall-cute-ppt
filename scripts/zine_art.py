"""
纸墙风格插画生成器（与 zine_style.py 放在同一目录）。
设计坐标 1920x1080；输出透明 PNG（2560x1440 渲染后自动裁边），并打印在 1280x720 幻灯片里的摆放位置 x/y/w/h。

用法：
  python3 zine_art.py --out <images目录> all            # 生成全部标准母题 + 纸底
  python3 zine_art.py --out <images目录> cover doors     # 只生成指定母题
  python3 zine_art.py --list                             # 列出母题
依赖：rsvg-convert（librsvg）、ImageMagick（magick 或 convert）
"""
import argparse, os, random, shutil, subprocess, sys, tempfile
IM = "magick" if shutil.which("magick") else "convert"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zine_style as Z
from zine_style import C, BASE, wall, door, figure, ground, stairs, broken_line, svg

def emit(out, name, body, seed=5):
    tmp = tempfile.mkdtemp()
    f = f"{tmp}/{name}.svg"; full = f"{tmp}/{name}_full.png"
    open(f, "w").write(svg(f'<g filter="url(#ink)">{body}</g>', seed, with_paper=False))
    subprocess.run(["rsvg-convert", "-w", "2560", "-h", "1440", f, "-o", full], check=True)
    geo = subprocess.run([IM, full, "-trim", "-format", "%w %h %X %Y", "info:"],
                         capture_output=True, text=True).stdout.split()
    w, h, x, y = int(geo[0]), int(geo[1]), int(geo[2].lstrip('+')), int(geo[3].lstrip('+'))
    pad = 8; x = max(0, x-pad); y = max(0, y-pad); w = min(2560-x, w+2*pad); h = min(1440-y, h+2*pad)
    subprocess.run([IM, full, "-crop", f"{w}x{h}+{x}+{y}", "+repage", f"{out}/{name}.png"], check=True)
    print(f"{name}.png  x={x/2:.1f} y={y/2:.1f} w={w/2:.1f} h={h/2:.1f}")

# ---------- 母题（右半区插画、正文页小插画） ----------
def m_cover():    return Z.motif_cover(random.Random(11))      # 封面：墙+紫门+门口小人+两条路
def m_path():     return Z.motif_path(random.Random(32))       # 章节：来时的路
def m_doors():    return Z.motif_doors(random.Random(33))      # 章节：两扇一样的门（对比、差异）
def m_fork():     return Z.motif_fork(random.Random(34))       # 章节：分岔路（选择）
def m_steps():    return Z.motif_steps(random.Random(35))      # 章节：台阶尽头的门（建议、行动）

def m_ground():   # 正文页底部：地平线 + 右侧小人（放在 x=114.5 y=606）
    r = random.Random(47)
    return broken_line(180, 975, 1740, 975, r, C["ink"], 2.0, 6) + figure(1690, 975, 0.8)

def m_timeline(n=5):   # 时间线：n 个节点刻度，最后一站是小紫门 + 走路的小人
    r = random.Random(53)
    xs = [270 + i*(1320/(n-1)) for i in range(n)]
    s = broken_line(180, 780, 1760, 780, r, C["ink"], 2.2, 5)
    for x in xs[:-1]: s += f'<rect x="{x:.0f}" y="764" width="4" height="16" fill="{C["ink"]}"/>'
    return s + door(xs[-1]-6, 46, 700, base=780, sill=False) + figure(1700, 780, 0.85)

def m_onedoor():  # 右侧一面墙一扇门，门前小人（列表页右侧配图）
    r = random.Random(61)
    return (wall(r, 1300, 1660, 560, base=900) + door(1420, 110, 700, base=900)
            + broken_line(1180, 902, 1300, 901, r, C["ink"], 2.4, 1)
            + broken_line(1660, 901, 1780, 902, r, C["ink"], 2.4, 1) + figure(1356, 900))

def m_steps3():   # 三级大台阶，台阶上放三段文字，顶端小紫门（流程、递进）
    d = 'M180,930 L560,930'; x, y = 560, 930
    for _ in range(3):
        y2 = y-150; d += f' L{x},{y2} L{x+400},{y2}'; x += 400; y = y2
    return (f'<path d="{d}" fill="none" stroke="{C["ink"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
            + door(1680, 64, y-128, base=y, sill=False) + figure(470, 930))

def m_fork3():    # 小人面前分出三条路，每条尽头一扇一样的小门（三个维度、三种选择）
    r = random.Random(91); ox, oy = 420, 705
    s = broken_line(180, oy, ox, oy, r, C["ink"], 2.4, 1) + figure(300, oy)
    for ty in (495, 705, 915):
        s += (f'<path d="M{ox},{oy} C{ox+200},{oy} {ox+260},{ty} {ox+480},{ty} L940,{ty}" fill="none" stroke="{C["ink"]}" '
              f'stroke-width="2.2" stroke-linecap="round" stroke-dasharray="70 10 36 12 90 10"/>')
        s += door(950, 40, ty-70, base=ty, sill=False)
    return s

def m_end_left(): # 结尾页左下：小人从门里走出来，沿路走向右侧（右侧可放二维码名片）
    r = random.Random(101); B = 930
    s = wall(r, 480, 770, 690, base=B) + door(578, 92, 800, base=B)
    s += broken_line(170, B+2, 480, B+1, r, C["ink"], 2.4, 2)
    s += (f'<path d="M774,{B+1} C860,{B+3} 980,{B-4} 1140,{B-1}" fill="none" stroke="{C["ink"]}" '
          f'stroke-width="2.2" stroke-dasharray="64 10 36 12 80 10"/>')
    return s + figure(990, B)

MOTIFS = {"cover": m_cover, "sec_path": m_path, "sec_doors": m_doors, "sec_fork": m_fork, "sec_steps": m_steps,
          "ground": m_ground, "timeline": m_timeline, "onedoor": m_onedoor, "steps3": m_steps3,
          "fork3": m_fork3, "end_left": m_end_left}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="images"); ap.add_argument("--list", action="store_true")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    if a.list: print("\n".join(MOTIFS)); sys.exit()
    os.makedirs(a.out, exist_ok=True)
    names = list(MOTIFS) if (not a.names or a.names == ["all"]) else a.names
    if not a.names or "all" in a.names:
        p = f"{a.out}/paper_bg.svg"; open(p, "w").write(svg("", 5))
        subprocess.run(["rsvg-convert", "-w", "2560", "-h", "1440", p, "-o", f"{a.out}/paper_bg.png"], check=True)
        os.remove(p); print("paper_bg.png  full canvas (background)")
    for n in names: emit(a.out, "art_" + n, MOTIFS[n]())
