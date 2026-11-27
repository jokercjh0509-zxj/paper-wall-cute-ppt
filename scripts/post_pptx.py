"""导出后的 PPTX 修整与检查（ppt-master 导出之后运行）。
用法：python3 post_pptx.py 输入.pptx 输出.pptx [--hide 12,13] [--slack 0.25]
- 文字框加宽：WPS / LibreOffice 会给中文和数字之间加空隙，导致最后一个字被挤到第二行；给不换行的文字框留余量。
- 链接颜色：整框都是同一个链接时，把链接挪到形状上，保持设计色、不出下划线；句中链接改用门的紫色。
- --hide：把指定页设为隐藏（例如备用页）。
- 检查：每个链接都指向存在的页；每页都有讲稿（少于 40 字算没有）。
"""
import sys, zipfile, re, os
args = sys.argv[1:]
src, dst = args[0], args[1]
HIDE = set()
SLACK = 0.25
if '--hide' in args:
    HIDE = {int(x) for x in args[args.index('--hide') + 1].split(',') if x}
if '--slack' in args:
    SLACK = float(args[args.index('--slack') + 1])
tmp = dst + '.tmp'
EMU = 9525
SW = 1280 * EMU
# The converter sizes every text box to its own width estimate (wrap="none"). PowerPoint never wraps these,
# but WPS / LibreOffice add spacing between CJK and digits and then wrap the last character onto a second line.
# Give every plain text box some slack on the side(s) the text does not hang from. Optional 3rd arg: slack ratio.
widened = 0


def widen_box(m):
    global widened
    sp = m.group(0)
    if 'wrap="none"' not in sp or '<a:t' not in sp or 'hlinkClick' in sp or ' rot="' in sp:
        return sp
    g = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/>\s*<a:ext cx="(\d+)" cy="(\d+)"/>', sp)
    if not g:
        return sp
    a = re.search(r'<a:pPr algn="(\w+)"', sp)
    al = a[1] if a else 'l'
    x, cx = int(g[1]), int(g[3])
    add = int(cx * SLACK) + 12 * EMU
    if al == 'l':
        nx, ncx = x, min(cx + add, SW - x)
    elif al == 'r':
        nx = max(0, x - add)
        ncx = cx + (x - nx)
    elif al == 'ctr':
        h = max(0, min(add // 2, x, SW - (x + cx)))
        nx, ncx = x - h, cx + 2 * h
    else:
        return sp
    if ncx <= cx:
        return sp
    widened += 1
    return sp[:g.start()] + f'<a:off x="{nx}" y="{g[2]}"/>\n<a:ext cx="{ncx}" cy="{g[4]}"/>' + sp[g.end():]


lifted = 0
LINK = '5F2AAE'


def lift_link(m):
    """A run-level hyperlink makes viewers repaint the text in the theme link colour with an underline.
    When every run of a text box carries the same link, move it to the shape: same click target, designed colour."""
    global lifted
    sp = m.group(0)
    hl = re.findall(r'<a:hlinkClick\b[^>]*/>', sp)
    if not hl:
        return sp
    runs = re.findall(r'<a:r>.*?</a:r>', sp, flags=re.S)
    if len(set(hl)) != 1 or any('hlinkClick' not in r for r in runs):
        return sp
    c = re.search(r'<p:cNvPr\b([^>]*)/>', sp)
    if not c:
        return sp
    body = sp.replace(hl[0], '')
    body = body.replace(c.group(0), f'<p:cNvPr{c.group(1)}>{hl[0]}</p:cNvPr>', 1)
    lifted += 1
    return body


def theme_links(x):
    """Links that stay inside a sentence keep the underline; give them the deck purple instead of default blue."""
    for tag in ('hlink', 'folHlink'):
        x, n = re.subn(rf'(<a:{tag}>\s*<a:srgbClr val=")[0-9A-Fa-f]{{6}}(")', rf'\g<1>{LINK}\g<2>', x)
        assert n == 1, tag
    return x


zin = zipfile.ZipFile(src)
zout = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
hidden = []
for it in zin.infolist():
    d = zin.read(it.filename)
    m = re.fullmatch(r'ppt/slides/slide(\d+)\.xml', it.filename)
    if m:
        d = re.sub(r'<p:sp>.*?</p:sp>', widen_box, d.decode('utf-8'), flags=re.S).encode('utf-8')
        d = re.sub(r'<p:sp>.*?</p:sp>', lift_link, d.decode('utf-8'), flags=re.S).encode('utf-8')
    if re.fullmatch(r'ppt/theme/theme\d+\.xml', it.filename):
        d = theme_links(d.decode('utf-8')).encode('utf-8')
    if m and int(m.group(1)) in HIDE:
        s = d.decode('utf-8')
        if ' show="0"' not in s:
            s, n = re.subn(r'<p:sld\b', '<p:sld show="0"', s, count=1)
            assert n == 1
        d = s.encode('utf-8')
        hidden.append(int(m.group(1)))
    zout.writestr(it, d)
zout.close()
os.replace(tmp, dst)

z = zipfile.ZipFile(dst)
names = z.namelist()
nslides = len([n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)])
print('页数', nslides, '隐藏', sorted(hidden) or '-', '加宽文字框', widened, '链接挪到形状', lifted)
vis = [i for i in range(1, nslides + 1) if ' show="0"' in z.read(f'ppt/slides/slide{i}.xml').decode()[:600]]
assert set(vis) >= HIDE, vis
base = {os.path.basename(n) for n in names}
bad, cnt, nonotes, links = [], 0, [], {}
for i in range(1, nslides + 1):
    xml = z.read(f'ppt/slides/slide{i}.xml').decode()
    rels = z.read(f'ppt/slides/_rels/slide{i}.xml.rels').decode()
    rmap = {}
    for rel in re.findall(r'<Relationship\b[^>]*>', rels):
        a = re.search(r'\bId="([^"]+)"', rel)
        b = re.search(r'\bTarget="([^"]+)"', rel)
        if a and b:
            rmap[a[1]] = b[1]
    for rid in re.findall(r'<a:hlinkClick[^>]*r:id="([^"]*)"', xml):
        cnt += 1
        t = rmap.get(rid)
        if not t or (t.endswith('.xml') and os.path.basename(t) not in base):
            bad.append((i, rid, t))
        else:
            m = re.search(r'slide(\d+)\.xml', t)
            links.setdefault(i, []).append(int(m[1]) if m else t)
    nt = [t for t in rmap.values() if 'notesSlide' in t]
    if not nt:
        nonotes.append(i)
    else:
        nx = z.read('ppt/notesSlides/' + os.path.basename(nt[0])).decode()
        if len(''.join(re.findall(r'<a:t[^>]*>([^<]*)</a:t>', nx))) < 40:
            nonotes.append(i)
print('链接', cnt, '坏链接', bad or '无', '缺讲稿的页', nonotes or '无')
if bad:
    sys.exit('有坏链接')
for i in sorted(links):
    print(f'  第{i}页 -> {links[i]}')
