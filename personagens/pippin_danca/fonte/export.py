import numpy as np, subprocess, os, zipfile
from PIL import Image
from dance2 import frame
FPS=30; N=30          # 1 ciclo = 1 s = 2 tempos a 120 BPM
fr=[frame(i/FPS) for i in range(N)]
bb=None
for f in fr:
    b=f.getchannel('A').getbbox(); bb=b if bb is None else (min(bb[0],b[0]),min(bb[1],b[1]),max(bb[2],b[2]),max(bb[3],b[3]))
m=20; bb=(max(0,bb[0]-m),max(0,bb[1]-m),bb[2]+m,bb[3]+m)
fr=[f.crop(bb) for f in fr]; W,H=fr[0].size; W-=W%2; H-=H%2; fr=[f.crop((0,0,W,H)) for f in fr]
print('size',W,H)
os.makedirs('png',exist_ok=True)
for i,f in enumerate(fr): f.save(f'png/pippin_danca_{i:02d}.png')
O='/mnt/user-data/outputs/Pippin_Danca'; os.makedirs(O,exist_ok=True)
with zipfile.ZipFile(f'{O}/Pippin_Danca_PNGs_transparente.zip','w') as z:
    for i in range(N): z.write(f'png/pippin_danca_{i:02d}.png',f'pippin_danca_{i:02d}.png')
# webm com transparência (8 ciclos = 8 s)
subprocess.run(['ffmpeg','-y','-v','error','-stream_loop','7','-framerate',str(FPS),'-i','png/pippin_danca_%02d.png',
  '-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','2M','-auto-alt-ref','0',f'{O}/Pippin_Danca_transparente.webm'],check=True)
# mov ProRes 4444 com transparência (para CapCut/Premiere)
subprocess.run(['ffmpeg','-y','-v','error','-stream_loop','7','-framerate',str(FPS),'-i','png/pippin_danca_%02d.png',
  '-c:v','prores_ks','-profile:v','4444','-pix_fmt','yuva444p10le',f'{O}/Pippin_Danca_transparente.mov'],check=True)
# fundo verde (chroma key) 1080x1080, 15 s
g=[]
for f in fr:
    c=Image.new('RGBA',(1080,1080),(0,255,0,255)); s=900/H; ff=f.resize((int(W*s),900),Image.LANCZOS)
    c.alpha_composite(ff,((1080-ff.width)//2,90)); g.append(c.convert('RGB'))
os.makedirs('green',exist_ok=True)
for i,c in enumerate(g): c.save(f'green/g_{i:02d}.png')
subprocess.run(['ffmpeg','-y','-v','error','-stream_loop','14','-framerate',str(FPS),'-i','green/g_%02d.png',
  '-c:v','libx264','-crf','16','-pix_fmt','yuv420p',f'{O}/Pippin_Danca_fundo_verde.mp4'],check=True)
# GIF transparente (1 ciclo, loop infinito, 400 px de altura)
s=400/H; gi=[f.resize((int(W*s),400),Image.LANCZOS) for f in fr]
pal=[]
for f in gi:
    a=f.getchannel('A'); p=f.convert('RGB').quantize(255,method=Image.MEDIANCUT)
    p.paste(255,mask=a.point(lambda v:255 if v<128 else 0)); p.info['transparency']=255; pal.append(p)
pal[0].save(f'{O}/Pippin_Danca.gif',save_all=True,append_images=pal[1:],duration=33,loop=0,transparency=255,disposal=2)
