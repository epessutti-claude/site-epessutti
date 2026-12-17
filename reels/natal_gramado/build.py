import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W,H,FPS,DUR=1080,1920,30,8
OUT='/mnt/user-data/outputs/Reel_Pippin_Caju_Natal_Gramado.mp4'
img=Image.open('src.jpg').convert('RGBA').resize((W,H),Image.LANCZOS)
d=ImageDraw.Draw(img)
def fit(t,size,maxw):
    while True:
        f=ImageFont.truetype(PB,size)
        if d.textlength(t,font=f)+20<=maxw: return f
        size-=2
# Título no céu limpo, acima do trenó do Papai Noel
t1='NATAL EM GRAMADO!'; f1=fit(t1,84,900)
d.text((W/2,52),t1,font=f1,anchor='mt',fill=(255,214,0),stroke_width=10,stroke_fill=(20,22,40))
# Pergunta à direita, abaixo do trenó (sobre o céu/nuvens)
f2=ImageFont.truetype(PB,44)
for i,t in enumerate(['O que mais você','encontrou aqui?']):
    d.text((800,262+i*54),t,font=f2,anchor='mt',fill='white',stroke_width=7,stroke_fill=(20,22,40))
img=img.convert('RGB'); img.save('frame.png')
subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate',str(FPS),'-i','frame.png','-t',str(DUR),'-c:v','libx264','-preset','veryfast','-crf','16','-tune','stillimage','-pix_fmt','yuv420p','-an','-movflags','+faststart',OUT],check=True)
print('ok', d.textlength('O que mais você',font=f2))
