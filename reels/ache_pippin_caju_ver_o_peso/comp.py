import numpy as np, cv2
from PIL import Image, ImageEnhance, ImageFilter
src=Image.open('src.jpg').convert('RGB'); A=np.asarray(src); base=src.convert('RGBA')
Hh,Ww=A.shape[:2]; yy,xx=np.mgrid[0:Hh,0:Ww]
def watercolor(sp):
    rgb=sp.convert('RGB'); a=sp.getchannel('A')
    rgb=ImageEnhance.Color(rgb).enhance(0.74); rgb=ImageEnhance.Brightness(rgb).enhance(1.03)
    rgb=rgb.filter(ImageFilter.GaussianBlur(0.45))
    arr=np.asarray(rgb).astype(np.float32)
    arr*=np.array([0.985,0.965,0.925],np.float32)   # tom de papel aquarelado
    arr+=np.random.default_rng(3).normal(0,4,arr.shape[:2])[...,None]   # granulação do papel
    arr=np.clip(arr,0,255).astype(np.uint8)
    out=Image.fromarray(arr).convert('RGBA'); out.putalpha(a); return out
def place(sp,H,cx,top,occ):
    s=H/sp.height; im=sp.resize((max(1,round(sp.width*s)),H),Image.LANCZOS); im=watercolor(im)
    lay=Image.new('RGBA',base.size,(0,0,0,0)); x0=round(cx-im.width/2); lay.alpha_composite(im,(x0,top))
    a=np.asarray(lay).copy(); a[occ]=0
    return Image.fromarray(a),(x0,top,im.width,H)
# ---------------- Pippin no meio do público ----------------
pp=Image.open('/home/claude/onde/png/pippin_danca_15.png'); pp=pp.crop(pp.getbbox())
grey=np.zeros((Hh,Ww),np.uint8)
hsv=cv2.cvtColor(A,cv2.COLOR_RGB2HSV)
reg=(xx>=1340)&(xx<=1382)&(yy>=1686)&(yy<=1735)
hair=reg&(hsv[...,1]<60)&(hsv[...,2]>70)&(hsv[...,2]<200)
hair=hair|(reg&(hsv[...,2]<70))     # contorno escuro do cabelo
grey=hair.astype(np.uint8)
grey=cv2.morphologyEx(grey,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
# tudo abaixo do topo do cabelo (corpo dela) também fica na frente
for x in range(1340,1383):
    ys=np.where(grey[:,x])[0]
    if len(ys): grey[ys.min():1760,x]=1
blue=np.zeros((Hh,Ww),np.uint8)
cv2.fillPoly(blue,[np.array([(1330,1630),(1356,1630),(1359,1650),(1361,1658),(1361,1664),(1356,1666),(1359,1669),(1361,1675),(1362,1682),(1364,1689),(1366,1700),(1366,1760),(1330,1760)],np.int32)],1)
laugh=np.zeros((Hh,Ww),np.uint8)
cv2.fillPoly(laugh,[np.array([(1400,1666),(1392,1667),(1387,1668),(1385,1669),(1384,1672),(1384,1677),(1384,1685),(1386,1694),(1387,1700),(1384,1705),(1381,1710),(1379,1720),(1379,1760),(1460,1760),(1460,1666)],np.int32)],1)
occP=(blue>0)|(laugh>0)|(grey>0)
lay,bP=place(pp,52,1377,1640,occP); base.alpha_composite(lay); print('pippin',bP)
# ---------------- Caju atrás da barraca ----------------
cj=Image.open('/home/claude/pelo/caju_clean.png')
occC=(yy>=1492)|((xx>=1048)&(xx<=1053))|((xx>=1078)&(xx<=1083))
lay,bC=place(cj,34,1064,1468,occC); base.alpha_composite(lay); print('caju',bC)
out=base.convert('RGB'); out.save('cand.png'); out.save('/mnt/user-data/outputs/Ache_Pippin_Caju_Ver_o_Peso.png')
a=out.crop((1300,1590,1449,1760)).resize((447,510),Image.LANCZOS); b=out.crop((990,1420,1140,1560)).resize((450,420),Image.LANCZOS)
s=Image.new('RGB',(910,510),'white'); s.paste(a,(0,0)); s.paste(b,(460,0)); s.save('zz.png')
