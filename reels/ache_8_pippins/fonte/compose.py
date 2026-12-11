import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
K = 1080/756  # escala do cenário Gemini (756x1344) para 1080x1920
D = '/home/claude/danca/png/'
bg = Image.open('/home/claude/pippins8/bg_raw.jpg').convert('RGB').resize((1080, 1920), Image.LANCZOS)
bg = bg.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
BG = np.asarray(bg).copy()

def sprite(idx):
    im = Image.open(f'{D}pippin_danca_{idx:02d}.png')
    return im.crop(im.getbbox())
SA, SB = sprite(0), sprite(15)

# Pippins escondidos: (pose, centro x, pés y, altura) em coordenadas 756 ; oclusor opcional
HID = [
    dict(n='geladeira', sp=SA, x=446, y=831, h=34, occ='cooler'),
    dict(n='jangada',   sp=SB, x=507, y=886, h=30, occ='boat'),
    dict(n='mar',       sp=SA, x=720, y=668, h=30, occ='water'),
    dict(n='telhado',   sp=SB, x=150, y=712, h=26, occ=None),
    dict(n='vila',      sp=SA, x=268, y=470, h=21, occ=None),
    dict(n='toalha',    sp=SB, x=253, y=930, h=32, occ=None),
    dict(n='pier',      sp=SA, x=62, y=990, h=30, occ=None),
]
DANCER = dict(x=385, y=1105, h=210)

def occ_mask(kind):
    """máscara (1080x1920, bool) dos pixels do cenário que ficam NA FRENTE do Pippin"""
    m = np.zeros((1920, 1080), np.uint8)
    P = lambda pts: np.array([[int(x*K), int(y*K)] for x, y in pts], np.int32)
    hsv = cv2.cvtColor(BG, cv2.COLOR_RGB2HSV)
    if kind == 'cooler':
        cv2.fillPoly(m, [P([(416, 834), (437, 827), (462, 831), (463, 864), (440, 870), (416, 860)])], 1)
        box = np.zeros_like(m); cv2.rectangle(box, (int(412*K), int(810*K)), (int(468*K), int(835*K)), 1, -1)
        grey = (hsv[..., 1] < 60) & (hsv[..., 2] < 225)  # alça cinza do isopor
        m |= (box.astype(bool) & grey).astype(np.uint8)
    elif kind == 'boat':
        cv2.fillPoly(m, [P([(440, 896), (480, 889), (520, 884), (560, 876), (560, 925), (440, 925)])], 1)
    elif kind == 'water':
        xs = np.arange(int(695*K), int(745*K))
        for x in xs:
            yy = int((660 + 1.6*np.sin(x/6.0))*K)
            m[yy:int(700*K), x] = 1
    elif kind == 'rock':
        box = np.zeros_like(m); cv2.rectangle(box, (int(680*K), int(1080*K)), (int(725*K), int(1120*K)), 1, -1)
        rock = (hsv[..., 1] < 55) & (hsv[..., 2] < 200)
        m |= (box.astype(bool) & rock).astype(np.uint8)
    return m.astype(bool)

_SP = {}
def dsprite(i, h):
    """quadro i da dança, escalado para a altura h (coord. 756) medida na pose base; retorna (img, pés_y)"""
    k = (i, h)
    if k not in _SP:
        sp = Image.open(f'{D}pippin_danca_{i:02d}.png')
        s = h*K / SA.height
        im = sp.resize((max(1, round(sp.width*s)), max(1, round(sp.height*s))), Image.LANCZOS)
        foot = Image.open(f'{D}pippin_danca_00.png').getbbox()[3]*s
        _SP[k] = (im, foot)
    return _SP[k]

_OCC = {}
def put(base, i, p):
    im, foot = dsprite(i, p['h'])
    x0, y0 = round(p['x']*K - im.width/2), round(p['y']*K - foot)
    a = np.asarray(im).copy()
    if p.get('occ'):
        if p['occ'] not in _OCC: _OCC[p['occ']] = occ_mask(p['occ'])
        m = _OCC[p['occ']][y0:y0+a.shape[0], x0:x0+a.shape[1]]
        a[m] = 0
    base.alpha_composite(Image.fromarray(a), (x0, y0))
    if p.get('occ') == 'water':  # ondinhas em volta do corpo na linha d'água
        ov = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        cx, wy = p['x']*K, 660*K
        d.arc([cx-30, wy-7, cx+30, wy+9], 0, 180, fill=(230, 252, 248, 230), width=3)
        d.arc([cx-46, wy-6, cx+46, wy+16], 10, 170, fill=(230, 252, 248, 140), width=2)
        base.alpha_composite(ov)

def title_layer():
    t = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
    return title(t)

def title(img):
    d = ImageDraw.Draw(img)
    from PIL import ImageFont
    f = '/home/claude/pippin_natal/Fredoka.ttf'
    lines = ['SE SUA VISÃO FOR BOA,', 'VOCÊ ACHA 8 PIPPINS']
    y = 150
    for i, t in enumerate(lines):
        size = 84
        while True:
            ft = ImageFont.truetype(f, size); ft.set_variation_by_name('Bold')
            w = d.textlength(t, font=ft) + 18
            if w <= 950: break
            size -= 2
        d.text((540, y), t, font=ft, anchor='mt', fill=(255, 214, 0) if i == 1 else (255, 255, 255),
               stroke_width=9, stroke_fill=(20, 22, 40))
        y += size + 18
    return img

BASE = None; TITLE = None; SHADOW = None
def frame(t):
    global BASE, TITLE, SHADOW
    if BASE is None:
        BASE = Image.fromarray(BG).convert('RGBA'); TITLE = title_layer()
        SHADOW = Image.new('RGBA', BASE.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(SHADOW)
        cx, fy = DANCER['x']*K, DANCER['y']*K
        sd.ellipse([cx-110, fy-22, cx+110, fy+16], fill=(90, 60, 20, 90)); SHADOW = SHADOW.filter(ImageFilter.GaussianBlur(8))
    i = int(round(t*30)) % 30
    img = BASE.copy()
    for p in HID: put(img, i, p)
    img.alpha_composite(SHADOW)
    put(img, i, DANCER)
    img.alpha_composite(TITLE)
    return img.convert('RGB')

if __name__ == '__main__':
    f = frame(0); f.save('f0.png'); g = frame(0.5); g.save('f15.png'); frame(7/30).save('f7.png'); frame(22/30).save('f22.png')
    for p in HID:
        x, y = int(p['x']*K), int(p['y']*K)
        for nm, im in (('a', f), ('b', g)):
            im.crop((x-90, y-110, x+90, y+40)).resize((360, 300), Image.LANCZOS).save(f"z_{p['n']}_{nm}.png")
