import numpy as np, cv2, math
from PIL import Image
def clean(arr):
    h=cv2.cvtColor(arr[...,:3],cv2.COLOR_RGB2HSV)
    tan=(h[...,0]>=13)&(h[...,0]<=28)&(h[...,1]>15)&(h[...,1]<110)&(h[...,2]>130)
    tan[:, :455]=False; tan[:760,:]=False; arr[tan,3]=0
    arr[arr[...,3]<70,3]=0
    m=(arr[...,3]>0).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(m,8)
    keep=(lab==1+np.argmax(st[1:,cv2.CC_STAT_AREA])).astype(np.uint8)
    ff=keep.copy(); mk=np.zeros((ff.shape[0]+2,ff.shape[1]+2),np.uint8); cv2.floodFill(ff,mk,(0,0),2)
    keep=(ff!=2).astype(np.uint8)                       # preenche buracos internos
    arr[keep==0,3]=0
    # borda externa: o contorno do personagem é sempre preto -> pinta os 3 px de fora de contorno escuro
    inner=cv2.erode(keep,np.ones((7,7),np.uint8))
    ring=(keep==1)&(inner==0)
    arr[ring,:3]=np.minimum(arr[ring,:3],np.array([22,24,34],np.uint8))
    arr[...,3]=np.where(keep==1,np.maximum(arr[...,3],np.where(inner==1,255,arr[...,3])),0).astype(np.uint8)
    ring2=(keep==1)&(cv2.erode(keep,np.ones((11,11),np.uint8))==0)
    hh=cv2.cvtColor(arr[...,:3],cv2.COLOR_RGB2HSV)
    lt=ring2&(hh[...,2]>140)&(hh[...,1]<90)&~((hh[...,0]>=18)&(hh[...,0]<=45))
    arr[lt,:3]=[22,24,34]
    near=cv2.dilate((arr[...,3]<128).astype(np.uint8),np.ones((9,9),np.uint8)).astype(bool)
    hh=cv2.cvtColor(arr[...,:3],cv2.COLOR_RGB2HSV)
    lt2=near&(arr[...,3]>0)&(hh[...,2]>110)&(hh[...,1]<120)&~((hh[...,0]>=18)&(hh[...,0]<=45))&~((hh[...,0]<=17)&(hh[...,1]>=120))
    arr[lt2,:3]=[22,24,34]
    hh=cv2.cvtColor(arr[...,:3],cv2.COLOR_RGB2HSV); V=hh[...,2].astype(np.float32)
    meanV=cv2.blur(V,(11,11))
    speck=(hh[...,2]>110)&(hh[...,1]<90)&(meanV<95); speck[:820,:]=False
    arr[speck,:3]=[22,24,34]
    a=cv2.GaussianBlur((keep*255).astype(np.uint8),(3,3),0); arr[...,3]=np.minimum(arr[...,3],a)
    return Image.fromarray(arr)
A=clean(np.array(Image.open('pippin.png')))          # asa direita levantada (oficial)
Bp=clean(np.array(Image.open('poseB_reg.png')))      # asa esquerda levantada
CW,CH=760,820; OX,OY=-30,330
FOOT=(340-OX,990-OY)
def frame(t,beat=0.5):
    n=int(t/beat); k=(t/beat)%1.0
    pose=A if n%2==0 else Bp
    # cada tempo: abaixa rápido (squash) e sobe com pulinho
    if k<0.18: sq=1-0.06*math.sin(math.pi*k/0.18); dy=0
    else: u=(k-0.18)/0.82; sq=1+0.02*math.sin(math.pi*u); dy=-18*math.sin(math.pi*u)
    tilt=3.0 if n%2==0 else -3.0
    layer=Image.new('RGBA',(CW,CH),(0,0,0,0)); layer.alpha_composite(pose,(-OX,-OY))
    w,h=layer.size; nw,nh=int(w/math.sqrt(sq)),int(h*sq)
    layer=layer.resize((nw,nh),Image.BICUBIC)
    tmp=Image.new('RGBA',(CW,CH),(0,0,0,0)); tmp.alpha_composite(layer,(int(FOOT[0]-FOOT[0]/math.sqrt(sq)),int(FOOT[1]-FOOT[1]*sq)))
    tmp=tmp.rotate(-tilt,resample=Image.BICUBIC,center=FOOT)
    out=Image.new('RGBA',(CW,CH),(0,0,0,0)); out.alpha_composite(tmp,(0,int(dy)))
    return out
