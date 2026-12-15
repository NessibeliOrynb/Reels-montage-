import json, subprocess, sys, math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
SRC = f'{D}/dl/src.mov'
W, H, FPS = 1080, 1920, 30
MODE = sys.argv[1] if len(sys.argv) > 1 else 'preview'
OUT = sys.argv[2] if len(sys.argv) > 2 else f'{D}/out.mp4'

def font(name, size, var=None):
    f = ImageFont.truetype(f'{D}/fonts/{name}.ttf', size)
    if var:
        f.set_variation_by_axes([var])
    return f

# ---------------- transcript (whisper timings, corrected Kazakh spelling) ----------------
wh = json.load(open(f'{D}/src_words.json'))
corr = """Қолыңызда мүмкіндік болса, көлік алмаңыз, той жасамаңыз, алдымен бір бөлмелі пәтер алыңыз.
Қазір неге екенін айтамын.
Бір бөлмелі пәтер оңай сатылады, және оңай жалға беріледі.
Студент, жас отбасы да, жалғыз жүрген маман_да осындай пәтерді іздейді.
Сұраныс әрдайым болады.
Біріншіден, бұл сіздің алғашқы активіңіз, ақшаңыз шашылып кетпей, кірпіш_пен бетонға айналады.
Екіншіден, оны жалға берсеңіз, түскен ақша ипотекаңыздың бір_бөлігін жабады.
Үшіншіден, кейін үлкен пәтерге ауысқыңыз келсе, осы бір_бөлмелі пәтер сіздің бастапқы жарнаңыз болады.
Пәтерді бірден толық ақшасына алу міндетті_емес. Отбасы банкте жинап + мемлекеттік бағдарламаларға қатысуға + болады. Және арнайы санаттарға мемлекеттен қайтарымсыз көмек беріледі.
Мен өз жұмысымда көп адамдардың бір бөлмелі пәтерден бастағанын көріп жүрмін.
Бүгін жалдап тұрған пәтеріңізге төлеп жүрген ақша басқа біреудің + ипотекасын жауып жатыр.
Неге сол ақшаны өз пәтеріңізге төлемеске?
Сіздің табысыңыз бен қай бағдарлама арқылы пәтер алуға болатынын есептеп беремін. Маған директке жазыңыз.""".split()
assert len(corr) == len(wh), (len(corr), len(wh))
words = []
for (a, b, _), t in zip(wh, corr):
    if t == '+':
        words[-1][1] = b + 0.35
    else:
        words.append([a + 0.35, b + 0.35, t.replace('_', ' ')])
# fix: whisper put "Біріншіден" early; nudge known starts
# ---------------- cuts (source seconds) ----------------
KEEP = [(0.62, 7.78), (8.12, 19.42), (20.18, 26.36), (27.78, 33.12), (34.0, 40.94),
        (41.66, 58.86), (60.08, 68.95), (70.0, 76.4)]
src_frames = []
for a, b in KEEP:
    src_frames += list(range(round(a * FPS), round(b * FPS)))
OLD_KEEP = list(KEEP)
_au = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
_DUR = len(_au) / 16000
def _db(t):
    s_ = _au[int(t * 16000):int((t + 0.05) * 16000)]
    return -99 if len(s_) == 0 else 20 * np.log10(np.sqrt((s_ ** 2).mean()) + 1e-9)
def _quiet(t, span=0.25):
    return all(_db(t + k * 0.05) < -56 for k in range(int(span / 0.05)))
NEW = []
for i, (a, b) in enumerate(KEEP):
    e = b - 0.3
    while e < _DUR - 0.3 and not _quiet(e):
        e += 0.05
    e = min(e + 0.18, _DUR - 0.05)
    if i == len(KEEP) - 1:
        e = _DUR - 0.05  # keep the full ending
    st = a + 0.1
    while st > 0.1 and not _quiet(st - 0.25):
        st -= 0.05
    st = max(st - 0.08, NEW[-1][1] if NEW else 0)
    NEW.append((round(st, 2), round(e, 2)))
KEEP = NEW
END_MAP = {round(b, 2): nb for (a, b), (na, nb) in zip(OLD_KEEP, KEEP)}
print('KEEP', KEEP, file=sys.stderr)
src_frames = []
for a, b in KEEP:
    src_frames += list(range(round(a * FPS), round(b * FPS)))
CUTS = [a for a, b in KEEP]

# ---------------- easing ----------------
def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)

