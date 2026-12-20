import subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
W,H,FPS,DUR=1080,1920,30,8
OUT='/mnt/user-data/outputs/Reel_Ache_Pippin_e_Caju_Aviao.mp4'
PIU=(135,180,228,305)          # Piu-Piu: não pode ser coberto
img=Image.open('/home/claude/aviao/src.jpg').convert('RGBA').resize((W,H),Image.LANCZOS)
d=ImageDraw.Draw(img)
CX=430
def fit(t,size,maxw):
    while True:
        f=ImageFont.truetype(PB,size)
        if d.textlength(t,font=f)+22<=maxw: return f
        size-=2
boxes=[]
y=48
f=fit('ACHE O PIPPIN',110,560)
for t in ['ACHE O PIPPIN','E O CAJU!']:
    d.text((CX,y),t,font=f,anchor='mt',fill=(255,214,0),stroke_width=11,stroke_fill=(20,22,40))
    w=d.textlength(t,font=f); boxes.append((CX-w/2-11,y,CX+w/2+11,y+f.size+11)); y+=f.size+4
# selo vertical (Pippin em cima, Caju embaixo) sobre as malas, logo abaixo do Piu-Piu
pp=Image.open('/home/claude/onde/png/pippin_danca_00.png'); pp=pp.crop(pp.getbbox())
cj=Image.open('/home/claude/pelo/caju_clean.png'); ih=58
ip=pp.resize((round(pp.width*ih/pp.height),ih),Image.LANCZOS); ic=cj.resize((round(cj.width*ih/cj.height),ih),Image.LANCZOS)
f3=ImageFont.truetype(PB,30); parts=[(ip,'Pippin'),(ic,'Caju')]
bw=int(18+max(i.width for i,_ in parts)+10+max(d.textlength(t,font=f3) for _,t in parts)+22); bh=2*ih+30
bx=154; by=310
sh=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([bx+4,by+6,bx+bw+4,by+bh+6],30,fill=(0,0,0,80))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); d=ImageDraw.Draw(img)
d.rounded_rectangle([bx,by,bx+bw,by+bh],30,fill='white',outline=(20,22,40),width=5)
yy=by+12
for i,t in parts:
    img.alpha_composite(i,(bx+18+(max(p.width for p,_ in parts)-i.width)//2,yy))
    d.text((bx+18+max(p.width for p,_ in parts)+10,yy+ih/2),t,font=f3,anchor='lm',fill=(20,22,40)); yy+=ih+6
boxes.append((bx,by,bx+bw,by+bh))
hit=[b for b in boxes if not (b[2]<PIU[0] or b[0]>PIU[2] or b[3]<PIU[1] or b[1]>PIU[3])]
print('caixas',[tuple(int(v) for v in b) for b in boxes]); print('COBRE PIU-PIU' if hit else 'Piu-Piu livre', 'faixa x', int(min(b[0] for b in boxes)), int(max(b[2] for b in boxes)))
img=img.convert('RGB'); img.save('frame.png')
if len(sys.argv)>1 and sys.argv[1]=='v':
    subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-framerate',str(FPS),'-i','frame.png','-t',str(DUR),'-c:v','libx264','-preset','veryfast','-crf','16','-tune','stillimage','-pix_fmt','yuv420p','-an','-movflags','+faststart',OUT],check=True); print('video ok')
