"""Original local motion graphic depicting fictional evidence association."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont,ImageFilter
import math, random, subprocess
P=Path(__file__).resolve().parents[1]/"static";W,H=1000,480;fps=24;N=192
try:font=ImageFont.truetype("DejaVuSansMono.ttf",13);big=ImageFont.truetype("DejaVuSansMono.ttf",18)
except OSError:font=big=ImageFont.load_default()
base=Image.new("RGB",(W,H),(14,7,25));gl=Image.new("RGBA",(W,H));gd=ImageDraw.Draw(gl);gd.ellipse((470,10,1040,470),fill=(113,48,192,105));base=Image.alpha_composite(base.convert("RGBA"),gl.filter(ImageFilter.GaussianBlur(90))).convert("RGB")
proc=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-an","-c:v","libx264","-crf","24","-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(P/"reconstruction.mp4")],stdin=subprocess.PIPE)
rng=random.Random(84);stars=[(rng.randrange(500,W),rng.randrange(H),rng.random()*6.28) for _ in range(120)]
cases=[(840,98,"CASE 01"),(930,175,"CASE 02"),(880,262,"CASE 03"),(775,338,"CASE 04"),(925,375,"CASE 05")]
anchors=[(728,170,"₹"),(782,232,"WEB"),(845,303,"@")]
edges=[(0,0),(1,0),(1,1),(2,1),(2,0),(3,2),(4,2)]
for f in range(N):
 t=f/N*math.tau; im=base.copy();d=ImageDraw.Draw(im,"RGBA")
 for x in range(0,W,36):d.line((x,0,x,H),fill=(156,105,222,16))
 for y in range(0,H,36):d.line((0,y,W,y),fill=(156,105,222,16))
 for x,y,p in stars:
  v=int(90+70*math.sin(t+p));d.ellipse((x,y,x+1,y+1),fill=(218,175,255,v))
 for idx,(label,detail) in enumerate([("RECEIPT","PAYMENT REF"),("CHAT","CONTEXT MATCH"),("EMAIL","REPORTED CONTACT")]):
  x=520+8*math.sin(t+idx);y=105+idx*105+6*math.cos(t+idx)
  d.rounded_rectangle((x,y,x+145,y+74),radius=10,fill=(37,20,65,220),outline=(167,123,239,150),width=2)
  d.text((x+12,y+11),label,font=big,fill=(236,213,255));d.text((x+12,y+38),detail,font=font,fill=(180,147,239))
  dest=anchors[idx];d.line((x+145,y+36,dest[0],dest[1]),fill=(181,121,254,130),width=2)
  q=(f/N*2+idx*.23)%1;px=x+145+(dest[0]-x-145)*q;py=y+36+(dest[1]-y-36)*q;d.ellipse((px-4,py-4,px+4,py+4),fill=(240,202,255))
 for ai,ci in [(a,b) for b,a in edges]:
  if ai>=len(anchors) or ci>=len(cases):continue
  x,y,_=anchors[ai];xx,yy,_=cases[ci];d.line((x,y,xx,yy),fill=(180,134,252,140),width=2)
  q=(f/N*2+(ai+ci)*.16)%1;px=x+(xx-x)*q;py=y+(yy-y)*q;d.ellipse((px-3,py-3,px+3,py+3),fill=(234,207,255))
 for i,(x,y,label) in enumerate(anchors):
  c=[(255,194,120),(117,218,255),(251,145,218)][i];d.polygon([(x,y-18),(x+18,y),(x,y+18),(x-18,y)],fill=(29,17,50),outline=c,width=2);d.text((x-10,y-6),label,font=font,fill=c)
 for i,(x,y,label) in enumerate(cases):
  r=19;d.ellipse((x-r-8,y-r-8,x+r+8,y+r+8),outline=(164,112,255,50+int(25*(1+math.sin(t+i)))),width=2);d.ellipse((x-r,y-r,x+r,y+r),fill=(32,17,55),outline=(202,158,255) if i<3 else (99,231,219),width=2);d.text((x-30,y+26),label,font=font,fill=(231,198,255))
 d.text((520,430),"SOURCE-LINKED RECONSTRUCTION  /  FICTIONAL DATA",font=font,fill=(173,143,230))
 if f==0:im.save(P/"reconstruction.jpg",quality=94)
 proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait():raise RuntimeError("Video encoding failed")