def back(x):
    x = min(max(x, 0), 1)
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------- zoom plan: (start, end, z0, z1, mode) ----------------
# mode 'cut' = instant jump to z0 then glide to z1; 'smooth' = ease from previous value
ZOOM = [
    (0.62, 6.0, 1.00, 1.12),     # hook: slow push-in
    (6.0, 7.78, 1.32, 1.36),     # "қазір неге екенін айтамын" punch-in
    (8.12, 12.58, 1.00, 1.08),   # zoom-out: reset, explanation
    (12.58, 17.40, 1.16, 1.20),  # who looks for such flats
    (17.40, 19.42, 1.34, 1.36),  # "сұраныс әрдайым болады" punch
    (20.18, 26.36, 1.00, 1.18),  # 1) asset - slow push
    (27.78, 33.12, 1.24, 1.06),  # 2) zoom out while explaining
    (34.0, 40.94, 1.00, 1.22),   # 3) push in
    (41.66, 53.90, 1.00, 1.00),  # card section (frame effect)
    (53.90, 58.86, 1.12, 1.18),  # personal experience
    (60.08, 66.28, 1.00, 1.22),  # rent pays someone's mortgage - tension push
    (66.28, 68.95, 1.36, 1.38),  # "неге?" punch
    (70.0, 74.66, 1.00, 1.08),   # CTA zoom out
    (74.66, 76.4, 1.26, 1.30),   # "директке жазыңыз" punch
]
WHOOSH = [6.0, 8.12, 17.40, 20.18, 27.78, 34.0, 41.66, 53.90, 60.08, 66.28, 70.0, 74.66]

def zoom_at(t):
    cur = None
    for a, b, z0, z1 in ZOOM:
        if a <= t:
            cur = (a, b, z0, z1)
    if cur is None:
        return 1.0
    a, b, z0, z1 = cur
    return z0 + (z1 - z0) * ease((t - a) / (b - a))

CX, CY = 600, 760  # face anchor

