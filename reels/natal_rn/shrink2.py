import numpy as np, cv2, sys
from PIL import Image
S=float(sys.argv[1]) if len(sys.argv)>1 else 0.8
A=np.asarray(Image.open('/home/claude/natal/src.jpg').convert('RGB')).copy(); Hh,Ww=A.shape[:2]
yy,xx=np.mgrid[0:Hh,0:Ww]
poly=np.array([(1126,1771),(1131,1764),(1137,1759),(1143,1762),(1148,1767),(1160,1769),(1172,1771),(1180,1767),(1189,1770),(1190,1779),
 (1185,1790),(1182,1805),(1180,1818),(1176,1828),(1169,1831),(1177,1835),(1179,1846),(1171,1853),(1164,1856),(1161,1870),(1159,1885),(1156,1897),
 (1151,1897),(1149,1890),(1147,1875),(1145,1860),(1141,1848),(1134,1836),(1126,1827),(1122,1818),(1121,1800),(1120,1790),(1122,1777)],np.int32)
P=np.zeros((Hh,Ww),np.uint8); cv2.fillPoly(P,[poly],1)
Pd=cv2.dilate(P,np.ones((7,7),np.uint8))
grow=((xx>1150)|(yy<1790))          # cresce só para cima/direita (não come o homem)
M=np.where(grow,Pd,P).astype(np.uint8)
hsv=cv2.cvtColor(A,cv2.COLOR_RGB2HSV).astype(int)
box=(xx>=1104)&(xx<=1128)&(yy>=1762)&(yy<=1835)
fur=box&(hsv[...,0]>=8)&(hsv[...,0]<=22)&(hsv[...,1]>120)&(hsv[...,2]>170)
fur=cv2.dilate(fur.astype(np.uint8),np.ones((3,3),np.uint8))>0
M[fur&box]=1
# ---------- placa limpa ----------
E=[((1208,1797),(28,26)),((1206,1846),(38,22)),((1208,1896),(51,25))]
ins=[((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1 for (cx,cy),(rx,ry) in E]
snow_any=ins[0]|ins[1]|ins[2]
sand=np.array([249,230,180],np.float32); snowc=np.median(A[1838:1846,1215:1232].reshape(-1,3),0).astype(np.float32)
rng=np.random.default_rng(1)
# gradiente da areia: ajusta um plano às cores de areia em volta do recorte
ring=(cv2.dilate(M,np.ones((25,25),np.uint8))>0)&(M==0)
Af=A.astype(np.float32)
issand=ring&(np.abs(Af-sand).sum(2)<45)
ys_,xs_=np.where(issand)
X=np.c_[xs_,ys_,np.ones(len(xs_))]
coef=[np.linalg.lstsq(X,Af[ys_,xs_,c],rcond=None)[0] for c in range(3)]
def sandat(y,x): return np.array([coef[c][0]*x+coef[c][1]*y+coef[c][2] for c in range(3)],np.float32)
clean=A.astype(np.float32).copy()
for y,x in zip(*np.where(M>0)):
    if snow_any[y,x]:
        src=None
        for dx in (26,32,20,38):
            xs=x+dx
            if xs<Ww and snow_any[y,xs] and not M[y,xs]:
                c=A[y,xs].astype(np.float32)
                if c.sum()>560 and abs(c[0]-c[2])<95: src=c; break   # só miolo claro do boneco (sem botões)
        clean[y,x]=src if src is not None else snowc+rng.normal(0,2)
    else:
        clean[y,x]=sandat(y,x)+rng.normal(0,2)
# contorno externo do boneco, só dentro da área refeita
lines=np.zeros((Hh,Ww),np.uint8)
for k,((cx,cy),(rx,ry)) in enumerate(E):
    if k==0: cv2.ellipse(lines,(cx,cy),(rx,ry),0,140,232,1,2,cv2.LINE_AA)
    else: cv2.ellipse(lines,(cx,cy),(rx,ry),0,0,360,1,3)
inner=np.zeros((Hh,Ww),bool)
for (cx,cy),(rx,ry) in E: inner|=((xx-cx)/(rx-1.5))**2+((yy-cy)/(ry-1.5))**2<=1
sel=(M>0)&(lines>0)&~(inner&(yy>1823))
clean[sel]=np.array([70,52,40])
clean=clean.clip(0,255).astype(np.uint8)
Image.fromarray(clean).save('clean_plate.png'); np.save('P.npy',P)
# ---------- Caju reduzido, ancorado embaixo à direita ----------
ys,xs=np.where(P); bx0,bx1,by0,by1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
rgba=np.dstack([A,P*255])[by0:by1,bx0:bx1].copy()
cj=Image.fromarray(rgba); nw,nh=round(cj.width*S),round(cj.height*S); cj=cj.resize((nw,nh),Image.LANCZOS)
ax,ay=1179,by1
px=round(ax-(ax-bx0)*S); py=ay-nh
base=Image.fromarray(clean).convert('RGBA'); lay=Image.new('RGBA',base.size,(0,0,0,0)); lay.alpha_composite(cj,(px,py))
L=np.asarray(lay).copy()
for y in range(by0,by1):           # homem na frente
    xr=np.where(P[y])[0]
    if len(xr): L[y,:xr.min()]=0
base.alpha_composite(Image.fromarray(L))
# contorno do homem: devolve os pixels escuros originais encostados na borda esquerda do recorte
R=np.asarray(base.convert('RGB')).copy()
Vv=hsv[...,2]
for y in range(1826,1898):
    xr=np.where(P[y])[0]
    if not len(xr): continue
    x0=xr.min()
    for x in range(x0-1,x0+5):
        if Vv[y,x]<110 and L[y,x,3]<128: R[y,x]=A[y,x]
base=Image.fromarray(R).convert('RGBA')
res=np.asarray(base.convert('RGB'))
Image.fromarray(res).save('caju_menor.png')
Image.fromarray(res).crop((1095,1750,1215,1910)).resize((600,800),Image.LANCZOS).save('zr2.png')
Image.fromarray(A).crop((1095,1750,1215,1910)).resize((600,800),Image.LANCZOS).save('zo2.png')
s=Image.new('RGB',(1210,800),'white'); s.paste(Image.open('zo2.png'),(0,0)); s.paste(Image.open('zr2.png'),(610,0)); s.save('cmp2.png')
