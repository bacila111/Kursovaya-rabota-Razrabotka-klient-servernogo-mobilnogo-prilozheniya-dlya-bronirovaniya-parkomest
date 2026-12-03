from pathlib import Path
import re,shutil,json,hashlib
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1]
speech=R/'output/coursework/Доклад и ответы.md'
s=speech.read_text(encoding='utf-8')
if '## Слайд 15' not in s:
    s=re.sub(r'## Слайд (\d+)',lambda m:'## Слайд '+str(int(m[1])+2 if int(m[1])>=7 else int(m[1])),s)
    s=s.replace('## Слайд 9\n','''## Слайд 7

В Figma подготовлены 32 редактируемых экрана: по 16 состояний для светлой и тёмной тем. На слайде показаны вход, поиск, выбор места и профиль. Макеты добавлены 19 ноября; далее показаны реальные экраны Android-приложения.

## Слайд 8

Демонстрационный прототип содержит 36 переходов. Основная цепочка проходит от входа до создания и отмены брони, затем к списку и профилю. Ссылка на слайде открывает прототип. Поля статические, а взаимодействие с сервером демонстрируется в работающем приложении.

## Слайд 9
''')
    s=s.replace('Макеты Figma по текущему решению исключены из комплекта.','Figma показывает структуру и переходы, использует статические поля и не синхронизирует данные между экранами.')
speech.write_text(s,encoding='utf-8')
f=R/'scripts/finalize_bundle.py';s=f.read_text(encoding='utf-8');s=s.replace('на 13 слайдов','на 15 слайдов').replace('— 13 слайдов','— 15 слайдов').replace('Презентация Parkly итог.pptx','Презентация Parkly с макетами.pptx');f.write_text(s,encoding='utf-8')
for ext in ['pptx','pdf']:
    p=R/'output/coursework'/('Презентация Parkly итог.'+ext)
    if p.exists():shutil.move(p,R/'.local/before-figma-integration'/p.name)

old=R/'.local/docx-release';new=R/'.local/docx-figma-1400'
def digest(p):
    im=Image.open(p).convert('RGB');im=im.crop((0,0,im.width,int(im.height*.925)))
    return hashlib.sha256(im.tobytes()).hexdigest()
known={digest(p):p.name for p in old.glob('page-*.png')}
changed=[];unchanged=[]
for p in sorted(new.glob('page-*.png')):
    h=digest(p)
    (unchanged if h in known else changed).append(p)
out=R/'.local/figma-qa';out.mkdir(exist_ok=True)
for i in range(0,len(changed),6):
    sheet=Image.new('RGB',(1800,2520),'#ddd');d=ImageDraw.Draw(sheet)
    for j,p in enumerate(changed[i:i+6]):
        im=Image.open(p).convert('RGB');im.thumbnail((590,1220));x=(j%3)*600;y=(j//3)*1260;sheet.paste(im,(x,y+30));d.text((x+10,y+5),p.name,fill='black')
    sheet.save(out/f'paper-{i//6+1:02}.jpg',quality=90)
(out/'comparison.json').write_text(json.dumps({'changed':[p.name for p in changed],'unchanged':[p.name for p in unchanged]},indent=2),encoding='utf-8')
print('Changed pages',len(changed),'unchanged body pixels',len(unchanged))
