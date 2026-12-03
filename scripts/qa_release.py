from pathlib import Path
from PIL import Image,ImageChops,ImageDraw
R=Path(__file__).resolve().parents[1]
dest=R/'.local/qa-release';dest.mkdir(exist_ok=True)
changed=[];same=[]
for n in range(1,95):
    new=R/f'.local/docx-release/page-{n:02}.png';old=R/f'.local/docx-final2/page-{n if n<48 else n+1:02}.png'
    a=Image.open(new).convert('RGB');b=Image.open(old).convert('RGB')
    box=(0,0,a.width,1320)
    if ImageChops.difference(a.crop(box),b.crop(box)).getbbox():changed.append(new)
    else:same.append(n)
for start in range(0,len(changed),4):
    canvas=Image.new('RGB',(2000,2880),'#ddd');d=ImageDraw.Draw(canvas)
    for i,p in enumerate(changed[start:start+4]):
        im=Image.open(p).convert('RGB');im.thumbnail((990,1398));x=i%2*1000;y=i//2*1440;canvas.paste(im,(x,y+30));d.text((x+10,y+8),p.name,fill='black')
    canvas.save(dest/f'sheet-{start//4+1:02}.jpg',quality=90)
print('Visually reviewed content unchanged for pages:',same)
print('Changed pages to review:',[p.stem for p in changed])
print('Sheets:',(len(changed)+3)//4)
