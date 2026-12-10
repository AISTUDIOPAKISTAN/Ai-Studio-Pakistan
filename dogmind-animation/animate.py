#!/usr/bin/env python3
"""
DogMind 30s character-animation sample.
Rigged 2D cartoon characters drawn + articulated in code (Pillow):
Main Dog (golden-brown, long floppy ears, red collar + gold tag) and
@Owner stickman (white head, dot eyes, white oval feet).
Real articulated motion: walk/trot/run leg cycles, pointing arm, head tilt,
ear flop, tail wag, blinking, pupil tracking, squash-and-stretch.
No still-image zoom/pan. Renders frames piped straight into ffmpeg.
"""
import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1920, 1080, 30, 30.0
OUT = sys.argv[1] if len(sys.argv) > 1 else "build/video_only.mp4"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# palette (brand)
NAVY=(15,23,42); WALL=(38,64,96); WALL2=(27,48,76); FLOOR=(146,102,64); FLOOR2=(122,84,50)
FUR=(218,140,66); FUR_D=(184,112,46); CREAM=(245,230,200); RED=(211,47,47); GOLD=(255,215,0)
INK=(24,20,18); BROWN=(74,44,24); PINK=(244,143,177); WHITE=(255,255,255); ORANGE=(255,165,0)

def clamp(v,a=0.0,b=1.0): return max(a,min(b,v))
def seg(t,a,b): return clamp((t-a)/(b-a))
def ease(u): return u*u*(3-2*u)
def lerp(a,b,u): return a+(b-a)*u
def pulse(t,a,b):  # 0->1->0 across [a,b]
    u=seg(t,a,b); return math.sin(u*math.pi)
def rot(x,y,cx,cy,deg):
    r=math.radians(deg); c,s=math.cos(r),math.sin(r)
    return (cx+(x-cx)*c-(y-cy)*s, cy+(x-cx)*s+(y-cy)*c)

def thick(d,pts,color,width):
    d.line(pts,fill=color,width=int(width),joint="curve")
    for x,y in pts: d.ellipse([x-width/2,y-width/2,x+width/2,y+width/2],fill=color)

def ellipse_rot(d,cx,cy,rx,ry,deg,fill,outline=None,width=5):
    pts=[rot(cx+rx*math.cos(a),cy+ry*math.sin(a),cx,cy,deg) for a in [i*math.pi/36 for i in range(72)]]
    d.polygon(pts,fill=fill)
    if outline: d.line(pts+[pts[0]],fill=outline,width=width,joint="curve")

def blob(d,cx,cy,rx,ry,fill,outline=INK,width=6):
    d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],fill=fill,outline=outline,width=width)

# ---------------------------------------------------------------- background
def background(d,t):
    for i in range(28):  # wall gradient
        u=i/27; c=tuple(int(lerp(WALL[k],WALL2[k],u)) for k in range(3))
        d.rectangle([0,i*32,W,(i+1)*32+1],fill=c)
    d.rectangle([0,872,W,H],fill=FLOOR)
    for i in range(9): d.line([(0,884+i*24),(W,884+i*24)],fill=FLOOR2,width=3)
    for i in range(-4,14): d.line([(i*190,872),(i*190-90,H)],fill=FLOOR2,width=3)
    d.rectangle([0,852,W,876],fill=(20,34,54))
    # window with drifting cloud
    d.rounded_rectangle([90,90,470,470],28,fill=(168,216,240),outline=INK,width=8)
    d.ellipse([330,120,420,210],fill=(255,214,64),outline=INK,width=5)
    cx=150+((t*14)%260)
    for dx,dy,r in [(0,0,42),(48,-14,54),(100,0,40)]:
        d.ellipse([cx+dx-r,250+dy-r*0.6,cx+dx+r,250+dy+r*0.6],fill=WHITE)
    d.line([(280,90),(280,470)],fill=INK,width=7); d.line([(90,280),(470,280)],fill=INK,width=7)
    # picture frame with paw
    d.rounded_rectangle([1420,110,1760,400],18,fill=(250,243,224),outline=(120,80,40),width=12)
    blob(d,1590,285,62,50,FUR_D,outline=None)
    for dx,dy in [(-78,-52),(-28,-78),(28,-78),(78,-52)]:
        blob(d,1590+dx,285+dy,24,30,FUR_D,outline=None)
    # plant
    d.polygon([(1785,872),(1905,872),(1882,760),(1808,760)],fill=(176,84,52),outline=INK)
    for a in range(7):
        ang=-90+(a-3)*26+math.sin(t*1.4+a)*3
        ex,ey=rot(1845,700,1845,765,ang+90)
        thick(d,[(1845,765),(ex,ey)],(46,139,87),17)
    # rug
    ellipse_rot(d,1080,952,620,74,0,(176,60,64),outline=(130,40,46),width=5)
    ellipse_rot(d,1080,952,520,56,0,(196,82,82),outline=None)
    # bowls
    bowl(d,1180,928,False); bowl(d,1585,928,True)

