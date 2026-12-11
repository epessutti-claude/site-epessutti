import numpy as np, cv2, math
from PIL import Image
b=np.array(Image.open('body.png')); WR=np.load('WR.npy'); WL=np.load('WL.npy')
ring=cv2.dilate((WR|WL).astype(np.uint8),np.ones((11,11),np.uint8)).astype(bool)
ghost=ring&(b[...,3]<235)
b[ghost,3]=0
_hb=cv2.cvtColor(b[...,:3],cv2.COLOR_RGB2HSV)
_tan=(_hb[...,0]>=13)&(_hb[...,0]<=28)&(_hb[...,1]>15)&(_hb[...,1]<110)&(_hb[...,2]>130)
_tan[:, :455]=False; _tan[:760,:]=False
b[_tan,3]=0
m=(b[...,3]>20).astype(np.uint8)
n,lab,st,_=cv2.connectedComponentsWithStats(m,8); big=1+np.argmax(st[1:,cv2.CC_STAT_AREA])
b[(lab!=big)&(lab>0),3]=0
BODY=Image.fromarray(b)
_h=cv2.cvtColor(b[...,:3],cv2.COLOR_RGB2HSV)
_sc=((_h[...,0]>=18)&(_h[...,0]<=50)&(_h[...,1]>80)&(b[...,3]>100)).astype(np.uint8)
_n,_lb,_st,_=cv2.connectedComponentsWithStats(_sc,8)
_sc2=np.zeros_like(_sc)
for i in range(1,_n):
    if _st[i,cv2.CC_STAT_AREA]>40: _sc2[_lb==i]=1
_sc2=cv2.morphologyEx(_sc2,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
_ring=cv2.dilate(_sc2,np.ones((13,13),np.uint8)).astype(bool)&(_h[...,2]<90)
_scm=(_sc2.astype(bool)|_ring)&(b[...,3]>0)
_scm[:, :205]=False
_s=b.copy(); _s[~_scm,3]=0
SCARF=Image.fromarray(_s)
_w=np.array(Image.open('wing.png')); _wh=cv2.cvtColor(_w[...,:3],cv2.COLOR_RGB2HSV)
_m=(_w[...,3]>100).astype(np.uint8)
_m=cv2.morphologyEx(_m,cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
_n,_lb,_st,_=cv2.connectedComponentsWithStats(_m,8); _m=(_lb==1+np.argmax(_st[1:,cv2.CC_STAT_AREA])).astype(np.uint8)
_m=np.pad(_m,8); _w=np.pad(_w,((8,8),(8,8),(0,0))); _wh=np.pad(_wh,((8,8),(8,8),(0,0)))
_ff=_m.copy(); _mk=np.zeros((_m.shape[0]+2,_m.shape[1]+2),np.uint8); cv2.floodFill(_ff,_mk,(0,0),1); _m=_m|(1-_ff)
_m=cv2.morphologyEx(_m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
_m=(cv2.GaussianBlur(_m.astype(np.float32),(9,9),0)>0.5).astype(np.uint8)
_in=cv2.erode(_m,np.ones((13,13),np.uint8)).astype(bool)
_light=(_wh[...,2]>150)&(_wh[...,1]<90)
_rgb=_w[...,:3].copy(); _rgb[_in&_light]=[52,66,104]; _rgb[_in&(_w[...,3]<100)]=[40,50,85]
_rgb[(_m>0)&~_in]=[12,12,20]
_a=(cv2.GaussianBlur(_m.astype(np.float32)*255,(3,3),0)).astype(np.uint8)
_w=np.dstack([_rgb,_a])
WING=Image.fromarray(_w)
WX0,WY0=452,655; PIV=(465-WX0+8,772-WY0+8)
ATT_R=(466,770); ATT_L=(236,778)
WINGL=WING.transpose(Image.FLIP_LEFT_RIGHT); PIVL=(WING.width-PIV[0],PIV[1])
CW,CH=760,820; OX,OY=-30,330      # canvas offset: canvas px = sprite px - (OX,OY)

def paste_rot(canvas,spr,piv,att,ang):
    # gira spr em torno de piv e cola de modo que piv fique em att (coords do canvas)
    big=max(spr.size)*3
    tmp=Image.new('RGBA',(big,big),(0,0,0,0)); tmp.alpha_composite(spr,(big//2-piv[0],big//2-piv[1]))
    r=tmp.rotate(ang,resample=Image.BICUBIC,center=(big//2,big//2))
    canvas.alpha_composite(r,(int(round(att[0]-big//2)),int(round(att[1]-big//2))))

def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
UP_R,DN_R=8,-118          # graus (anti-horário positivo)
def frame(t,beat=0.5):
    ph=(t/beat)%2.0               # 0-1: direita em cima | 1-2: esquerda em cima
    k=ph%1.0
    snap=ease(min(1,k/0.35))      # troca rápida no começo do tempo
    if ph<1: r_up=snap; l_up=1-snap
    else:    r_up=1-snap; l_up=snap
    # primeiro tempo do loop começa vindo do estado oposto
    ang_r=DN_R+(UP_R-DN_R)*r_up
    ang_l=-(DN_R+(LUP-DN_R)*l_up)
    bounce=abs(math.sin(math.pi*k))           # sobe no meio do tempo
    dy=-22*bounce
    tilt=5*(r_up-l_up)                         # inclina pro lado da asa levantada? oposto, fica mais natural
    sq=1+0.025*(1-bounce)
    ch=Image.new('RGBA',(CW,CH),(0,0,0,0))
    piv_body=(340-OX,990-OY)                   # pés
    layer=Image.new('RGBA',(CW,CH),(0,0,0,0))
    paste_rot(layer,WING,PIV,(ATT_R[0]-OX,ATT_R[1]-OY),ang_r)
    layer.alpha_composite(BODY,(-OX,-OY))
    paste_rot(layer,WINGL,PIVL,(ATT_L[0]-OX,ATT_L[1]-OY),ang_l)
    layer.alpha_composite(SCARF,(-OX,-OY))
    # squash vertical a partir dos pés + inclinação + pulo
    w,h=layer.size
    layer=layer.resize((int(w/sq**0.5),int(h*sq)),Image.BICUBIC) if sq!=1 else layer
    lx=piv_body[0]/sq**0.5; ly=piv_body[1]*sq
    out=Image.new('RGBA',(CW,CH),(0,0,0,0))
    tmp=Image.new('RGBA',(CW,CH),(0,0,0,0)); tmp.alpha_composite(layer,(int(piv_body[0]-lx),int(piv_body[1]-ly)))
    tmp=tmp.rotate(-tilt,resample=Image.BICUBIC,center=piv_body)
    out.alpha_composite(tmp,(0,int(dy)))
    return out






LUP=-20
