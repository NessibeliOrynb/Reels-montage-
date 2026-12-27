import sys, os
src = open('/tmp/claude-0/s/833764629132/scratchpad/render3.py').read()
src = src[:src.index('_bends = {round(b, 2)')]
sys.argv = ['x', 'preview', '/tmp/x', '0']
g = {'__file__': '/tmp/claude-0/s/833764629132/scratchpad/render3.py', '__name__': 'cards'}
exec(src, g)
Image, ImageFilter, np = g['Image'], g['ImageFilter'], g['np']
OUT = '/home/user/Reels-montage-/output/capcut_cards'
os.makedirs(OUT, exist_ok=True)
scenes = [('1_jinaq', 'scene_savings', 3.0), ('2_ui_bolmauy', 'scene_nohouse', 3.0), ('3_resmi_tabys', 'scene_income', 3.0),
          ('4_paiyz', 'scene_rates', 4.0), ('5_nesie_somasy', 'scene_amounts', 5.0), ('6_baldyq_juie', 'scene_points', 3.0)]
for name, fn, t in scenes:
    panel = Image.fromarray(g[fn](t))               # 1080x900
    panel.save(f'{OUT}/{name}_panel_1080x900.png')
    # overlay: rounded card with shadow on a transparent 9:16 canvas
    cw = 960; ch = int(panel.height * cw / panel.width)
    card = panel.resize((cw, ch), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (cw, ch), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), 48, fill=255)
    card.putalpha(m)
    canvas = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    sh = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    shm = Image.new('L', (1080, 1920), 0)
    ImageDraw.Draw(shm).rounded_rectangle((60, 130, 60 + cw, 130 + ch), 48, fill=110)
    sh.putalpha(shm.filter(ImageFilter.GaussianBlur(22)))
    canvas.alpha_composite(sh)
    canvas.alpha_composite(card, (60, 110))
    canvas.save(f'{OUT}/{name}_overlay_1080x1920.png')
    print(name, 'ok')
