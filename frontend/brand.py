from PIL import Image, ImageChops, ImageDraw
U='/mnt/user-data/uploads/'
def box(im): return ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda p:255 if p>30 else 0).getbbox()
l=Image.open(U+'KobIQ_logo.jpeg').convert('RGB');b=box(l);l.crop((b[0]-8,b[1]-8,b[2]+8,b[3]+8)).save('public/brand/logo.png')
i=Image.open(U+'KobIQ_icon.jpeg').convert('RGB');i=i.crop(box(i)).convert('RGBA');w,h=i.size
m=Image.new('L',(w,h),0);ImageDraw.Draw(m).rounded_rectangle((1,1,w-2,h-2),int(w*.23),fill=255);i.putalpha(m)
i.resize((512,512)).save('src/app/icon.png');i.resize((180,180)).save('src/app/apple-icon.png')