def bowl(d,x,y,food):
    d.ellipse([x-105,y-24,x+105,y+16],fill=(90,100,115),outline=INK,width=5)
    if food:
        for dx,dy in [(-58,-12),(-20,-22),(18,-14),(55,-20),(0,-6),(-38,-2),(38,-4)]:
            blob(d,x+dx,y+dy,19,14,(150,96,48),outline=BROWN,width=3)
    d.polygon([(x-105,y-4),(x+105,y-4),(x+72,y+52),(x-72,y+52)],fill=(70,130,180),outline=INK)
    d.ellipse([x-72,y+38,x+72,y+60],fill=(52,102,146),outline=INK,width=4)

# ---------------------------------------------------------------- stickman
def stickman(d,t):
    x=lerp(-170,565,ease(seg(t,0,5.2)))+30*ease(seg(t,13,14))
    ground=905
    walking=1-seg(t,5.2,5.9)
    ph=t*7.2
    bob=abs(math.sin(ph))*16*walking+math.sin(t*2.1)*3*(1-walking)
    hip=(x,ground-265-bob); neck=(x+8*walking,ground-500-bob)
    head_c=(neck[0]+6,neck[1]-105)
    # legs
    for side in (-1,1):
        sw=math.sin(ph+(0 if side<0 else math.pi))*95*walking
        lift=max(0,math.cos(ph+(0 if side<0 else math.pi)))*46*walking
        foot=(x+sw+side*26,ground-lift)
        knee=((hip[0]+foot[0])/2+34,(hip[1]+foot[1])/2)
        thick(d,[hip,knee,foot],INK,17)
        blob(d,foot[0]+16,foot[1]-4,44,17,WHITE,width=6)
    # torso
    thick(d,[hip,neck],INK,18)
    # arms: left swings / shrugs; right points / scratches / thumbs-up
    sh=(neck[0],neck[1]+16)
    point1=ease(seg(t,7.1,7.8))*(1-ease(seg(t,12.2,12.9)))
    point2=ease(seg(t,13.7,14.4))*(1-ease(seg(t,17.6,18.4)))
    point=max(point1,point2)
    scratch=ease(seg(t,12.5,13.0))*(1-ease(seg(t,13.4,13.9)))
    thumb=ease(seg(t,24.6,25.4))
    # left arm
    lsw=math.sin(ph+math.pi)*70*walking
    lhand=(sh[0]-78+lsw*(1-thumb)-40*thumb, sh[1]+205-120*thumb)
    thick(d,[sh,((sh[0]+lhand[0])/2-26,(sh[1]+lhand[1])/2),lhand],INK,16)
    blob(d,lhand[0],lhand[1],27,27,WHITE,width=6)
    # right arm
    rest=(sh[0]+82+math.sin(ph)*70*walking,sh[1]+208)
    wob=math.sin(t*9)*7*point
    tgt=(sh[0]+392,sh[1]+66+wob)                      # pointing at bowls
    scr=(head_c[0]+72,head_c[1]-66+math.sin(t*16)*9)  # head scratch
    thb=(sh[0]+185,sh[1]-58+math.sin(t*6)*8)          # thumbs up
    hand=rest
    for target,u in [(tgt,point),(scr,scratch),(thb,thumb)]:
        hand=(lerp(hand[0],target[0],u),lerp(hand[1],target[1],u))
    elbow=((sh[0]+hand[0])/2+10,(sh[1]+hand[1])/2+52*(1-point))
    thick(d,[sh,elbow,hand],INK,16)
    blob(d,hand[0],hand[1],28,28,WHITE,width=6)
    if point>0.6:  # extended finger
        thick(d,[hand,(hand[0]+78*point,hand[1]+16*point)],INK,12)
        blob(d,hand[0]+78*point,hand[1]+16*point,11,11,WHITE,width=4)
    if thumb>0.6:  # thumb
        thick(d,[hand,(hand[0]+6,hand[1]-52*thumb)],INK,15)
        blob(d,hand[0]+6,hand[1]-52*thumb,15,15,WHITE,width=4)
    # head
    blob(d,head_c[0],head_c[1],96,96,WHITE,width=8)
    look_dog=point2  # second point: eye contact toward dog
    px=lerp(10,26,max(point,look_dog)); py=lerp(0,12,look_dog)
    blink=1 if (t%3.7)<0.12 else 0
    for dx in (-32,34):
        if blink: d.line([(head_c[0]+dx-13,head_c[1]-12),(head_c[0]+dx+13,head_c[1]-12)],fill=INK,width=7)
        else: blob(d,head_c[0]+dx+px,head_c[1]-12+py,10,13,INK,outline=None)
    if scratch>0.5:  # puzzled mouth
        d.arc([head_c[0]-6,head_c[1]+26,head_c[0]+44,head_c[1]+58],200,340,fill=INK,width=7)
    else:
        d.arc([head_c[0]-14,head_c[1]+14,head_c[0]+58,head_c[1]+66],15,150,fill=INK,width=7)
    return hand

