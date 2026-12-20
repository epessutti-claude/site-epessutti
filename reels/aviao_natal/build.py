import subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W,H,FPS,DUR=1080,1920,30,8
SAFE_L,SAFE_R=150,930
OUT='/mnt/user-data/outputs/Reel_Ache_Pippin_e_Caju_Aviao.mp4'
img=Image.open('/home/claude/aviao/src.jpg').convert('RGBA').resize((W,H),Image.LANCZOS)   # imagem inteira, sem corte
d=ImageDraw.Draw(img)
def fit(t,size,maxw):
    while True:
        f=ImageFont.truetype(PB,size)
        if d.textlength(t,font=f)+18<=maxw: return f
        size-=2
MAXW=540; CX=425   # só sobre as tampas dos bagageiros (sem cobrir Papai Noel, árvore e Piu-Piu)
Y0=int(sys.argv[2]) if len(sys.argv)>2 else 70
t1='ACHE O PIPPIN E O CAJU!'; f1=fit(t1,60,MAXW)
d.text((CX,Y0),t1,font=f1,anchor='mt',fill=(255,214,0),stroke_width=8,stroke_fill=(20,22,40))
t2='Em quanto tempo você acha os dois?'; f2=fit(t2,40,MAXW)
y2=Y0+f1.size+6
d.text((CX,y2),t2,font=f2,anchor='mt',fill='white',stroke_width=6,stroke_fill=(20,22,40))
pp=Image.open('/home/claude/onde/png/pippin_danca_00.png'); pp=pp.crop(pp.getbbox())
cj=Image.open('/home/claude/pelo/caju_clean.png'); ih=48
ip=pp.resize((round(pp.width*ih/pp.height),ih),Image.LANCZOS); ic=cj.resize((round(cj.width*ih/cj.height),ih),Image.LANCZOS)
f3=ImageFont.truetype(PB,25); parts=[(ip,'Pippin'),(ic,'Caju')]
bw=int(14+sum(i.width+6+d.textlength(t,font=f3)+14 for i,t in parts)); bh=58
bx=270; by=1152
sh=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([bx+4,by+6,bx+bw+4,by+bh+6],24,fill=(0,0,0,80))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); d=ImageDraw.Draw(img)
d.rounded_rectangle([bx,by,bx+bw,by+bh],24,fill='white',outline=(20,22,40),width=4)
x=bx+14
for i,t in parts:
    img.alpha_composite(i,(int(x),by+(bh-ih)//2)); x+=i.width+6
    d.text((x,by+bh/2),t,font=f3,anchor='lm',fill=(20,22,40)); x+=d.textlength(t,font=f3)+14
print('titulo',Y0,'até',y2+f2.size,'selo',bx,by,bx+bw,by+bh)
img=img.convert('RGB'); img.save('frame.png')
if len(sys.argv)>1 and sys.argv[1]=='v':
    subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate',str(FPS),'-i','frame.png','-t',str(DUR),'-c:v','libx264','-preset','veryfast','-crf','16','-tune','stillimage','-pix_fmt','yuv420p','-an','-movflags','+faststart',OUT],check=True); print('video ok')
