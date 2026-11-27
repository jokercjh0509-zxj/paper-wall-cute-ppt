"""根据 scenes.json 写插画提示词：prompts/<名>.md（只有场景）和 logs/<名>.prompt.txt（公共风格 + 场景，交给 Codex）。

用法：python3 make_prompts.py <项目目录> [scenes.json，默认 <项目目录>/scenes.json]

scenes.json 格式：
{
  "cast": "主角描述（英文），会替换公共风格里的 {CAST}；没有固定主角可写空字符串",
  "cast_sheet": "（可选）定妆图要求（英文），写了就多出一份 cast_model_sheet 提示词",
  "scenes": [
    {"name": "img_intro", "topic": "页面标题", "ratio": 3.0,
     "desc": "英文场景描述：画什么、谁在做什么、摆什么道具"}
  ]
}
ratio = 画面内容的宽高比，按要放进去的空位来定（标题右侧细长空位≈3，右半栏≈1.1）。
desc 里自己写了 COMPOSITION: 时不再追加默认构图要求。
如 ref/cast_model_sheet.png 存在，会作为第 1 张参考图（主角定妆图）。
写了 cast_sheet 时先出定妆图：gen_illus.sh <项目> cast_model_sheet，满意后
  cp images/cast_model_sheet.png ref/cast_model_sheet.png，再重跑本脚本（之后每张都带上它）。
"""
import json, os, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.abspath(sys.argv[1])
cfg = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(P, 'scenes.json'), encoding='utf-8'))

WIDE = ('COMPOSITION: this picture will sit in a WIDE, LOW empty slot at the corner of a text slide. Arrange everything in ONE horizontal band '
        'standing on a single thin broken ink ground line, nothing tall, little or no wall (a low wall strip at most). The drawn content, '
        'ignoring the empty paper around it, should be about {r}:1 wide-to-high. Keep the paper background completely plain and uniform '
        '(no cast shadows on the background, no texture) because the background will be cut away.')
SQUARE = ('COMPOSITION: about {r}:1 wide-to-high, all on one ground line, plain uniform background (it will be cut away), no cast shadows.')

cast = cfg.get('cast', '').strip() or 'No fixed characters. If an animal or person appears, keep it in the same cute style and simple.'
common = open(os.path.join(SKILL, 'assets/prompts/00_common_style.md'), encoding='utf-8').read()
common = common.split('\n', 1)[1].lstrip() if common.startswith('#') else common   # 去掉中文说明标题
common = common.replace('{CAST}', cast).rstrip() + '\n'

refs = []
if os.path.exists(os.path.join(P, 'ref/cast_model_sheet.png')):
    refs.append(('ref/cast_model_sheet.png', 'BINDING character design for the cast: copy shape, proportions, colors, markings and drawing style exactly.'))
refs += [('ref/style_cute_generic.png', 'the overall cute line/watercolor rendering and composition language.'),
         ('ref/style_ref_wall_door.png', 'the wall and door.')]

SHEET = ('COMPOSITION: a CHARACTER MODEL SHEET, not a scene. Show every CAST character side by side at the same scale, full body, '
         'each one twice (front view and three-quarter view), all standing on one shared thin broken ink ground line, evenly spaced. '
         'NO wall, NO door, NO furniture, NO props, nothing else in the picture. Plain uniform paper background (no shadows). '
         'Draw each character exactly as described in CAST; this sheet will be the binding reference for every later illustration.')
style_refs = [r for r in refs if 'cast_model_sheet' not in r[0]]

os.makedirs(os.path.join(P, 'prompts'), exist_ok=True)
os.makedirs(os.path.join(P, 'logs'), exist_ok=True)
names = []
scenes = list(cfg.get('scenes', []))
if cfg.get('cast_sheet', '').strip():
    scenes.insert(0, {'name': 'cast_model_sheet', 'topic': 'cast model sheet', 'ratio': 2.0,
                      'desc': cfg['cast_sheet'].strip() + '\n' + SHEET, 'refs': style_refs})
for sc in scenes:
    n, topic, desc, r = sc['name'], sc.get('topic', sc['name']), sc['desc'].strip(), float(sc.get('ratio', 2.5))
    assert n.replace('_', '').isalnum() and n.isascii(), f'图片名只用英文、数字、下划线：{n}'
    comp = '' if 'COMPOSITION:' in desc else '\n' + (WIDE if r >= 2 else SQUARE).format(r=r)
    rs = sc.get('refs', refs)
    REFS = 'ATTACHED REFERENCES (in order):\n' + ''.join(f'{i}. {os.path.basename(f)} — {d}\n' for i, (f, d) in enumerate(rs, 1))
    scene = (f'SCENE (filename: images/{n}.png) — for the "{topic}" page:\n{desc}{comp}\n\n{REFS}\n'
             f'Save the final PNG directly to ./images/{n}.png (overwrite), not to any other folder.\n')
    open(os.path.join(P, f'prompts/{n}.md'), 'w', encoding='utf-8').write(scene)
    open(os.path.join(P, f'logs/{n}.prompt.txt'), 'w', encoding='utf-8').write(common + '\n' + scene)
    open(os.path.join(P, f'logs/{n}.refs'), 'w').write('\n'.join(f for f, _ in rs) + '\n')
    names.append(n)
print(f'已写 {len(names)} 份提示词：', ' '.join(names))
