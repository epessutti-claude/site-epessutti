import subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W,H,FPS,DUR=1080,1920,30,8
SAFE_L,SAFE_R=150,930          # zona segura: laterais cortadas na tela cheia
BAND=300
OUT='/mnt/user-data/outputs/Reel_Ache_Pippin_e_Caju_Natal_RN.mp4'
scene=Image.open('src.jpg').convert('RGB').resize((W,H),Image.LANCZOS)
# faixa de céu no topo (continua o azul do topo da imagem); a cena desce BAND px
top=np.array([103,199,250],np.float32); light=np.array([150,214,252],np.float32)
g=np.linspace(0,1,BAND)[:,None,None]
band=(light*(1-g)+top*g)*np.ones((BAND,W,3),np.float32)
canvas=np.zeros((H,W,3),np.uint8); canvas[:BAND]=band.astype(np.uint8)
canvas[BAND:]=np.asarray(scene)[:H-BAND]
# suaviza a emenda (12 px)
for i in range(12):
    t=(i+1)/13; y=BAND+i
    canvas[y]=(canvas[y].astype(np.float32)*t+top*(1-t)).astype(np.uint8)
img=Image.fromarray(canvas).convert('RGBA'); d=ImageDraw.Draw(img)
def fit(t,size,maxw):
    while True:
        f=ImageFont.truetype(PB,size)
        if d.textlength(t,font=f)+2*9<=maxw: return f
        size-=2
MAXW=SAFE_R-SAFE_L
t1='ACHE O PIPPIN E O CAJU!'; f1=fit(t1,80,MAXW)
d.text((W/2,82),t1,font=f1,anchor='mt',fill=(255,214,0),stroke_width=9,stroke_fill=(20,22,40))
t2='Em quanto tempo você acha os dois?'; f2=fit(t2,46,MAXW)
y2=82+f1.size+12
d.text((W/2,y2),t2,font=f2,anchor='mt',fill='white',stroke_width=7,stroke_fill=(20,22,40))
# selo centralizado
pp=Image.open('/home/claude/onde/png/pippin_danca_00.png'); pp=pp.crop(pp.getbbox())
cj=Image.open('/home/claude/pelo/caju_clean.png'); ih=74
ip=pp.resize((round(pp.width*ih/pp.height),ih),Image.LANCZOS); ic=cj.resize((round(cj.width*ih/cj.height),ih),Image.LANCZOS)
f3=ImageFont.truetype(PB,36); parts=[(ip,'Pippin'),(ic,'Caju')]
bw=int(22+sum(i.width+10+d.textlength(t,font=f3)+24 for i,t in parts)); bh=96
bx=SAFE_L+16; by=BAND-48   # selo sobre o topo do balão (cobre o corte da imagem original)
sh=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([bx+4,by+6,bx+bw+4,by+bh+6],30,fill=(0,0,0,80))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); d=ImageDraw.Draw(img)
d.rounded_rectangle([bx,by,bx+bw,by+bh],30,fill='white',outline=(20,22,40),width=5)
x=bx+22
for i,t in parts:
    img.alpha_composite(i,(int(x),by+(bh-ih)//2)); x+=i.width+10
    d.text((x,by+bh/2),t,font=f3,anchor='lm',fill=(20,22,40)); x+=d.textlength(t,font=f3)+24
print('t1',f1.size,d.textlength(t1,font=f1),'t2',f2.size,d.textlength(t2,font=f2),'badge',bx,by,bx+bw,by+bh)
img=img.convert('RGB'); img.save('frame.png')
subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate',str(FPS),'-i','frame.png','-t',str(DUR),'-c:v','libx264','-preset','veryfast','-crf','16','-tune','stillimage','-pix_fmt','yuv420p','-an','-movflags','+faststart',OUT],check=True)
print('ok')
