import numpy as np, subprocess, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W, H, FPS, DUR = 1080, 1920, 30, 8
OUT = '/mnt/user-data/outputs/Reel_Onde_Esta_o_Pippin_Copacabana.mp4'

# cena: imagem limpa + Pippin oficial cobrindo o pinguim genérico
bg = Image.open('clean.png').convert('RGBA')
sp = Image.open('png/pippin_danca_00.png'); sp = sp.crop(sp.getbbox())
h = 66; s = h/sp.height; p = sp.resize((round(sp.width*s), h), Image.LANCZOS)
bg.alpha_composite(p, (round(185 - p.width/2), 1312 - h))
bg.convert('RGB').save('cena_com_pippin.png')
img = bg.resize((W, H), Image.LANCZOS)

d = ImageDraw.Draw(img)
def fit(text, size, maxw):
    while True:
        f = ImageFont.truetype(PB, size)
        if d.textlength(text, font=f) + 2*10 <= maxw: return f
        size -= 2

t1 = 'ONDE ESTÁ O PIPPIN?'
f1 = fit(t1, 96, 950)
d.text((W/2, 150), t1, font=f1, anchor='mt', fill=(255, 214, 0), stroke_width=10, stroke_fill=(20, 22, 40))
t2 = 'Em quanto tempo você acha?'
f2 = fit(t2, 60, 900)
d.text((W/2, 150 + f1.size + 22), t2, font=f2, anchor='mt', fill='white', stroke_width=8, stroke_fill=(20, 22, 40))

# selo "Este é o Pippin" (o público ainda não conhece o personagem)
y0 = 150 + f1.size + 22 + f2.size + 30
badge_h = 128
icon = sp.resize((round(sp.width*(108/sp.height)), 108), Image.LANCZOS)
f3 = ImageFont.truetype(PB, 44)
label = 'Este é o Pippin'
tw = d.textlength(label, font=f3)
bw = int(icon.width + tw + 3*24)
bx = (W - bw)//2
sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
sd.rounded_rectangle([bx+4, y0+6, bx+bw+4, y0+badge_h+6], 34, fill=(0, 0, 0, 90))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
d = ImageDraw.Draw(img)
d.rounded_rectangle([bx, y0, bx+bw, y0+badge_h], 34, fill=(255, 255, 255), outline=(20, 22, 40), width=5)
img.alpha_composite(icon, (bx+24, y0 + (badge_h-icon.height)//2))
d.text((bx + 24 + icon.width + 24, y0 + badge_h/2), label, font=f3, anchor='lm', fill=(20, 22, 40))
img = img.convert('RGB'); img.save('frame.png')

# áudio: tique-taque de relógio (1 por segundo, alternando timbre) — loop perfeito em 8 s
sr = 44100; n = sr*DUR; a = np.zeros(n)
for k in range(DUR*2):
    t0 = int(k*0.5*sr); L = int(0.06*sr); tt = np.arange(L)/sr
    f0 = 2400 if k % 2 == 0 else 1800
    click = np.sin(2*np.pi*f0*tt)*np.exp(-tt*90) + 0.4*np.sin(2*np.pi*f0*1.5*tt)*np.exp(-tt*140)
    a[t0:t0+L] += click*(0.32 if k % 2 == 0 else 0.24)
a = np.clip(a, -1, 1)
with wave.open('tick.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a*32767).astype(np.int16).tobytes())

subprocess.run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-framerate', str(FPS), '-i', 'frame.png', '-i', 'tick.wav',
                '-t', str(DUR), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-tune', 'stillimage', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '128k', '-ar', '44100', '-ac', '2', '-movflags', '+faststart', OUT], check=True)
print('ok')
