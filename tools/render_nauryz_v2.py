import json, subprocess, sys, math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
SRC = f'{D}/v4/src.mp4'
VF = "fps=30,delogo=x=58:y=38:w=122:h=40,curves=master='0/0.07 0.25/0.45 0.55/0.78 1/1',colorbalance=gs=-0.05:gm=-0.08:rm=0.04:bm=0.02:gh=-0.04:bh=0.02,eq=saturation=0.88:contrast=0.94,scale=1080:1920:flags=lanczos"
W, H, FPS = 1080, 1920, 30
MODE = sys.argv[1] if len(sys.argv) > 1 else 'preview'
OUT = sys.argv[2] if len(sys.argv) > 2 else f'{D}/out.mp4'

def font(name, size, var=None):
    f = ImageFont.truetype(f'{D}/fonts/{name}.ttf', size)
    if var:
        f.set_variation_by_axes([var])
    return f

# ---------------- transcript (whisper timings, corrected Kazakh spelling) ----------------
wh = json.load(open(f'{D}/v4/words.json'))
corr = """Достар, 2027 + жылдың наурыз айында «Наурыз» ипотекалық бағдарламасы басталады.
Егер сіз баспаналы_болуды жоспарлап жүрсеңіз, бұл ақпаратты міндетті түрде тыңдаңыз.
Бірінші, Отбасы банкте кемі 2 миллион теңге жинағыңыз болуы керек.
Екінші, соңғы 5 жылдың ішінде өзіңіздің және отбасы мүшелеріңіздің атында үй болмауы керек.
Үшінші, соңғы 6 айда ресми табысыңыз болуы керек.
Бұл жерде пайыздық мөлшерлеме әлеуметтік осал топтарға 7 пайыздан басталады,
қалған қатысушыларға + 9 пайыздан басталады.
Несие сомасы Шымкент қаласында 30 миллион теңгеден басталады,
Ал қалған өңірлерде, Алматы, Астана қалаларында 36 миллион теңгеден басталады.
Бірақ бір маңызды нәрсе бар. Бағдарламаға қатысушылар + балдық жүйе арқылы іріктеледі.
Сондықтан депозиттегі жинақ пен сыйақысы маңызды.
Егер сіз «Наурыз» бағдарламасына қатысуды жоспарлап жүрсеңіз, алдын ала дайындалып алыңыз.
Сұрақтарыңыз болса, маған жазыңыз, бірге баспаналы болайық.""".split()
assert len(corr) == len(wh), (len(corr), len(wh))
words = []
for (a, b, _), t in zip(wh, corr):
    if t == '+':
        words[-1][1] = b
    else:
        words.append([a, b, t.replace('_', ' ')])
SIL = [(4.55, 5.35), (21.3, 22.1), (33.25, 34.15), (52.35, 53.6)]
for w in words:
    for sa, sb in SIL:
        if sa - 0.05 <= w[0] < sb:
            w[0] = sb + 0.02
            w[1] = max(w[1], w[0] + 0.3)
    w[0] += 0.08
for i in range(len(words) - 1):
    words[i][1] = min(words[i][1], max(words[i][0] + 0.1, words[i + 1][0]))
# ---------------- cuts (source seconds) ----------------
KEEP = []
_p = 0.0
for sa, sb in SIL:
    KEEP.append((_p, sa)); _p = sb
KEEP.append((_p, 62.2))
KEEP[0] = (0.02, KEEP[0][1])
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
    st = max(st - 0.28, NEW[-1][1] if NEW else 0)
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
    (0.0, 4.6, 1.15, 1.24),
    (5.2, 9.8, 1.18, 1.26),
    (9.8, 14.4, 1.15, 1.20),
    (14.4, 21.4, 1.20, 1.28),
    (21.6, 26.0, 1.15, 1.22),
    (26.0, 33.3, 1.15, 1.15),
    (33.3, 42.2, 1.15, 1.15),
    (42.2, 44.2, 1.36, 1.40),   # Бірақ бір маңызды нәрсе бар - punch
    (44.2, 48.5, 1.18, 1.25),
    (48.5, 52.4, 1.28, 1.34),
    (52.4, 63.0, 1.15, 1.15),
]
WHOOSH = [42.2]

