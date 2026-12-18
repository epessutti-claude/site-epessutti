import numpy as np, cv2, sys
from PIL import Image
H=int(sys.argv[1]); cx=int(sys.argv[2]); feet=int(sys.argv[3])
A=np.asarray(Image.open('/home/claude/natal/src.jpg').convert('RGB'))
clean=Image.open('clean_plate.png').convert('RGBA'); P=np.load('P.npy')
Hh,Ww=P.shape; yy,xx=np.mgrid[0:Hh,0:Ww]
# devolve o contorno do homem (como no passo anterior)
R=np.asarray(clean.convert('RGB')).copy(); V=cv2.cvtColor(A,cv2.COLOR_RGB2HSV)[...,2]
for y in range(1826,1889):
    xr=np.where(P[y])[0]
    if len(xr):
        x0=xr.min()
        for x in range(x0-1,x0+5):
            if V[y,x]<110: R[y,x]=A[y,x]
cv2.ellipse(R,(1208,1797),(28,26),0,128,236,(62,46,38),2,cv2.LINE_AA)
base=Image.fromarray(R).convert('RGBA')
cj=Image.open('/home/claude/pelo/caju_clean.png'); s=H/cj.height; im=cj.resize((round(cj.width*s),H),Image.LANCZOS)
lay=Image.new('RGBA',base.size,(0,0,0,0)); lay.alpha_composite(im,(round(cx-im.width/2),feet-H)); L=np.asarray(lay).copy()
# oclusor = só o homem: borda direita real dele em cada linha
hsvA=cv2.cvtColor(A,cv2.COLOR_RGB2HSV).astype(int)
occ=np.zeros((Hh,Ww),bool)
for y in range(1760,1900):
    xr=np.where(P[y])[0]
    if not len(xr): continue
    edge=xr.min()
    if y<1826:   # na altura da cabeça o contorno do homem fica à esquerda do Caju antigo
        row=cv2.cvtColor(R[y:y+1],cv2.COLOR_RGB2HSV)[0].astype(int)[1095:edge+2]
        dark=np.where(row[:,2]<100)[0]
        # último pixel escuro do contorno do homem antes da área do Caju
        edge=1095+dark.max() if len(dark) else edge-6
    occ[y,:edge+1]=True
# contorno escuro do homem também na frente
L[occ]=0
base.alpha_composite(Image.fromarray(L))
out=base.convert('RGB'); out.save('caju_oficial.png')
out.crop((1040,1720,1270,1940)).resize((460,440),Image.LANCZOS).save('zof.png')
out.resize((1080,1920),Image.LANCZOS).crop((760,1250,980,1450)).resize((440,400),Image.LANCZOS).save('zofd.png')
s2=Image.new('RGB',(910,440),'white'); s2.paste(Image.open('zof.png'),(0,0)); s2.paste(Image.open('zofd.png'),(470,20)); s2.save('cmp_of.png')
