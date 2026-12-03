from pathlib import Path
import zipfile, shutil, re
from PIL import Image, ImageDraw, ImageFont

R=Path(__file__).resolve().parents[1]
A=R/'docs/figma'
for number,stem in [(2,'Вход — Figma'),(5,'Выбор места — Figma'),(3,'Тёмный профиль — Figma')]:
    with zipfile.ZipFile(Path.home()/'Downloads'/f'Parkly ({number}).zip') as z:
        png=next(n for n in z.namelist() if n.endswith('.png'))
        (A/(stem+'.png')).write_bytes(z.read(png))
names=['Вход','Поиск парковок','Выбор места','Тёмный профиль']
im=Image.new('RGB',(1640,930),'white'); d=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',28)
for i,name in enumerate(names):
    shot=Image.open(A/(name+' — Figma.png')).convert('RGB')
    assert shot.size==(360,800),shot.size
    x=25+i*410
    im.paste(shot,(x,70)); d.text((x,20),name,font=font,fill='#155C49')
im.save(A/'Основные макеты.png')

im=Image.new('RGB',(1640,890),'white');d=ImageDraw.Draw(im)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',30)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
labels=['Вход','Поиск','Парковка\nи места','Подтверждение','Детали брони','Диалог отмены','Отменённая\nбронь','Мои брони','Профиль']
positions=[(35+i*320,80) for i in range(5)]+[(1315-i*320,340) for i in range(4)]
def arrow(a,b):
    d.line([a,b],fill='#155C49',width=5)
    x,y=b;dx,dy=b[0]-a[0],b[1]-a[1]
    if abs(dx)>abs(dy):
        sign=1 if dx>0 else -1;d.polygon([(x,y),(x-sign*17,y-9),(x-sign*17,y+9)],fill='#155C49')
    else:d.polygon([(x,y),(x-9,y-17),(x+9,y-17)],fill='#155C49')
for i,((x,y),label) in enumerate(zip(positions,labels)):
    d.rounded_rectangle((x,y,x+280,y+130),radius=14,fill='#F5F6F0',outline='#155C49',width=3)
    d.multiline_text((x+140,y+65),label,font=font,fill='#18221C',anchor='mm',align='center',spacing=8)
    if i<4:arrow((x+280,y+65),(x+320,y+65))
    elif i==4:arrow((x+140,y+130),(x+140,340))
    elif i<8:arrow((x,y+65),(x-40,y+65))
for i,t in enumerate(['Вход и регистрация связаны между собой; регистрация открывает поиск.',
                       'История, пустой поиск, ошибка, загрузка и выбор интервала возвращают к поиску.',
                       'Конфликт возвращает к местам. Профиль переключается между светлой и тёмной темами.',
                       'Показан демонстрационный маршрут Figma. Поля и данные в макетах статические.']):
    d.text((35,550+i*74),t,font=small,fill='#526458')
im.save(A/'Переходы прототипа.png')

md=R/'docs/coursework/02-проектирование.md'
s=md.read_text(encoding='utf-8')
old='В качестве иллюстраций используются фактические экраны успешного инструментального прогона. Они позволяют сопоставить структуру интерфейса с реализованными функциями. Полный комплект приведён в приложении.\n\n![Рисунок 2 — Поиск парковок в приложении](screenshots/02-search.png)'
new='''### 2.2.5 Макеты и демонстрационный прототип Figma

19 ноября 2026 года подготовлен файл Parkly в Figma: 32 редактируемых экрана размером 360 × 800, по 16 состояний в светлой и тёмной темах. Макеты охватывают вход, регистрацию, поиск, выбор интервала и места, подтверждение, детали и отмену брони, список броней, профиль, историю, загрузку, пустой ответ, сетевую ошибку и конфликт места. Для основных действий используются зелёный цвет и контрастные подписи, а тёмная тема сохраняет структуру и смысл элементов.

![Рисунок 2 — Основные макеты Parkly в Figma](figma/Основные макеты.png)

Между экранами настроены 36 переходов. Демонстрация основного маршрута проходит от входа через поиск, выбор места и подтверждение к деталям брони, затем показывает подтверждение отмены, отменённую запись, список и профиль. Формы входа и регистрации связаны взаимными ссылками. Профиль позволяет перейти к варианту другой темы. Дополнительные состояния возвращают к поиску либо выбору места.

![Рисунок 3 — Переходы демонстрационного прототипа Figma](figma/Переходы прототипа.png)

Прототип предназначен для просмотра структуры и переходов. Поля демонстрационные, серверная авторизация не выполняется, а данные отдельных состояний не синхронизируются. В основном маршруте переход запускается нажатием на область экрана, а ссылки между входом и регистрацией имеют отдельные интерактивные области. Проверка действующих API, базы данных и Android-клиента описана в третьей главе; фактические скриншоты приложения приведены в приложении А.

Файл макетов: https://www.figma.com/design/RFzTx1e3DEMdPogUC5KrQ1/Parkly

Интерактивный прототип: https://www.figma.com/proto/RFzTx1e3DEMdPogUC5KrQ1/Parkly?node-id=4-14&starting-point-node-id=4%3A14

Редактируемая локальная копия сохранена в docs/figma/Parkly.fig. Изображения в данном подразделе экспортированы из Figma 19 ноября 2026 года.'''
if old in s:s=s.replace(old,new)
md.write_text(s,encoding='utf-8')
b=R/'scripts/build_coursework.py';s=b.read_text(encoding='utf-8');s=s.replace("('Интерфейс показан' if 'screenshots' in m[2] else 'Схема представлена')","('Макеты показаны' if 'Основные макеты' in m[2] else 'Интерфейс показан' if 'screenshots' in m[2] else 'Схема представлена')")
b.write_text(s,encoding='utf-8')
for name in ['Вход — Figma.png','Выбор места — Figma.png','Тёмный профиль — Figma.png','Основные макеты.png','Переходы прототипа.png']:
    shutil.copy2(A/name,R/'output/figma'/name)
f=R/'docs/Figma.md';s=f.read_text(encoding='utf-8');s=re.sub(r'Записка, презентация и протокол[^\n]*','Записка и презентация дополнены выбранными макетами и схемой переходов 19 ноября 2026 года. Протокол проверки приложения сохраняет дату 17 ноября 2026 года.',s);f.write_text(s,encoding='utf-8')
shutil.copy2(f,R/'output/figma/Описание макетов.md')
with zipfile.ZipFile(R/'output/Parkly-Figma.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in (R/'output/figma').iterdir():z.write(p,p.name)
print('Figma assets and chapter updated')
