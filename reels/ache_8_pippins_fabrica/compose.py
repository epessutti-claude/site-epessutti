import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
K = 1080/756
D = '/home/claude/onde/png/'
BG = np.asarray(Image.open('/home/claude/fab/bg_raw.jpg').convert('RGB').resize((1080, 1920), Image.LANCZOS)).copy()
Hh, Ww = BG.shape[:2]
yy, xx = np.mgrid[0:Hh, 0:Ww]
SA = Image.open(f'{D}pippin_danca_00.png'); SA = SA.crop(SA.getbbox())
FOOT0 = Image.open(f'{D}pippin_danca_00.png').getbbox()

def poly(pts):
    m = np.zeros((Hh, Ww), np.uint8)
    cv2.fillPoly(m, [np.array([[round(x*K), round(y*K)] for x, y in pts], np.int32)], 1)
    return m.astype(bool)

OCC = {
    'janela': (yy >= round(397*K)) | (xx < round(403*K)) | (xx > round(429*K)),
    'vagao': poly([(474,1003),(517,1009),(522,1003),(523,1036),(476,1034)]),
    'saco':  poly([(369,629),(383,633),(398,628),(406,640),(409,666),(366,666),(367,645)]),
    'presente': poly([(552,788),(566,780),(586,786),(587,822),(575,826),(552,818)]),
}
HID = [
    dict(n='janela',   x=416, y=404, h=24, occ='janela', glass=True),
    dict(n='vagao',    x=496, y=1019, h=26, occ='vagao'),
    dict(n='saco',     x=386, y=643, h=24, occ='saco'),
    dict(n='presente', x=569, y=801, h=26, occ='presente'),
    dict(n='esteira',  x=290, y=869, h=22, occ=None),
    dict(n='lareira',  x=604, y=587, h=20, occ=None),
    dict(n='estante',  x=224, y=288, h=17, occ=None),
]
DANCER = dict(n='grande', x=505, y=803, h=140, occ=None)

_SP = {}
def dsprite(i, h):
    k = (i, h)
    if k not in _SP:
        sp = Image.open(f'{D}pippin_danca_{i:02d}.png')
        s = h*K / SA.height
        im = sp.resize((max(1, round(sp.width*s)), max(1, round(sp.height*s))), Image.LANCZOS)
        _SP[k] = (im, FOOT0[3]*s)
    return _SP[k]

def put(base, i, p):
    im, foot = dsprite(i, p['h'])
    x0, y0 = round(p['x']*K - im.width/2), round(p['y']*K - foot)
    lay = Image.new('RGBA', base.size, (0, 0, 0, 0)); lay.alpha_composite(im, (x0, y0))
    a = np.asarray(lay).copy()
    if p.get('occ'): a[OCC[p['occ']]] = 0
    if p.get('glass'):   # atrás do vidro: um pouco esbranquiçado
        rgb = a[..., :3].astype(np.float32); a[..., :3] = (rgb*0.8 + 255*0.2).astype(np.uint8)
    base.alpha_composite(Image.fromarray(a))

def title_layer():
    t = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    f = '/home/claude/fab/Fredoka.ttf'
    lines = ['SE SUA VISÃO FOR BOA,', 'VOCÊ ACHA 8 PIPPINS']
    y = 104
    for i, s in enumerate(lines):
        size = 76
        while True:
            ft = ImageFont.truetype(f, size); ft.set_variation_by_name('Bold')
            if d.textlength(s, font=ft) + 2*9 <= 760: break
            size -= 2
        d.text((540, y), s, font=ft, anchor='mt', fill=(255, 214, 0) if i == 1 else (255, 255, 255),
               stroke_width=9, stroke_fill=(20, 22, 40))
        y += size + 16
    return t

BASE = TITLE = SHADOW = None
def frame(t):
    global BASE, TITLE, SHADOW
    if BASE is None:
        BASE = Image.fromarray(BG).convert('RGBA'); TITLE = title_layer()
        SHADOW = Image.new('RGBA', BASE.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(SHADOW)
        cx, fy = DANCER['x']*K, DANCER['y']*K
        sd.ellipse([cx-85, fy-16, cx+85, fy+12], fill=(70, 40, 15, 80)); SHADOW = SHADOW.filter(ImageFilter.GaussianBlur(7))
    i = int(round(t*30)) % 30
    img = BASE.copy()
    for p in HID: put(img, i, p)
    img.alpha_composite(SHADOW)
    put(img, i, DANCER)
    img.alpha_composite(TITLE)
    return img.convert('RGB')

if __name__ == '__main__':
    f = frame(0); f.save('f0.png'); g = frame(0.5); g.save('f15.png')
    tiles = []
    for p in HID + [DANCER]:
        x, y = int(p['x']*K), int(p['y']*K); r = 70 if p is not DANCER else 150
        for im in (f, g):
            tiles.append(im.crop((x-r, y-int(r*1.4), x+r, y+int(r*0.4))).resize((240, 216), Image.LANCZOS))
    s = Image.new('RGB', (240*4, 216*4), 'white')
    for k, t in enumerate(tiles): s.paste(t, ((k % 4)*240, (k//4)*216))
    s.save('zsheet.png')
    f.resize((540, 960)).save('prev.png')
