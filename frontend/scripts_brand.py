"""Derive KobIQ logo variants from the supplied official logo (public/brand/logo.png).
Nothing is redrawn: only background removal, recolouring of the navy ink, cropping and resizing."""
import numpy as np
from PIL import Image, ImageDraw
SRC='public/brand/logo.png'; OUT='public/brand/'
rgb=np.asarray(Image.open(SRC).convert('RGB')).astype(float)
# NOTE: outputs were later downscaled (symbols 400px tall, horizontal 1000px wide) to keep them light
dist=(255-rgb).max(axis=2)
a=np.clip(dist/150,0,1)                       # alpha from distance to white
safe=np.where(a>0,a,1)[...,None]
col=np.clip(255-(255-rgb)/safe,0,255)         # un-premultiply against white
col[a==0]=0
navy_mask=(col.max(axis=2)-col.min(axis=2)<45)&(col.max(axis=2)<110)   # low-saturation dark ink = navy
def build(recolor=None, mono=None):
    c=col.copy()
    if mono is not None: c[:]=mono
    elif recolor is not None: c[navy_mask]=recolor
    out=np.dstack([c,a*255]).astype(np.uint8); return Image.fromarray(out,'RGBA')
def trim(im,pad=0):
    b=im.getchannel('A').point(lambda p:255 if p>8 else 0).getbbox(); return im.crop((b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad)) if pad else im.crop(b)
H=build(); D=build(recolor=(255,255,255)); MN=build(mono=(16,23,42)); MW=build(mono=(255,255,255))
# the symbol is the left-hand K: find the gap between symbol and wordmark
cols=np.asarray(H.getchannel('A')).max(axis=0)>8
x=int(np.argmax(cols))
while cols[x]: x+=1
gap_start=x
print('symbol ends at',gap_start)
for name,im in [('logo-horizontal',H),('logo-horizontal-dark',D),('logo-horizontal-mono',MN),('logo-horizontal-mono-white',MW)]:
    trim(im).save(OUT+name+'.png',optimize=True)
for name,im in [('symbol',H),('symbol-dark',D),('symbol-mono',MN),('symbol-mono-white',MW)]:
    trim(im.crop((0,0,gap_start,im.height))).save(OUT+name+'.png',optimize=True)
# PWA icons from the official app icon
ic=Image.open('src/app/icon.png').convert('RGBA')
ic.resize((192,192),Image.LANCZOS).save('public/icon-192.png',optimize=True)
ic.save('public/icon-512.png',optimize=True)
# maskable: official icon artwork scaled to the 80% safe zone on its own navy field
navy=ic.getpixel((256,256))
canvas=Image.new('RGBA',(512,512),navy); s=int(512*0.80)
art=ic.resize((s,s),Image.LANCZOS); canvas.alpha_composite(art,((512-s)//2,(512-s)//2)); canvas.save('public/icon-maskable-512.png',optimize=True)
# preview sheet for review
sheet=Image.new('RGB',(1500,700),(255,255,255)); d=ImageDraw.Draw(sheet)
sheet.paste((16,23,42),(0,350,1500,700))
l=Image.open(OUT+'logo-horizontal.png'); sheet.paste(l.resize((700,int(700*l.height/l.width))),(30,40),l.resize((700,int(700*l.height/l.width))))
ld=Image.open(OUT+'logo-horizontal-dark.png'); r=ld.resize((700,int(700*ld.height/ld.width))); sheet.paste(r,(30,400),r)
for i,n in enumerate(['symbol','symbol-dark']):
    s_=Image.open(OUT+n+'.png'); r=s_.resize((int(200*s_.width/s_.height),200)); sheet.paste(r,(800+i*220,60 if i==0 else 400),r)
mn=Image.open(OUT+'logo-horizontal-mono.png'); r=mn.resize((300,int(300*mn.height/mn.width))); sheet.paste(r,(800,250),r)
for i,p in enumerate(['public/icon-192.png','public/icon-maskable-512.png']):
    r=Image.open(p).convert('RGBA').resize((120,120)); sheet.paste(r,(1250,40+i*140),r)
sheet.save('/tmp/brand-sheet.png')