# ---------------------------------------------------------------- dog
def dog(d,t):
    # position / gait state
    x=lerp(-430,905,ease(seg(t,0.1,5.9)))
    run=ease(seg(t,16.0,16.5))*(1-ease(seg(t,18.0,18.6)))
    x=lerp(x,1325,ease(seg(t,16.0,18.3)))
    trot=(1-seg(t,5.8,6.5))
    gait=max(trot,run)
    ground=912
    ph=t*(9 if run>0.5 else 7.5)
    bob=abs(math.sin(ph))*20*gait
    crouch=pulse(t,15.3,16.1)*26
    jump=pulse(t,15.5,16.2)*54
    squash=1+math.sin(ph*2)*0.045*gait-pulse(t,15.3,16.0)*0.10
    body=(x,ground-238-bob+crouch-jump)
    confused=ease(seg(t,8.2,8.9))*(1-ease(seg(t,14.6,15.3)))
    eat=ease(seg(t,18.5,19.3))*(1-ease(seg(t,25.6,26.4)))
    happy=ease(seg(t,25.8,26.6))
    # tail (behind body), wag speed rises when happy/eating
    wag_sp=lerp(5,17,max(eat,happy,run))
    wag=math.sin(t*wag_sp)*lerp(16,34,max(eat,happy))
    tb=(body[0]-208,body[1]-38)
    pts=[tb]
    for i in range(1,5):
        a=math.radians(215+wag*(i/4)+i*13)
        pts.append((pts[-1][0]+math.cos(a)*52,pts[-1][1]+math.sin(a)*52))
    for i in range(len(pts)-1):
        wdt=58-i*9
        thick(d,[pts[i],pts[i+1]],INK,wdt+10)
        thick(d,[pts[i],pts[i+1]],FUR,wdt)
    blob(d,pts[-1][0],pts[-1][1],24,24,CREAM,width=5)
    # legs (far pair darker, behind body)
    leg(d,body,ground,-138,ph+math.pi,gait,FUR_D,crouch)
    leg(d,body,ground,128,ph,gait,FUR_D,crouch)
    # body
    ellipse_rot(d,body[0],body[1],228*squash,138/max(squash,0.8),-4,FUR,outline=INK,width=7)
    ellipse_rot(d,body[0]+118,body[1]+58,112,82,-18,CREAM,outline=None)  # cream chest
    # near legs
    wave=happy
    leg(d,body,ground,-168,ph,gait,FUR,crouch)
    if wave>0.05:  # raised waving front paw
        hip=(body[0]+168,body[1]+78)
        paw=(body[0]+330+math.sin(t*10)*38*wave,body[1]-128)
        knee=((hip[0]+paw[0])/2+44,(hip[1]+paw[1])/2)
        thick(d,[hip,knee,paw],INK,52); thick(d,[hip,knee,paw],FUR,40)
        blob(d,paw[0],paw[1],34,28,CREAM,width=5)
    else:
        leg(d,body,ground,168,ph+math.pi,gait,FUR,crouch)
    # head group
    tilt=confused*(27+math.sin(t*3.2)*8)-happy*6
    hx=body[0]+238+128*eat
    hy=body[1]-128+238*eat+math.sin(t*7)*13*eat-jump*0.4
    if confused>0.1: hy-=26*confused
    head=(hx,hy)
    ear_flop=math.sin(ph-0.9)*15*gait+math.sin(t*2.3)*4
    # far ear
    ear(d,head,-58,-72,tilt+ear_flop+10,FUR_D,150)
    # head
    ellipse_rot(d,hx,hy,142,126,tilt,FUR,outline=INK,width=7)
    # near ear: LONG floppy, hangs well below jaw
    ear(d,head,-92,-58,tilt-ear_flop-6,FUR,205)
    # muzzle
    mx,my=rot(hx+92,hy+52,hx,hy,tilt)
    ellipse_rot(d,mx,my,86,58,tilt,CREAM,outline=INK,width=5)
    nx,ny=rot(hx+158,hy+26,hx,hy,tilt)
    ellipse_rot(d,nx,ny,34,25,tilt,(35,28,26),outline=INK,width=4)
    blob(d,nx-10,ny-8,9,6,WHITE,outline=None)
    # mouth + tongue
    open_m=clamp(0.35+0.65*max(happy,run)+0.4*eat-0.3*confused)
    mpts=[rot(hx+52+math.cos(a)*62,hy+62+math.sin(a)*44*open_m,hx,hy,tilt)
          for a in [i*math.pi/14 for i in range(15)]]
    d.polygon(mpts,fill=(110,40,44))
    d.line(mpts,fill=INK,width=5,joint="curve")
    if open_m>0.45 and eat<0.6:
        tx,ty=rot(hx+96+math.sin(t*8)*6,hy+118,hx,hy,tilt)
        ellipse_rot(d,tx,ty,30,46,tilt+math.sin(t*8)*8,PINK,outline=INK,width=4)
    if confused>0.5:  # small "o" mouth override
        ox,oy=rot(hx+104,hy+78,hx,hy,tilt); blob(d,ox,oy,15,18,(110,40,44),width=4)
    # eyes: pupil tracks finger (up-left) when confused, bowl when eating, camera at end
    blink=1 if (t%3.1)<0.12 else 0
    px=lerp(6,-16,confused); px=lerp(px,14,eat); px=lerp(px,0,happy)
    py=lerp(0,-14,confused); py=lerp(py,16,eat); py=lerp(py,0,happy)
    for dx,dy,r in [(-6,-34,35),(76,-28,31)]:
        ex,ey=rot(hx+dx,hy+dy,hx,hy,tilt)
        if blink or happy>0.75:
            d.arc([ex-r,ey-r*0.7,ex+r,ey+r*0.9],190,350,fill=INK,width=8)
        else:
            blob(d,ex,ey,r,r*1.12,WHITE,width=5)
            blob(d,ex+px,ey+py,r*0.52,r*0.58,BROWN,outline=None)
            blob(d,ex+px,ey+py,r*0.28,r*0.32,INK,outline=None)
            blob(d,ex+px-7,ey+py-9,6,6,WHITE,outline=None)
        bx,by=rot(hx+dx,hy+dy-58-14*confused,hx,hy,tilt)
        d.line([rot(bx-26,by,hx,hy,tilt),rot(bx+26,by-8*confused,hx,hy,tilt)],fill=BROWN,width=9)
    # collar + swinging gold tag
    cx0,cy0=body[0]+168+70*eat,body[1]-118+120*eat
    cpts=[(cx0-58+math.sin(a)*30,cy0-88+a*176) for a in [i/12 for i in range(13)]]
    d.line(cpts,fill=INK,width=42,joint="curve")
    d.line(cpts,fill=RED,width=30,joint="curve")
    tagx=cx0+34+math.sin(t*6)*13*(0.4+gait); tagy=cy0+104+abs(math.sin(t*6))*8*gait
    thick(d,[(cx0+22,cy0+72),(tagx,tagy)],INK,7)
    blob(d,tagx,tagy+24,27,27,GOLD,width=5)
    blob(d,tagx,tagy+24,10,10,(255,240,150),outline=None)
    return head