def apply_zoom(img, z):
    if z <= 1.001:
        return img
    # keep anchor point fixed, clamp to frame
    tx = CX - CX * z
    ty = CY - CY * z
    tx = min(0, max(W - W * z, tx))
    ty = min(0, max(H - H * z, ty))
    M = np.float32([[z, 0, tx], [0, z, ty]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

# ---------------- overlay helpers ----------------
def to_np(im):
    return np.array(im)  # RGBA

def blit(frame, ov, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 0.005:
        ov = cv2.resize(ov, (max(1, int(ov.shape[1] * scale)), max(1, int(ov.shape[0] * scale))), interpolation=cv2.INTER_LINEAR)
    h, w = ov.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    x1, y1 = x0 + w, y0 + h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1c <= x0c or y1c <= y0c:
        return
    o = ov[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)].astype(np.float32)
    a = o[..., 3:4] / 255.0 * alpha
    reg = frame[y0c:y1c, x0c:x1c].astype(np.float32)
    frame[y0c:y1c, x0c:x1c] = (reg * (1 - a) + o[..., :3] * a).astype(np.uint8)

def shadowed(im, blur=10, op=150, off=(0, 4)):
    """add soft dark shadow under an RGBA image"""
    pad = blur * 3
    big = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * op // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(a)
    big.paste(sh, (pad + off[0], pad + off[1]), sh)
    big = big.filter(ImageFilter.GaussianBlur(blur))
    big.alpha_composite(im, (pad, pad))
    return big

F_TITLE = font('Oswald', 168, 700)
F_OUT = font('Oswald', 150, 700)
F_HAND = font('Caveat', 74, 500)
F_SUB = font('Montserrat', 46, 700)
F_PILL = font('Montserrat', 40, 600)

def title_img(lines, f=F_TITLE, lead=0.98):
    asc, desc = f.getmetrics()
    lh = int((asc) * lead)
    ws = [f.getbbox(l)[2] for l in lines]
    im = Image.new('RGBA', (max(ws) + 20, lh * len(lines) + desc + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((im.width - ws[i]) / 2, 10 + i * lh), l, font=f, fill=(255, 255, 255, 255))
    return to_np(shadowed(im, 14, 120))

def outline_img(lines, f=F_OUT, stroke=6):
    asc, desc = f.getmetrics()
    lh = int(asc * 0.98)
    ws = [f.getbbox(l, stroke_width=stroke)[2] for l in lines]
    im = Image.new('RGBA', (max(ws) + 30, lh * len(lines) + desc + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((im.width - ws[i]) / 2, 12 + i * lh), l, font=f, fill=(255, 255, 255, 255),
               stroke_width=stroke, stroke_fill=(17, 17, 17, 255))
    return to_np(shadowed(im, 10, 70))

def hand_box(text, w=None):
    f = F_HAND
    bb = f.getbbox(text)
    tw = bb[2] - bb[0]
    bw = w or tw + 160
    im = Image.new('RGBA', (bw, 108), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text(((bw - tw) / 2 - bb[0], 54 - (bb[1] + bb[3]) / 2), text, font=f, fill=(15, 15, 15, 255))
    # small "..." like reference
    for k in range(3):
        d.ellipse((bw - 50 + k * 11, 64, bw - 45 + k * 11, 69), fill=(40, 40, 40, 255))
    return to_np(shadowed(im, 10, 70))

def pill(text, mark):
    f = F_PILL
    bb = f.getbbox(text)
    tw = bb[2] - bb[0]
    pw, ph = tw + 130, 84
    im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 22, fill=(255, 255, 255, 235))
    cx, cy = 42, ph // 2
    if mark == 'x':
        c = (226, 60, 60, 255)
        d.line((cx - 13, cy - 13, cx + 13, cy + 13), fill=c, width=7)
        d.line((cx - 13, cy + 13, cx + 13, cy - 13), fill=c, width=7)
    else:
        c = (40, 170, 90, 255)
        d.line((cx - 15, cy, cx - 4, cy + 12, cx + 16, cy - 13), fill=c, width=7, joint='curve')
    d.text((78 - bb[0], ph / 2 - (bb[1] + bb[3]) / 2), text, font=f, fill=(20, 20, 20, 255))
    if mark == 'x':
        d.line((76, ph / 2 + 2, 78 + tw, ph / 2 + 2), fill=(20, 20, 20, 200), width=4)
    return to_np(shadowed(im, 8, 70))

# ---------------- overlay schedule (source time) ----------------
# (t_in, t_out, image, cx, cy, kind)
OV = []
def add(t0, t1, img, cx, cy, kind='pop'):
    OV.append((t0, t1, img, cx, cy, kind))

T = title_img(['БІР БӨЛМЕЛІ', 'ПӘТЕР'])
add(0.62, 6.0, T, W / 2, 150 + T.shape[0] / 2, 'title')
add(0.9, 6.0, hand_box('неге алдымен осы?'), W / 2, 150 + T.shape[0] + 50, 'slide')
add(2.32, 6.0, pill('көлік', 'x'), 850, 1440, 'pop')
add(3.28, 6.0, pill('той', 'x'), 850, 1540, 'pop')
add(5.26, 6.0, pill('пәтер', 'v'), 850, 1640, 'pop')
add(10.9, 12.58, pill('оңай жалға беріледі', 'v'), 740, 400, 'pop')
add(12.58, 17.40, pill('студент', 'v'), 840, 300, 'pop')
add(13.38, 17.40, pill('жас отбасы', 'v'), 840, 400, 'pop')
add(14.46, 17.40, pill('жалғыз маман', 'v'), 840, 500, 'pop')
add(20.25, 23.20, outline_img(['АКТИВ']), W / 2, 300, 'pop')
add(27.85, 30.05, outline_img(['ИПОТЕКА']), W / 2, 300, 'pop')
add(37.35, 40.94, outline_img(['БАСТАПҚЫ', 'ЖАРНА'], font('Oswald', 130, 700)), W / 2, 330, 'pop')
# card section labels
add(44.94, 53.90, outline_img(['ОТБАСЫ БАНК'], font('Oswald', 130, 700)), W / 2, 250, 'pop')
add(46.5, 53.90, outline_img(['МЕМЛЕКЕТТІК', 'БАҒДАРЛАМА'], font('Oswald', 120, 700)), W / 2, 1650, 'pop')
add(67.34, 68.95, outline_img(['ӨЗ ПӘТЕРІҢІЗГЕ'], font('Oswald', 130, 700)), W / 2, 300, 'pop')
T2 = title_img(['МАҒАН', 'ДИРЕКТКЕ'])
add(74.66, 76.4, T2, W / 2, 150 + T2.shape[0] / 2, 'title')
add(74.9, 76.4, hand_box('жазыңыз'), W / 2, 150 + T2.shape[0] + 50, 'slide')
OV = [(t0, END_MAP.get(round(t1, 2), t1), *rest) for t0, t1, *rest in OV]
POPS = [o[0] for o in OV if o[5] == 'pop']

def draw_overlays(frame, t):
    for t0, t1, img, cx, cy, kind in OV:
        if not (t0 <= t < t1):
            continue
        k = (t - t0) / 0.28
        out = min(1, (t1 - t) / 0.12)
        if kind == 'pop':
            blit(frame, img, cx, cy, 0.5 + 0.5 * back(k), min(1, k * 2) * out)
        elif kind == 'title':
            blit(frame, img, cx, cy + 40 * (1 - ease(k)), 1.08 - 0.08 * ease(k), ease(k) * out)
        elif kind == 'slide':
            kk = ease((t - t0) / 0.35)
            blit(frame, img, cx - 120 * (1 - kk), cy, 1, kk * out)

# ---------------- subtitles (karaoke: spoken = white, rest = grey) ----------------
MAXC = 17
chunks = []
cur = []
def line_split(ws):
    lines, l = [], []
    for w in ws:
        s = ' '.join(x[2] for x in l + [w]).lower()
        if l and len(s) > MAXC:
            lines.append(l); l = [w]
        else:
            l.append(w)
    if l: lines.append(l)
    return lines

for i, w in enumerate(words):
    cur.append(w)
    n = sum(len(x[2]) + 1 for x in cur)
    end_sent = w[2][-1] in '.?!,'
    nxt_gap = words[i + 1][0] - w[1] if i + 1 < len(words) else 9
    cut_between = i + 1 < len(words) and any(w[1] <= c <= words[i + 1][0] + 0.05 for c in CUTS)
    if (n > 30 and end_sent) or n > 38 or (w[2][-1] in '.?!') or nxt_gap > 0.6 or cut_between:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
chunk_lines = [line_split(c) for c in chunks]
SUB_Y = 1130
_subcache = {}
def sub_img(ci, nact):
    key = (ci, nact)
    if key in _subcache: return _subcache[key]
    lines = chunk_lines[ci]
    f = F_SUB
    asc, desc = f.getmetrics()
    lh = asc + 4
    texts = [' '.join(w[2] for w in l).lower() for l in lines]
    wmax = max(f.getbbox(s)[2] for s in texts)
    im = Image.new('RGBA', (wmax + 10, lh * len(lines) + desc + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = 0
    for li, l in enumerate(lines):
        x = 5
        for w in l:
            s = w[2].lower()
            col = (255, 255, 255, 255) if k < nact else (178, 178, 178, 255)
            d.text((x, 5 + li * lh), s, font=f, fill=col)
            x += f.getlength(s + ' ')
            k += 1
    r = to_np(shadowed(shadowed(im, 10, 255, (0, 0)), 4, 200, (0, 2)))
    _subcache[key] = r
    return r

def draw_sub(frame, t, cy=SUB_Y):
    for ci, c in enumerate(chunks):
        a = c[0][0] - 0.05
        b = chunks[ci + 1][0][0] - 0.05 if ci + 1 < len(chunks) else c[-1][1] + 0.5
        b = min(b, c[-1][1] + 0.6)
        if a <= t < b:
            nact = sum(1 for w in c if w[0] <= t + 0.03)
            img = sub_img(ci, max(1, nact))
            k = min(1, (t - a) / 0.15)
            blit(frame, img, W / 2, cy + 12 * (1 - k), 1, k)
            return

# ---------------- card section (rounded frame on wavy background) ----------------
CARD = (41.66, 53.90)
def wavy_bg():
    im = Image.new('RGB', (W, H + 400), (250, 250, 248))
    d = ImageDraw.Draw(im)
    for k in range(-20, 160):
        pts = []
        for x in range(0, W + 20, 12):
            y = k * 16 + 90 * math.sin(x / 210 + k * 0.05) + 50 * math.sin(x / 90 + k * 0.11)
            pts.append((x, y))
        d.line(pts, fill=(150, 150, 150), width=2)
    return np.array(im)
BG = wavy_bg()
CARD_RECT = (90, 420, 990, 1430)  # x0,y0,x1,y1
def rmask(w, h, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for (x, y) in [(r, r), (w - r, r), (r, h - r), (w - r, h - r)]:
        cv2.circle(m, (x, y), r, 255, -1, lineType=cv2.LINE_AA)
    return m

def card_frame(frame, t):
    a, b = CARD
    kin = ease((t - a) / 0.4)
    kout = ease((b - t) / 0.35)
    k = min(kin, kout)
    x0 = int(0 + (CARD_RECT[0]) * k); y0 = int(0 + CARD_RECT[1] * k)
    x1 = int(W + (CARD_RECT[2] - W) * k); y1 = int(H + (CARD_RECT[3] - H) * k)
    cw, ch = x1 - x0, y1 - y0
    # crop source around face keeping card aspect
    sw = W / (1 + 0.0 * k)
    s_h = sw * ch / cw
    sy0 = min(max(0, CY - s_h * 0.42), H - s_h)
    crop = frame[int(sy0):int(sy0 + s_h), 0:W]
    crop = cv2.resize(crop, (cw, ch), interpolation=cv2.INTER_AREA)
    off = int((t - a) * 25) % 400
    out = BG[off:off + H].copy()
    m = rmask(cw, ch, int(70 * k) + 1).astype(np.float32)[..., None] / 255
    out[y0:y1, x0:x1] = (out[y0:y1, x0:x1] * (1 - m) + crop * m).astype(np.uint8)
    return out

# ---------------- render ----------------
# ---------------- B-roll: split screen (animation on top, speaker below) ----------------
PH = 900  # top panel height
SPK_Y0 = 330  # source row shown at the panel edge when fully split
F_SMALL = font('Montserrat', 44, 700)
F_COIN = font('Montserrat', 54, 800)
INK = (26, 26, 26)
GOLD = (232, 170, 60)
BRICK = (190, 92, 62)
GREEN = (47, 168, 102)
RED = (222, 58, 58)
_PBG = None
def panel_bg(t):
    global _PBG
    if _PBG is None:
        _PBG = (BG.astype(np.float32) * 0.45 + 255 * 0.55).astype(np.uint8)
    off = int(t * 20) % 400
    return Image.fromarray(_PBG[off:off + PH].copy())

_lbl = {}
def label(img, text, t, y=120, size=118):
    key = (text, size)
    if key not in _lbl:
        _lbl[key] = outline_img([text], font('Oswald', size, 700), 6)
    a = np.array(img)
    blit_rgb = a  # reuse blit on panel array
    k = min(1, t / 0.28)
    hh = H
    blit_panel(a, _lbl[key], W / 2, y, 0.5 + 0.5 * back(k), min(1, k * 2))
    return Image.fromarray(a)

def blit_panel(arr, ov, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01: return
    if abs(scale - 1) > 0.005:
        ov = cv2.resize(ov, (max(1, int(ov.shape[1] * scale)), max(1, int(ov.shape[0] * scale))))
    h, w = ov.shape[:2]
    Hh, Ww = arr.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    sx, sy = max(0, -x0), max(0, -y0)
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(Ww, x0 + w), min(Hh, y0 + h)
    if x1c <= x0c or y1c <= y0c: return
    o = ov[sy:sy + y1c - y0c, sx:sx + x1c - x0c].astype(np.float32)
    al = o[..., 3:4] / 255 * alpha
    arr[y0c:y1c, x0c:x1c] = (arr[y0c:y1c, x0c:x1c] * (1 - al) + o[..., :3] * al).astype(np.uint8)

def coin(d, cx, cy, r=46):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD, outline=(170, 115, 25), width=5)
    d.ellipse((cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10), outline=(250, 210, 120), width=3)
    d.text((cx, cy + 2), '₸', font=F_COIN, fill=(120, 75, 10), anchor='mm')

def house(d, cx, base, s, fill=INK, win=(250, 220, 140)):
    w = 220 * s; h = 160 * s; rh = 120 * s
    d.polygon([(cx - w / 2 - 20 * s, base - h), (cx, base - h - rh), (cx + w / 2 + 20 * s, base - h)], fill=fill)
    d.rectangle((cx - w / 2, base - h, cx + w / 2, base), fill=fill)
    d.rectangle((cx - 24 * s, base - 85 * s, cx + 24 * s, base), fill=win)
    d.rectangle((cx - w / 2 + 22 * s, base - h + 30 * s, cx - w / 2 + 70 * s, base - h + 75 * s), fill=win)
    d.rectangle((cx + w / 2 - 70 * s, base - h + 30 * s, cx + w / 2 - 22 * s, base - h + 75 * s), fill=win)

_stamp = None
def scene_floor(t):
    global _stamp
    im = panel_bg(t); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 260, 300, 820, 760
    per = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    L = 2 * ((x1 - x0) + (y1 - y0)); p = ease(t / 1.0) * L
    acc = 0
    for (ax, ay), (bx, by) in zip(per, per[1:]):
        seg = abs(bx - ax) + abs(by - ay)
        if p <= acc: break
        f = min(1, (p - acc) / seg)
        d.line((ax, ay, ax + (bx - ax) * f, ay + (by - ay) * f), fill=INK, width=16)
        acc += seg
    k2 = ease((t - 0.7) / 0.5)
    if k2 > 0:
        c = tuple(int(255 - (255 - v) * k2) for v in INK)
        d.line((640, y0, 640, 520), fill=c, width=10)        # bathroom wall
        d.line((640, 520, x1, 520), fill=c, width=10)
        d.arc((x0 - 0, y1 - 160, x0 + 160, y1 + 0), 270, 360, fill=c, width=5)  # door
        d.line((420, y0 - 2, 560, y0 - 2), fill=(120, 170, 220), width=22)  # window
        d.text((450, 560), 'бөлме', font=F_SMALL, fill=c, anchor='mm')
        d.text((730, 410), 'с/у', font=F_SMALL, fill=c, anchor='mm')
    im = label(im, '1 БӨЛМЕ', t)
    a = np.array(im)
    if t > 1.35:
        if _stamp is None:
            s = Image.new('RGBA', (520, 170), (0, 0, 0, 0)); sd = ImageDraw.Draw(s)
            sd.rounded_rectangle((6, 6, 514, 164), 18, outline=RED + (255,), width=12)
            sd.text((260, 88), 'САТЫЛДЫ', font=font('Oswald', 110, 700), fill=RED + (255,), anchor='mm')
            _stamp = np.array(s.rotate(-12, expand=True, resample=Image.BICUBIC))
        k = min(1, (t - 1.35) / 0.18)
        blit_panel(a, _stamp, 560, 560, 1.6 - 0.6 * ease(k), min(1, k * 1.5) * 0.92)
    return a

def scene_demand(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    base = 780; hs = [130, 190, 250, 330, 420, 520]
    for i, h in enumerate(hs):
        k = back((t - 0.1 - i * 0.12) / 0.4)
        if k <= 0: continue
        x = 190 + i * 130
        col = GOLD if i == len(hs) - 1 else INK
        d.rounded_rectangle((x, base - h * k, x + 90, base), 12, fill=col)
    d.line((140, base + 4, 960, base + 4), fill=INK, width=6)
    k = ease((t - 0.6) / 0.8)
    if k > 0:
        pts = [(170, 690), (430, 600), (560, 520), (900, 230)]
        tot = [0];
        for p0, p1 in zip(pts, pts[1:]): tot.append(tot[-1] + math.dist(p0, p1))
        L = tot[-1] * k; last = pts[0]
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            if L <= tot[i]: break
            f = min(1, (L - tot[i]) / (tot[i + 1] - tot[i]))
            last = (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f)
            d.line((p0, last), fill=GREEN, width=14)
        if k > 0.98:
            d.polygon([(915, 210), (850, 225), (900, 275)], fill=GREEN)
    return np.array(label(im, 'СҰРАНЫС', t))

def scene_bricks(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    # coins fall and vanish into the wall
    for i in range(5):
        tt = t - i * 0.18
        if 0 < tt < 0.9:
            y = 200 + 520 * (tt / 0.9) ** 2
            coin(d, 260 + i * 140, int(y), 40)
    bw, bh, gap = 150, 64, 8
    n = 0
    for row in range(6):
        y = 820 - (row + 1) * (bh + gap)
        offs = 0 if row % 2 == 0 else -(bw + gap) / 2
        for col in range(8):
            x = 120 + offs + col * (bw + gap)
            k = back((t - 0.45 - n * 0.045) / 0.25); n += 1
            if k <= 0 or x + bw < 110 or x > 970: continue
            xa, xb = max(110, x), min(970, x + bw)
            yy = y - 40 * (1 - min(1, k))
            d.rectangle((xa, yy, xb, yy + bh), fill=BRICK, outline=(150, 70, 45), width=3)
    return np.array(label(im, 'КІРПІШ ПЕН БЕТОН', t, size=104))

def scene_mortgage(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 140, 470, 940, 580
    fill = 0
    for i in range(3):
        tt = t - 0.3 - i * 0.7
        if 0 < tt < 0.45:
            coin(d, 260 + i * 260, int(260 + 230 * (tt / 0.45) ** 2), 44)
        fill += 0.15 * ease((tt - 0.42) / 0.25)
    d.rounded_rectangle((x0, y0, x1, y1), 30, fill=(235, 232, 226), outline=INK, width=8)
    if fill > 0.005:
        d.rounded_rectangle((x0 + 10, y0 + 10, x0 + 10 + (x1 - x0 - 20) * fill, y1 - 10), 22, fill=GREEN)
    d.text((W / 2, 660), 'жалдау ақысы ипотеканы жабады', font=F_SMALL, fill=INK, anchor='mm')
    return np.array(label(im, 'ИПОТЕКА', t))

def scene_upgrade(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    k1 = back(t / 0.35)
    if k1 > 0: house(d, 260, 760, 0.75 * min(k1, 1.1))
    k = ease((t - 0.4) / 0.4)
    if k > 0:
        d.line((400, 640, 400 + 230 * k, 640), fill=GOLD, width=16)
        if k > 0.95: d.polygon([(660, 640), (610, 605), (610, 675)], fill=GOLD)
    k2 = back((t - 0.8) / 0.4)
    if k2 > 0: house(d, 830, 790, 1.25 * min(k2, 1.1))
    if t > 0.3: d.text((260, 820), 'кіші', font=F_SMALL, fill=INK, anchor='mm')
    if t > 1.0: d.text((830, 840), 'үлкен', font=F_SMALL, fill=INK, anchor='mm')
    return np.array(label(im, 'ҮЛКЕН ПӘТЕРГЕ', t, size=110))

def scene_rent(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    # you (left)
    d.ellipse((150, 420, 270, 540), fill=INK); d.rounded_rectangle((120, 555, 300, 760), 60, fill=INK)
    d.text((210, 810), 'сіз', font=F_SMALL, fill=INK, anchor='mm')
    house(d, 830, 770, 1.0, fill=(90, 90, 90))
    d.text((830, 820), 'біреудің пәтері', font=F_SMALL, fill=INK, anchor='mm')
    for i in range(12):
        tt = (t - 0.3 - i * 0.38)
        if 0 < tt < 1.0:
            f = ease(tt)
            x = 300 + 430 * f; y = 560 - 260 * math.sin(math.pi * f)
            coin(d, int(x), int(y), 36)
    txt = 'ЖАЛДАУ АҚЫСЫ' if t < 3.35 else 'БІРЕУДІҢ ИПОТЕКАСЫ'
    return np.array(label(im, txt, t if t < 3.35 else t - 3.35, size=108))

def scene_calc(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    cx = W / 2; x0, y0, x1, y1 = cx - 210, 230, cx + 210, 860
    k = back(t / 0.35)
    if k <= 0: return np.array(im)
    d.rounded_rectangle((x0, y0, x1, y1), 40, fill=INK)
    d.rounded_rectangle((x0 + 30, y0 + 30, x1 - 30, y0 + 160), 18, fill=(214, 232, 206))
    if t < 2.0:
        num = ''.join(str((int(t * 23) * 7 + j * 3) % 10) for j in range(7))
    else:
        num = 'ПӘТЕР ✓' if False else '✓'
    if num == '✓':
        dd = d
        dd.line((cx - 40, y0 + 95, cx - 10, y0 + 125, cx + 50, y0 + 60), fill=GREEN, width=14, joint='curve')
    else:
        d.text((x1 - 50, y0 + 97), num, font=font('Montserrat', 76, 700), fill=INK, anchor='rm')
    press = int(t * 6) % 16
    for i in range(16):
        r_, c_ = divmod(i, 4)
        bx = x0 + 45 + c_ * 87; by = y0 + 200 + r_ * 100
        col = GOLD if (i == press and t < 2.0) else (70, 70, 70)
        d.rounded_rectangle((bx, by, bx + 70, by + 78), 16, fill=col)
    return np.array(label(im, 'ЕСЕПТЕП БЕРЕМІН', t, size=104))

_bends = {round(b, 2) for a, b in KEEP}
def _end(b):
    return END_MAP.get(round(b, 2), b)
BROLL = [
    (8.20, 10.86, scene_floor),
    (17.40, _end(19.42), scene_demand),
    (23.20, _end(26.36), scene_bricks),
    (30.08, _end(33.12), scene_mortgage),
    (35.05, 37.30, scene_upgrade),
    (60.90, 66.24, scene_rent),
    (70.85, 73.86, scene_calc),
]
WHOOSH += [a for a, b, f in BROLL]

def broll_at(t):
    for a, b, f in BROLL:
        if a <= t < b:
            ends_at_cut = any(abs(b - kb) < 0.02 for ka, kb in KEEP)
            def render(img, t, a=a, b=b, f=f, cut=ends_at_cut):
                kin = ease((t - a) / 0.25)
                kout = 1 if cut else ease((b - t) / 0.25)
                k = min(kin, kout)
                ph = int(PH * k)
                out = np.empty_like(img)
                y0 = int(SPK_Y0 * k)
                out[ph:] = img[y0:y0 + H - ph]
                if ph > 0:
                    pan = f(t - a)
                    out[:ph] = pan[PH - ph:]
                    out[ph - 4:ph + 4] = 255  # thin white divider
                draw_sub(out, t, cy=int(SUB_Y + (1660 - SUB_Y) * k))
                return out
            return render
    return None

def process(img, t):
    if CARD[0] <= t < CARD[1]:
        out = card_frame(img, t)
        draw_overlays(out, t)
        draw_sub(out, t, cy=1330)
        return out
    br = broll_at(t)
    if br is not None:
        return br(img, t)
    z = zoom_at(t)
    out = apply_zoom(img, z)
    draw_overlays(out, t)
    draw_sub(out, t)
    return out

def read_frame_at(t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', SRC, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()

if MODE == 'preview':
    times = [float(x) for x in sys.argv[3].split(',')]
    os.makedirs(OUT, exist_ok=True)
    for t in times:
        im = process(read_frame_at(t), t)
        Image.fromarray(im).save(f'{OUT}/shot_{t:05.1f}.jpg', quality=90)
    print('chunks:', [' | '.join(' '.join(w[2] for w in l) for l in cl) for cl in chunk_lines][:6])
    sys.exit()

# full render
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
vid_tmp = OUT + '.video.mp4'
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', vid_tmp], stdin=subprocess.PIPE)
keep = set(src_frames)
fi = 0
n = W * H * 3
while True:
    b = dec.stdout.read(n)
    if len(b) < n: break
    if fi in keep:
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
        enc.stdin.write(process(img, fi / FPS).tobytes())
    fi += 1
    if fi % 300 == 0: print('frame', fi, flush=True)
enc.stdin.close(); enc.wait()

# ---------------- audio: cuts + cleanup + sfx ----------------
sr = 48000
def sfx_whoosh(dur=0.45):
    n = int(sr * dur); t = np.arange(n) / sr
    noise = np.random.default_rng(1).standard_normal(n)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    # sweeping band via simple one-pole filters
    out = np.zeros(n); y = 0
    for i in range(n):
        a = 0.02 + 0.25 * (i / n)
        y += a * (noise[i] - y); out[i] = y
    out = out - np.convolve(out, np.ones(30) / 30, 'same')
    return out / np.abs(out).max() * env * 0.22
def sfx_pop(dur=0.09):
    t = np.arange(int(sr * dur)) / sr
    f = 900 * np.exp(-t * 18)
    return np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 45) * 0.18

# map source time -> output time
def s2o(ts):
    acc = 0
    for a, b in KEEP:
        if a - 0.02 <= ts <= b: return acc + (ts - a)
        acc += b - a
    return None
total = len(src_frames) / FPS
sfx = np.zeros(int(sr * (total + 1)))
wh_s, pop_s = sfx_whoosh(), sfx_pop()
for ts in WHOOSH:
    o = s2o(ts)
    if o is None: continue
    i = max(0, int((o - 0.22) * sr)); sfx[i:i + len(wh_s)] += wh_s[:len(sfx) - i]
for ts in POPS:
    o = s2o(ts)
    if o is None: continue
    i = int(o * sr); sfx[i:i + len(pop_s)] += pop_s[:len(sfx) - i]
sfx_path = OUT + '.sfx.wav'
import wave
with wave.open(sfx_path, 'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes((np.clip(sfx, -1, 1) * 32767).astype(np.int16).tobytes())

parts, labels = [], []
for i, (a, b) in enumerate(KEEP):
    fa, fb = round(a * FPS) / FPS, round(b * FPS) / FPS
    parts.append(f'[0:a]atrim={fa:.4f}:{fb:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={fb - fa - 0.03:.4f}:d=0.03[a{i}]')
    labels.append(f'[a{i}]')
fc = ';'.join(parts) + ';' + ''.join(labels) + f'concat=n={len(KEEP)}:v=0:a=1,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,aresample={sr}[v];' \
     f'[1:a]aformat=channel_layouts=mono,aresample={sr}[s];[v][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', sfx_path, '-i', vid_tmp, '-filter_complex', fc,
                '-map', '2:v', '-map', '[out]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', str(sr), '-ac', '2', '-shortest', '-movflags', '+faststart', OUT], check=True)
os.remove(vid_tmp); os.remove(sfx_path)
print('done', OUT, total)
