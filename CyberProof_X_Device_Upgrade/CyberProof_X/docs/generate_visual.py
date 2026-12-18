"""Generate the original 8-second forensic-network motion graphic (build-time only).
Requires numpy, Pillow and ffmpeg. The finished MP4 is already shipped."""
import math, random, subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
BASE=Path(__file__).resolve().parents[1]/"static"; BASE.mkdir(exist_ok=True)
W,H=1000,480; fps=24; duration=8; N=fps*duration
rng=random.Random(52)
yy,xx=np.mgrid[:H,:W]; glow=np.exp(-(((xx-755)/310)**2+((yy-235)/230)**2))
base=np.zeros((H,W,3),dtype=np.float64);base[:]=[12,6,24]
base+=glow[...,None]*np.array([38,14,68]);base+=np.random.default_rng(4).normal(0,.65,(H,W,1))
back=Image.fromarray(np.uint8(np.clip(base,0,255)))
font=ImageFont.load_default()
try: big=ImageFont.truetype("DejaVuSansMono.ttf",13); tiny=ImageFont.truetype("DejaVuSansMono.ttf",10)
except OSError:big=tiny=font
points=[]
for j in range(90):
    z=1-2*(j+.5)/90; a=math.pi*(3-math.sqrt(5))*j; r=math.sqrt(1-z*z)
    points.append(np.array([r*math.cos(a),z,r*math.sin(a)]))
edges=[(i,j) for i in range(len(points)) for j in range(i+1,len(points)) if np.linalg.norm(points[i]-points[j])<.43]
stars=[(rng.randrange(W),rng.randrange(H),rng.uniform(.2,1),rng.random()*math.tau) for _ in range(170)]
proc=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-an","-c:v","libx264","-crf","24","-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(BASE/"forensic.mp4")],stdin=subprocess.PIPE)
for f in range(N):
    t=f/N*math.tau; im=back.copy(); d=ImageDraw.Draw(im,"RGBA")
    for i in range(0,W,40): d.line((i,0,i,H),fill=(121,72,178,15))
    for i in range(0,H,40): d.line((0,i,W,i),fill=(121,72,178,15))
    for x,y,b,p in stars:
        v=int(75+95*b*(.55+.45*math.sin(t+p)));d.ellipse((x,y,x+1,y+1),fill=(194,142,255,v))
    cx=751+12*math.sin(t);cy=232+4*math.sin(2*t)
    # HUD rings and radial tick marks.
    for radius in [102,138,174,195,213]:
        box=(cx-radius,cy-radius,cx+radius,cy+radius)
        d.ellipse(box,outline=(155,95,229,48),width=1)
        d.arc(box,start=int(t*180/math.pi)+radius,end=int(t*180/math.pi)+radius+72,fill=(211,165,255,140),width=2)
        d.arc(box,start=int(-t*180/math.pi)+radius*2,end=int(-t*180/math.pi)+radius*2+25,fill=(151,129,240,120),width=1)
    for i in range(72):
        a=i/72*math.tau+t*.04; r=200; ln=10 if i%6==0 else 4
        d.line((cx+r*math.cos(a),cy+r*math.sin(a),cx+(r+ln)*math.cos(a),cy+(r+ln)*math.sin(a)),fill=(195,142,255,95),width=1)
    ct,st=math.cos(t),math.sin(t);rot=np.array([[ct,0,st],[0,1,0],[-st,0,ct]])
    tilt=.24;rr=np.array([[1,0,0],[0,math.cos(tilt),-math.sin(tilt)],[0,math.sin(tilt),math.cos(tilt)]])
    pp=[]
    for p in points:
        x,y,z=rr@rot@p;scale=132*(1+.14*z);pp.append((cx+x*scale,cy+y*scale,z))
    light=Image.new("RGBA",(W,H));ld=ImageDraw.Draw(light)
    for i,j in edges:
        x,y,z=pp[i];xx,yy,zz=pp[j];depth=(z+zz+2)/4;alpha=int(20+130*depth)
        d.line((x,y,xx,yy),fill=(179,124,255,alpha),width=1)
        if depth>.55:
            ph=(f/N*2+(i*0.173+j*0.09))%1
            a=x+(xx-x)*ph;b=y+(yy-y)*ph
            ld.ellipse((a-3,b-3,a+3,b+3),fill=(191,139,255,180));d.ellipse((a-1,b-1,a+1,b+1),fill=(232,198,255,240))
    for i in sorted(range(len(pp)),key=lambda j:pp[j][2]):
        x,y,z=pp[i];r=2+(z+1)*1.8;col=(168,134,255,210) if i%8==0 else (201,159,255,int(100+(z+1)*68))
        ld.ellipse((x-r*2,y-r*2,x+r*2,y+r*2),fill=col);d.ellipse((x-r,y-r,x+r,y+r),fill=col)
    im=Image.alpha_composite(im.convert("RGBA"),light.filter(ImageFilter.GaussianBlur(8))).convert("RGB");d=ImageDraw.Draw(im,"RGBA")
    d.text((cx-64,cy-9),"EVIDENCE GRAPH",font=big,fill=(234,211,255,240),stroke_width=1,stroke_fill=(6,19,29,240))
    for idx,(x,y,txt) in enumerate([(560,45,"SOURCE INTAKE"),(854,80,"HASH MATCH"),(870,375,"EVENT LINKAGE"),(553,404,"REVIEW QUEUE")]):
        v=.55+.45*math.sin(t+idx*1.5);d.line((x,y,x+15,y),fill=(199,155,255,180),width=2);d.text((x+21,y-5),txt,font=tiny,fill=(204,169,253,int(120+100*v)))
        for k in range(9):
            d.rectangle((x+21+k*8,y+11,x+26+k*8,y+14),fill=(153,91,218,150 if k/9<v else 35))
    sy=cy-170+340*(.5-.5*math.cos(t))
    d.line((cx-185,sy,cx+185,sy),fill=(193,139,255,65),width=1)
    if f==0:im.save(BASE/"poster.jpg",quality=92)
    proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait():raise RuntimeError("ffmpeg failed")
icon=Image.new("RGB",(64,64),"#321950");d=ImageDraw.Draw(icon);d.rounded_rectangle((3,3,60,60),radius=13,outline="#d0aeff",width=3)
d.text((16,21),"X",font=big,fill="#d0aeff");icon.save(BASE/"favicon.png")