def leg(d,body,ground,dx,ph,gait,color,crouch):
    hip=(body[0]+dx,body[1]+86)
    sw=math.sin(ph)*105*gait
    lift=max(0,math.cos(ph))*58*gait
    foot=(body[0]+dx+sw,ground-lift)
    knee=((hip[0]+foot[0])/2+30,(hip[1]+foot[1])/2)
    thick(d,[hip,knee,foot],INK,54)
    thick(d,[hip,knee,foot],color,42)
    blob(d,foot[0]+16,foot[1]-7,34,20,CREAM,width=5)

def ear(d,head,dx,dy,deg,color,length):
    bx,by=rot(head[0]+dx,head[1]+dy,head[0],head[1],deg)
    tip=rot(bx-24,by+length,bx,by,deg*0.7)
    mid=rot(bx-58,by+length*0.55,bx,by,deg*0.7)
    mid2=rot(bx+34,by+length*0.6,bx,by,deg*0.7)
    pts=[(bx-40,by-18),mid,(tip[0]-26,tip[1]-34),tip,(tip[0]+30,tip[1]-30),mid2,(bx+42,by-12)]
    d.polygon(pts,fill=color)
    d.line(pts+[pts[0]],fill=INK,width=6,joint="curve")

# ---------------------------------------------------------------- overlays
def overlays(d,t,head):
    # question marks pop over dog while confused
    for i,(dx,dy) in enumerate([(-150,-300),(-30,-360),(95,-305)]):
        a=8.6+i*0.55; u=seg(t,a,a+0.45)*(1-seg(t,12.4,13.0))
        if u<=0: continue
        s=(0.4+0.6*ease(u))*(1+0.16*math.sin(t*7+i*2))
        f=ImageFont.truetype(FONT,int(120*s))
        x,y=head[0]+dx,head[1]+dy+math.sin(t*5+i)*10
        d.text((x,y),"?",font=f,fill=(255,205,30),stroke_width=9,stroke_fill=INK,anchor="mm")
    # realization sparkle
    u=pulse(t,15.3,16.3)
    if u>0: star(d,head[0]+30,head[1]-300,86*u,(255,220,60))
    # run motion lines
    if 16.1<t<18.3:
        for i in range(6):
            y=620+i*46; x=760-((t*900+i*170)%520)
            d.line([(x,y),(x+150,y)],fill=(255,255,255),width=9)
    # hearts while eating / happy
    if t>19.2:
        for i in range(5):
            u=((t*0.32+i*0.2)%1.0)
            x=1360+i*66+math.sin(t*3+i)*16; y=760-u*300
            if u<0.92: heart(d,x,y,20+10*math.sin(u*math.pi),(240,90,120))
    # dust puffs at feet while moving
    if t<6.2 or 16<t<18.4:
        for i in range(4):
            u=((t*1.7+i*0.25)%1.0)
            x=(300+t*95 if t<6.2 else 980+(t-16)*160)-i*90
            blob(d,x,922,16+30*u,10+16*u,(226,214,196),outline=None)

