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
    hh=cv2.cvtColor(arr[...,:3],cv2.COLOR_RGB2HSV)
    whiteish=(hh[...,2]>150)&(hh[...,1]<70)&~((hh[...,0]>=18)&(hh[...,0]<=45))
    # 1) halo branco: só nos 4 px mais de fora do contorno
    inner4=cv2.erode(keep,np.ones((9,9),np.uint8))
    halo=(keep==1)&(inner4==0)&whiteish
    arr[halo,:3]=[22,24,34]
    # 2) pontinhos claros presos entre os pés e a barriga (cercados de escuro)
    meanV=cv2.blur(hh[...,2].astype(np.float32),(11,11))
    speck=whiteish&(meanV<95); speck[:900,:]=False
    n2,lb2,st2,_=cv2.connectedComponentsWithStats(whiteish.astype(np.uint8),8)
    for i in range(1,n2):
        if st2[i,cv2.CC_STAT_AREA]<150 and st2[i,cv2.CC_STAT_TOP]>880:
            cm=(lb2==i)
            if meanV[cm].mean()<120: speck|=cm
    arr[speck,:3]=[22,24,34]
    keep=cv2.erode(keep,np.ones((3,3),np.uint8))
    a=cv2.GaussianBlur((keep*255).astype(np.uint8),(3,3),0); arr[...,3]=np.minimum(np.where(keep==1,255,0).astype(np.uint8),a)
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
