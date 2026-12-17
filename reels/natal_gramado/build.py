import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W,H,FPS,DUR=1080,1920,30,8
OUT='/mnt/user-data/outputs/Reel_Ache_Pippin_e_Caju_Gramado.mp4'
img=Image.open('src.jpg').convert('RGBA').resize((W,H),Image.LANCZOS)
d=ImageDraw.Draw(img)
def fit(t,size,maxw):
    while True:
        f=ImageFont.truetype(PB,size)
        if d.textlength(t,font=f)+20<=maxw: return f
        size-=2
# título no céu limpo, acima do trenó
t1='ACHE O PIPPIN E O CAJU!'; f1=fit(t1,92,950)
d.text((W/2,48),t1,font=f1,anchor='mt',fill=(255,214,0),stroke_width=10,stroke_fill=(20,22,40))
# pergunta à esquerda do trenó
f2=ImageFont.truetype(PB,46)
for i,t in enumerate(['Em quanto tempo','você acha os dois?']):
    d.text((40,158+i*56),t,font=f2,anchor='lt',fill='white',stroke_width=8,stroke_fill=(20,22,40))
# selo com os dois, à direita, abaixo do trenó
pp=Image.open('/home/claude/onde/png/pippin_danca_00.png'); pp=pp.crop(pp.getbbox())
cj=Image.open('/home/claude/pelo/caju_clean.png')
ih=92
ip=pp.resize((round(pp.width*ih/pp.height),ih),Image.LANCZOS); ic=cj.resize((round(cj.width*ih/cj.height),ih),Image.LANCZOS)
f3=ImageFont.truetype(PB,40); parts=[(ip,'Pippin'),(ic,'Caju')]
bw=int(24+sum(i.width+12+d.textlength(t,font=f3)+28 for i,t in parts)); bh=118
bx=1080-44-bw; by=272
sh=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([bx+4,by+6,bx+bw+4,by+bh+6],34,fill=(0,0,0,90))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); d=ImageDraw.Draw(img)
d.rounded_rectangle([bx,by,bx+bw,by+bh],34,fill='white',outline=(20,22,40),width=5)
x=bx+24
for i,t in parts:
    img.alpha_composite(i,(int(x),by+(bh-ih)//2)); x+=i.width+12
    d.text((x,by+bh/2),t,font=f3,anchor='lm',fill=(20,22,40)); x+=d.textlength(t,font=f3)+28
print('badge',bx,by,bx+bw,by+bh, 'title', f1.size)
img=img.convert('RGB'); img.save('frame.png')
subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate',str(FPS),'-i','frame.png','-t',str(DUR),'-c:v','libx264','-preset','veryfast','-crf','16','-tune','stillimage','-pix_fmt','yuv420p','-an','-movflags','+faststart',OUT],check=True)
print('ok')