def star(d,x,y,r,color):
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rr=r if i%2==0 else r*0.45
        pts.append((x+rr*math.cos(a),y+rr*math.sin(a)))
    d.polygon(pts,fill=color,outline=INK)

def heart(d,x,y,s,color):
    d.polygon([(x,y+s),(x-s,y-s*0.2),(x-s*0.45,y-s),(x,y-s*0.35),(x+s*0.45,y-s),(x+s,y-s*0.2)],fill=color,outline=INK)

# ---------------------------------------------------------------- captions
LINES=[(0.4,4.32,"Your dog does not follow your finger. He follows your face."),
       (7.0,3.48,"Point without looking, and he just stares at your hand."),
       (13.0,4.68,"But point, look, and say his name, and suddenly he gets it."),
       (20.6,3.24,"He was never reading the finger. He was reading you.")]
def captions(d,t):
    for start,dur,text in LINES:
        if not (start<=t<start+dur): continue
        words=text.split(); total=sum(len(w)+1 for w in words)
        # current word by character-proportional timing
        el=(t-start)/dur*total; acc=0; cur=0
        for i,w in enumerate(words):
            if acc<=el<acc+len(w)+1: cur=i
            acc+=len(w)+1
        chunk_start=(cur//4)*4; chunk=words[chunk_start:chunk_start+4]
        f=ImageFont.truetype(FONT,56)
        widths=[d.textlength(w+" ",font=f) for w in chunk]
        x=(W-sum(widths))/2
        for j,w in enumerate(chunk):
            col=ORANGE if chunk_start+j==cur else WHITE
            d.text((x,992),w,font=f,fill=col,stroke_width=8,stroke_fill=INK)
            x+=widths[j]

def frame(t):
    img=Image.new("RGB",(W,H),NAVY); d=ImageDraw.Draw(img)
    background(d,t)
    stickman(d,t)
    head=dog(d,t)
    overlays(d,t,head)
    captions(d,t)
    return img

if __name__=="__main__":
    if len(sys.argv)>3 and sys.argv[1]=="--frame":
        frame(float(sys.argv[2])).save(sys.argv[3]); print("saved",sys.argv[3]); sys.exit()
    proc=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
        "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","medium",
        "-crf","18","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)):
        proc.stdin.write(frame(i/FPS).tobytes())
    proc.stdin.close(); proc.wait()
    print("rendered",OUT)