def zoom_at(t):
    cur = None
    for a, b, z0, z1 in ZOOM:
        if a <= t:
            cur = (a, b, z0, z1)
    if cur is None:
        return 1.0
    a, b, z0, z1 = cur
    return z0 + (z1 - z0) * ease((t - a) / (b - a))

CX, CY = 545, 700  # face anchor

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
F_HAND = font('Caveat', 58, 500)
F_SUB = font('Montserrat', 40, 700)
F_RU = font('Montserrat', 31, 600)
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
    im = Image.new('RGBA', (bw, 86), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text(((bw - tw) / 2 - bb[0], 43 - (bb[1] + bb[3]) / 2), text, font=f, fill=(15, 15, 15, 255))
    # small "..." like reference
    for k in range(3):
        d.ellipse((bw - 50 + k * 11, 52, bw - 45 + k * 11, 57), fill=(40, 40, 40, 255))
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

T = title_img(['НАУРЫЗ ИПОТЕКАСЫ'], font('Oswald', 96, 700))
add(0.05, 2.2, T, W / 2, 110 + T.shape[0] / 2, 'title')
add(0.3, 2.2, hand_box('2027 жыл, наурыз'), W / 2, 110 + T.shape[0] + 40, 'slide')
add(42.3, 44.2, outline_img(['МАҢЫЗДЫ!'], font('Oswald', 100, 700), 5), W / 2, 260, 'pop')
add(49.3, 52.4, pill('депозиттегі жинақ', 'v'), W / 2, 260, 'pop')
add(50.8, 52.4, pill('сыйақы', 'v'), W / 2, 360, 'pop')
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
MAXC = 18
CH = [(0,4,"Друзья, в марте 2027 года"),(5,8,"стартует ипотечная программа «Наурыз»"),
(9,13,"Если вы планируете обзавестись жильём,"),(14,18,"обязательно послушайте это"),
(19,22,"Первое: в Отбасы банке"),(23,28,"нужно накопить минимум 2 млн тенге"),
(29,33,"Второе: за последние 5 лет"),(34,37,"у вас и членов вашей семьи"),(38,41,"не должно быть жилья"),
(42,45,"Третье: за последние 6 месяцев"),(46,49,"нужен официальный доход"),
(50,53,"Процентная ставка"),(54,59,"для социально уязвимых групп — от 7%"),(60,64,"для остальных участников — от 9%"),
(65,68,"Сумма займа в Шымкенте"),(69,72,"— от 30 млн тенге,"),(73,78,"а в Алматы и Астане"),(79,82,"— от 36 млн тенге"),
(83,87,"Но есть один важный момент:"),(88,93,"участников отбирают по балльной системе"),
(94,99,"Поэтому важны накопления на депозите и вознаграждение"),
(100,106,"Если планируете участвовать в «Наурыз»,"),(107,110,"подготовьтесь заранее"),
(111,114,"Есть вопросы — пишите мне,"),(115,117,"давайте вместе обретём своё жильё")]
assert len(words) == 118, len(words)
chunks = [words[a:b + 1] for a, b, _ in CH]
RU = [ru for a, b, ru in CH]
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
def ru_split(s, n=28):
    out, cur = [], ''
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur: out.append(cur)
    return out
chunk_lines = [line_split(c) for c in chunks]
SUB_Y = 1130
_subcache = {}
def sub_img(ci, nact, box=False):
    key = (ci, nact, box)
    if key in _subcache: return _subcache[key]
    lines = chunk_lines[ci]
    f = F_SUB
    asc, desc = f.getmetrics()
    lh = asc + 2
    rl = []  # Russian subtitles removed at user's request
    ra, rd = F_RU.getmetrics(); rlh = ra + 4
    texts = [' '.join(w[2] for w in l).lower() for l in lines]
    wmax = max([f.getbbox(s)[2] for s in texts] + [F_RU.getbbox(s)[2] for s in rl])
    hh = lh * len(lines) + desc + 10 + (14 + rlh * len(rl) if rl else 0)
    im = Image.new('RGBA', (wmax + 10, hh), (0, 0, 0, 0))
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
    y0 = 5 + lh * len(lines) + 14
    for j, s in enumerate(rl):
        d.text((5, y0 + j * rlh), s, font=F_RU, fill=(255, 226, 120, 255))
    if box:
        bg_ = Image.new('RGBA', (im.width + 60, im.height + 40), (0, 0, 0, 0))
        ImageDraw.Draw(bg_).rounded_rectangle((0, 0, bg_.width - 1, bg_.height - 1), 28, fill=(20, 20, 20, 175))
        bg_.alpha_composite(im, (30, 20))
        r = to_np(bg_)
    else:
        r = to_np(shadowed(shadowed(im, 10, 255, (0, 0)), 4, 200, (0, 2)))
    _subcache[key] = r
    return r

def draw_sub(frame, t, cy=SUB_Y, box=False):
    for ci, c in enumerate(chunks):
        a = c[0][0] - 0.05
        b = chunks[ci + 1][0][0] - 0.05 if ci + 1 < len(chunks) else c[-1][1] + 0.8
        b = min(b, c[-1][1] + 0.6)
        if a <= t < b:
            nact = sum(1 for w in c if w[0] <= t + 0.03)
            img = sub_img(ci, max(1, nact), box)
            k = min(1, (t - a) / 0.15)
            blit(frame, img, W / 2, cy + 12 * (1 - k), 1, k)
            return

# ---------------- card section (rounded frame on wavy background) ----------------
CARD = (999, 999)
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
SPK_Y0 = 250  # source row shown at the panel edge when fully split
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

F_BIG = font('Oswald', 170, 700)
F_MID = font('Montserrat', 52, 800)

def numtext(d, xy, text, f, fill=INK):
    d.text(xy, text, font=f, fill=fill, anchor='mm')

def scene_savings(t):  # 1) Отбасы банкте кемі 2 млн теңге жинақ
    im = panel_bg(t); d = ImageDraw.Draw(im)
    for i in range(6):
        tt = t - 0.2 - i * 0.22
        if 0 < tt < 0.5:
            coin(d, 300 + (i % 3) * 240, int(230 + 260 * (tt / 0.5) ** 2), 42)
    k = ease((t - 0.2) / 1.8)
    val = int(round(2_000_000 * k / 10000) * 10000)
    s = f'{val:,}'.replace(',', ' ') + ' ₸'
    d.rounded_rectangle((150, 520, 930, 700), 36, fill=(255, 255, 255), outline=INK, width=6)
    numtext(d, (540, 612), s, font('Montserrat', 96, 800), GREEN if k > 0.99 else INK)
    numtext(d, (540, 770), 'Отбасы банкте кемі', F_SMALL)
    return np.array(label(im, '1. ЖИНАҚ', t))

def scene_nohouse(t):  # 2) соңғы 5 жылда үй болмауы керек
    im = panel_bg(t); d = ImageDraw.Draw(im)
    k = back(t / 0.4)
    if k > 0:
        house(d, 360, 760, 1.15 * min(k, 1.1), fill=(70, 70, 70))
    k2 = ease((t - 0.7) / 0.35)
    if k2 > 0:
        d.line((210, 420, 210 + 300 * k2, 420 + 340 * k2), fill=RED, width=22)
        if k2 > 0.5:
            k3 = ease((t - 0.9) / 0.35)
            d.line((510, 420, 510 - 300 * k3, 420 + 340 * k3), fill=RED, width=22)
    k4 = back((t - 1.2) / 0.4)
    if k4 > 0:
        d.rounded_rectangle((640, 430, 960, 700), 30, fill=INK)
        numtext(d, (800, 540), '5', font('Oswald', 170, 700), (255, 255, 255))
        numtext(d, (800, 650), 'жыл', F_MID, (255, 255, 255))
    numtext(d, (540, 830), 'сізде де, отбасыңызда да', F_SMALL)
    return np.array(label(im, '2. ҮЙ БОЛМАУЫ КЕРЕК', t, size=100))

def scene_income(t):  # 3) соңғы 6 айда ресми табыс
    im = panel_bg(t); d = ImageDraw.Draw(im)
    for i in range(6):
        x = 120 + i * 145; y = 430
        k = back((t - 0.15 - i * 0.22) / 0.3)
        if k <= 0: continue
        d.rounded_rectangle((x, y, x + 120, y + 150), 18, fill=(255, 255, 255), outline=INK, width=5)
        d.rectangle((x, y, x + 120, y + 36), fill=INK)
        numtext(d, (x + 60, y + 18), f'{i + 1}', font('Montserrat', 26, 800), (255, 255, 255))
        if t - 0.35 - i * 0.22 > 0:
            d.line((x + 30, y + 95, x + 52, y + 118, x + 92, y + 66), fill=GREEN, width=10, joint='curve')
    numtext(d, (540, 700), 'соңғы 6 ай', F_MID)
    numtext(d, (540, 790), 'ресми табыс', F_SMALL)
    return np.array(label(im, '3. РЕСМИ ТАБЫС', t))

def scene_rates(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    for i, (pct, line1, line2, col, t0) in enumerate([('7%', 'әлеуметтік', 'осал топтар', GREEN, 0.15),
                                                      ('9%', 'қалған', 'қатысушылар', INK, 2.9)]):
        k = back((t - t0) / 0.4)
        if k <= 0: continue
        cx = 300 + i * 480
        s = min(k, 1.08)
        w, h = 400 * s, 440 * s
        d.rounded_rectangle((cx - w / 2, 600 - h / 2, cx + w / 2, 600 + h / 2), 40, fill=col)
        if k > 0.6:
            numtext(d, (cx, 530), pct, font('Oswald', 190, 700), (255, 255, 255))
            numtext(d, (cx, 690), line1, F_SMALL, (255, 255, 255))
            numtext(d, (cx, 745), line2, F_SMALL, (255, 255, 255))
    return np.array(label(im, 'ПАЙЫЗДЫҚ МӨЛШЕРЛЕМЕ', t, size=80))

def scene_amounts(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    rows = [('Шымкент', '30 млн ₸', 0.6), ('Алматы, Астана', '36 млн ₸', 3.3)]
    for i, (city, amt, t0) in enumerate(rows):
        k = ease((t - t0) / 0.4)
        if k <= 0: continue
        y = 360 + i * 250
        x0 = 110 - 300 * (1 - k)
        d.rounded_rectangle((x0, y, x0 + 860, y + 200), 36, fill=(255, 255, 255), outline=INK, width=6)
        # pin icon
        d.ellipse((x0 + 40, y + 50, x0 + 110, y + 120), fill=RED)
        d.polygon([(x0 + 48, y + 100), (x0 + 102, y + 100), (x0 + 75, y + 160)], fill=RED)
        d.ellipse((x0 + 62, y + 72, x0 + 88, y + 98), fill=(255, 255, 255))
        d.text((x0 + 140, y + 100), city, font=F_SMALL, fill=INK, anchor='lm')
        d.text((x0 + 830, y + 100), amt, font=font('Oswald', 76, 700), fill=GREEN, anchor='rm')
    return np.array(label(im, 'НЕСИЕ СОМАСЫ', t))

def scene_points(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    items = [('депозиттегі жинақ', 0.85, GOLD), ('сыйақы', 0.7, GREEN)]
    for i, (name, v, col) in enumerate(items):
        y = 420 + i * 190
        d.text((140, y), name, font=F_SMALL, fill=INK, anchor='lm')
        k = ease((t - 0.2 - i * 0.3) / 0.9)
        d.rounded_rectangle((140, y + 35, 940, y + 85), 25, fill=(232, 229, 223))
        if k > 0.01:
            d.rounded_rectangle((140, y + 35, 140 + 800 * v * k, y + 85), 25, fill=col)
    if t > 1.4:
        numtext(d, (540, 820), 'көп балл = бірінші кезек', F_SMALL)
    return np.array(label(im, 'БАЛДЫҚ ЖҮЙЕ', t))


_photo_cache = {}
def photo_scene(fn, title, sub, z0=1.0):
    def f(t):
        if fn not in _photo_cache:
            im = Image.open(f'{D}/photos/{fn}').convert('RGB')
            s = max(W * 1.35 / im.width, H * 1.0 / im.height)
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            _photo_cache[fn] = np.array(im)
        src = _photo_cache[fn]
        z = z0 + 0.10 * min(1, t / 5)
        hh, ww = src.shape[:2]
        cw, ch = W / z * (hh / H) * (W / ww) * (ww / W), H / z
        cw = min(ww, int(W * hh / H / z)); ch = min(hh, int(hh / z))
        x0 = int((ww - cw) * (0.5 + 0.15 * min(1, t / 5))); y0 = (hh - ch) // 2
        out = cv2.resize(src[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_AREA)
        g = np.linspace(0, 1, H)[:, None, None]
        dark = np.clip((g - 0.55) / 0.45, 0, 1) * 0.65 + np.clip((0.22 - g) / 0.22, 0, 1) * 0.45
        out = (out * (1 - dark)).astype(np.uint8)
        key = ('ph', title, sub)
        if key not in _lbl:
            _lbl[key] = (outline_img([title], font('Oswald', 110, 700), 5), title_img([sub], font('Oswald', 84, 700)))
        a1, a2 = _lbl[key]
        k = min(1, t / 0.3)
        blit(out, a1, W / 2, 230, 0.6 + 0.4 * back(k), min(1, k * 2))
        k2 = min(1, max(0, t - 0.3) / 0.3)
        blit(out, a2, W / 2, 360, 0.6 + 0.4 * back(k2), min(1, k2 * 2))
        return out
    return f

def scene_cta(t):
    im = panel_bg(t); d = ImageDraw.Draw(im)
    k = back(t / 0.4)
    if k > 0:
        s = min(k, 1.1)
        cx, cy = 540, 430
        d.rounded_rectangle((cx - 150 * s, cy - 150 * s, cx + 150 * s, cy + 150 * s), 70 * s, fill=INK)
        d.polygon([(cx - 80 * s, cy - 10 * s), (cx + 90 * s, cy - 80 * s), (cx + 30 * s, cy + 90 * s), (cx + 5 * s, cy + 20 * s)], fill=(255, 255, 255))
    if t > 0.5:
        numtext(d, (540, 690), 'Сұрақтарыңыз болса,', F_MID)
        numtext(d, (540, 770), 'директке жазыңыз', F_MID, GREEN)
    return np.array(label(im, 'МАҒАН ЖАЗЫҢЫЗ', t, size=100))

_bends = {round(b, 2) for a, b in KEEP}
def _end(b):
    return END_MAP.get(round(b, 2), b)
BROLL = [
    (9.85, 14.40, scene_savings, 'split'),
    (14.40, 21.40, scene_nohouse, 'split'),
    (21.70, 26.00, scene_income, 'split'),
    (26.00, _end(33.25), scene_rates, 'full'),
    (34.30, 37.30, photo_scene('Shymkent.jpg', 'ШЫМКЕНТ', '30 млн ₸'), 'full'),
    (37.30, 39.30, photo_scene('Almaty.jpg', 'АЛМАТЫ', '36 млн ₸'), 'full'),
    (39.30, 42.25, photo_scene('Astana.jpg', 'АСТАНА', '36 млн ₸'), 'full'),
    (53.30, 58.30, photo_scene('Astana.jpg', '«НАУРЫЗ»', 'алдын ала дайындалыңыз', 1.25), 'full'),
    (58.30, 70.0, scene_cta, 'full'),
]
WHOOSH += [x[0] for x in BROLL]

def to_full(pan, t):
    out = BG[int(t * 20) % 400:int(t * 20) % 400 + H].copy()
    out = (out.astype(np.float32) * 0.45 + 255 * 0.55).astype(np.uint8)
    out[260:260 + PH] = pan
    return out

def broll_at(t):
    for a, b, f, mode in BROLL:
        if a <= t < b:
            ends_at_cut = any(abs(b - kb) < 0.02 for ka, kb in KEEP) or b >= 62
            def render(img, t, a=a, b=b, f=f, cut=ends_at_cut, mode=mode):
                follows = any(abs(x[1] - a) < 0.02 and x[3] == 'full' for x in BROLL)
                kin = 1 if (mode == 'full' and follows) else ease((t - a) / 0.25)
                nxt = any(abs(x[0] - b) < 0.02 for x in BROLL)
                kout = 1 if (cut or nxt) else ease((b - t) / 0.25)
                k = min(kin, kout)
                if mode == 'full':
                    pan = f(t - a)
                    if pan.shape[0] != H:
                        pan = to_full(pan, t)
                    out = (img.astype(np.float32) * (1 - k) + pan.astype(np.float32) * k).astype(np.uint8)
                    draw_sub(out, t, cy=1560, box=True)
                    return out
                ph = int(PH * k)
                out = np.empty_like(img)
                y0 = int(SPK_Y0 * k)
                out[ph:] = img[y0:y0 + H - ph]
                if ph > 0:
                    pan = f(t - a)
                    out[:ph] = pan[PH - ph:]
                    out[ph - 4:ph + 4] = 255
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
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', SRC, '-frames:v', '1', '-vf', VF, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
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
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', VF, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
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
