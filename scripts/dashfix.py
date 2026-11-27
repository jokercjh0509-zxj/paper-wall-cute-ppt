"""让虚线两端收在整段上，不留残缺的短横或小点。用法：python3 dashfix.py <svg_output目录>"""
import re, glob, math, sys
for f in glob.glob(sys.argv[1].rstrip('/') + '/*.svg'):
    s = open(f).read(); n0 = s
    def fix(m):
        tag = m.group(0)
        g = lambda k: float(re.search(k + r'="([\d.]+)"', tag).group(1))
        L = math.hypot(g('x2') - g('x1'), g('y2') - g('y1'))
        a, b = map(float, re.search(r'stroke-dasharray="([\d.]+) ([\d.]+)"', tag).groups())
        n = max(1, round((L + b) / (a + b))); a2 = (L - (n - 1) * b) / n
        return re.sub(r'stroke-dasharray="[\d.]+ [\d.]+"', f'stroke-dasharray="{a2:.2f} {b:g}"', tag)
    s = re.sub(r'<line [^>]*stroke-dasharray="[\d.]+ [\d.]+"[^>]*/>', fix, s)
    if s != n0: open(f, 'w').write(s); print('fixed', f.split('/')[-1])
