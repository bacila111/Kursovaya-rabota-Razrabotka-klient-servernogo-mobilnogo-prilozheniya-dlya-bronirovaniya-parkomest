"""Sixteen Parkly figures matching the diagram inventory of the supplied example."""
from pathlib import Path
import os
from html import escape
import math, json, subprocess, zipfile, shutil
import xml.etree.ElementTree as ET
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter

R=Path(__file__).resolve().parents[1]
OUT=R/'docs/diagrams/reference-set'; OUT.mkdir(parents=True,exist_ok=True)
DELIVERY=R/'output/diagrams';DELIVERY.mkdir(parents=True,exist_ok=True)
POP=os.environ.get("PDFTOPPM", "pdftoppm")
pdfmetrics.registerFont(TTFont('Arial','C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold','C:/Windows/Fonts/arialbd.ttf'))
INK='#17212B';BLUE='#42669B';PALE='#EEF3FA';GRID='#EEF0F3';GRAY='#56616F'
catalog=[]

class Figure:
    def __init__(self,num,stem,title,w=1600,h=950,reference_page=None):
        self.num,self.stem,self.title,self.w,self.h=num,f'{num:02}-{stem}',title,w,h
        self.svg=[];self.nodes=[];self.edges=[];self.ids={};self.serial=0
        self.c=Canvas(str(OUT/(self.stem+'.pdf')),pagesize=(w,h));self.c.setTitle(f'Parkly. Рисунок {num}. {title}')
        self.rect(0,0,w,h,'#FFFFFF','none')
        catalog.append({'number':num,'title':title,'stem':self.stem,'reference_page':reference_page})
    def color(self,s):return __import__('reportlab.lib.colors',fromlist=['HexColor']).HexColor(s)
    def rect(self,x,y,w,h,fill='#FFFFFF',stroke=INK,r=0,dash=False):
        self.c.setFillColor(self.color(fill));self.c.setStrokeColor(self.color(stroke if stroke!='none' else fill));self.c.setLineWidth(1.7);self.c.setDash(7,5) if dash else self.c.setDash()
        if r:self.c.roundRect(x,self.h-y-h,w,h,r,fill=1,stroke=int(stroke!='none'))
        else:self.c.rect(x,self.h-y-h,w,h,fill=1,stroke=int(stroke!='none'))
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.7"'+(' stroke-dasharray="7 5"' if dash else '')+'/>')
    def text(self,x,y,s,size=23,bold=False,center=False,color=INK):
        self.c.setFillColor(self.color(color));self.c.setFont('Arial-Bold' if bold else 'Arial',size)
        for i,line in enumerate(s.split('\n')):
            yy=y+i*size*1.3;by=self.h-yy-size
            (self.c.drawCentredString if center else self.c.drawString)(x,by,line)
            self.svg.append(f'<text x="{x}" y="{yy+size}" font-family="Arial" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{"middle" if center else "start"}">{escape(line)}</text>')
    def wrap(self,s,w,size,bold=False):
        lines=[];font='Arial-Bold' if bold else 'Arial'
        for paragraph in s.split('\n'):
            line=''
            for word in paragraph.split(' '):
                test=(line+' '+word).strip()
                if pdfmetrics.stringWidth(test,font,size)>w and line:lines.append(line);line=word
                else:line=test
            lines.append(line)
        return lines
    def label(self,x,y,w,h,s,size=23,bold=False,color=INK):
        lines=self.wrap(s,w-24,size,bold)
        assert len(lines)*size*1.3<=h-12,(self.stem,s,'text overflows',h)
        for ln in lines:assert pdfmetrics.stringWidth(ln,'Arial-Bold' if bold else 'Arial',size)<=w-14,(s,ln)
        self.text(x+w/2,y+(h-len(lines)*size*1.3)/2,'\n'.join(lines),size,bold,True,color)
    def node(self,key,x,y,w,h,s,kind='box',fill='#FFFFFF',size=23,bold=False):
        if s:
            while size>18:
                lines=self.wrap(s,w-28,size,bold)
                if len(lines)*size*1.3<=h-(68 if kind=='db' else 26) and all(pdfmetrics.stringWidth(v,'Arial-Bold' if bold else 'Arial',size)<=w-18 for v in lines):break
                size-=1
        self.ids[key]=(x,y,w,h);self.nodes.append((key,x,y,w,h,s,kind,fill,size,bold))
        if kind in ('ellipse','start','end'):
            self.c.setFillColor(self.color(fill));self.c.setStrokeColor(self.color('#37936D' if kind=='start' else '#B04444' if kind=='end' else INK));self.c.setLineWidth(3 if kind=='end' else 1.8);self.c.setDash();self.c.ellipse(x,self.h-y-h,x+w,self.h-y,fill=1,stroke=1)
            self.svg.append(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="{"#37936D" if kind=="start" else "#B04444" if kind=="end" else INK}" stroke-width="{3 if kind=='end' else 1.8}"/>')
        elif kind=='diamond':
            pts=[(x+w/2,y),(x+w,y+h/2),(x+w/2,y+h),(x,y+h/2)]
            self.poly(pts,fill,'#B7832F')
        elif kind=='db':
            self.rect(x,y+20,w,h-40,fill);self.c.setFillColor(self.color(fill));self.c.ellipse(x,self.h-y-40,x+w,self.h-y,fill=1,stroke=1)
            self.svg.append(f'<ellipse cx="{x+w/2}" cy="{y+20}" rx="{w/2}" ry="20" fill="{fill}" stroke="{INK}"/>')
            self.path([(x,y+h-20),(x+w/2,y+h),(x+w,y+h-20)],False)
        else:self.rect(x,y,w,h,fill,BLUE if kind in ('user','service') else INK,14 if kind in ('round','user','service') else 0)
        if kind in ('user','service'):
            cx,cy=x+10,y+16
            self.c.setFillColor(self.color(fill));self.c.setStrokeColor(self.color(BLUE));self.c.setLineWidth(1)
            radius=3 if kind=='user' else 5
            self.c.circle(cx,self.h-cy,radius,fill=1,stroke=1);self.svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{radius}" ry="{radius}" fill="{fill}" stroke="{BLUE}"/>')
            if kind=='user':
                for pts in [[(cx,cy+3),(cx,cy+12)],[(cx-5,cy+7),(cx+5,cy+7)],[(cx,cy+12),(cx-4,cy+17)],[(cx,cy+12),(cx+4,cy+17)]]:self.path(pts,False)
            else:
                for angle in range(0,360,45):
                    a=math.radians(angle);self.path([(cx+4*math.cos(a),cy+4*math.sin(a)),(cx+6*math.cos(a),cy+6*math.sin(a))],False)
        if s:self.label(x+2,y+(40 if kind=='db' else 7),w-4,h-(54 if kind=='db' else 14),s,size,bold)
        return key
    def poly(self,pts,fill,stroke):
        self.c.setFillColor(self.color(fill));self.c.setStrokeColor(self.color(stroke));p=self.c.beginPath();p.moveTo(pts[0][0],self.h-pts[0][1])
        for x,y in pts[1:]:p.lineTo(x,self.h-y)
        p.close();self.c.drawPath(p,fill=1,stroke=1);self.svg.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in pts)+f'" fill="{fill}" stroke="{stroke}"/>')
    def anchor(self,key,side):
        x,y,w,h=self.ids[key];return {'l':(x,y+h/2),'r':(x+w,y+h/2),'t':(x+w/2,y),'b':(x+w/2,y+h)}[side]
    def path(self,pts,arrow=True,dash=False,openarrow=False):
        self.c.setStrokeColor(self.color(INK));self.c.setLineWidth(1.7);self.c.setDash(7,5) if dash else self.c.setDash()
        p=self.c.beginPath();p.moveTo(pts[0][0],self.h-pts[0][1])
        for x,y in pts[1:]:p.lineTo(x,self.h-y)
        self.c.drawPath(p);self.svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{INK}" stroke-width="1.7"'+(' stroke-dasharray="7 5"' if dash else '')+'/>')
        if arrow:
            x,y=pts[-1];a=math.atan2(y-pts[-2][1],x-pts[-2][0]);wing=[(x-12*math.cos(a+d),y-12*math.sin(a+d)) for d in (-.43,.43)]
            self.c.setDash();self.poly([wing[0],(x,y),wing[1]],'#FFFFFF' if openarrow else INK,INK)
    def edge(self,a,b,aside='r',bside='l',via=None,label=None,at=None,dash=False,arrow=True):
        pts=[self.anchor(a,aside)]+(via or [])+[self.anchor(b,bside)]
        self.path(pts,arrow,dash,dash);self.edges.append((a,b,aside,bside,via or [],label,dash,arrow))
        if label:
            if at is None:at=((pts[0][0]+pts[-1][0])/2,(pts[0][1]+pts[-1][1])/2-30)
            lines=self.wrap(label,320,19);tw=max(pdfmetrics.stringWidth(v,'Arial',19) for v in lines)+16
            self.rect(at[0]-tw/2,at[1]-3,tw,len(lines)*25+7,'#FFFFFF','none');self.text(at[0],at[1],'\n'.join(lines),19,center=True)
    def person(self,key,x,y,w=270,h=250,text='Водитель\n[Пользователь]\nИщет парковку и управляет бронями'):
        self.ids[key]=(x,y,w,h);self.nodes.append((key,x,y,w,h,text,'person','#FFFFFF',23,False))
        self.c.setStrokeColor(self.color(INK));self.c.setFillColor(self.color('#FFFFFF'));self.c.ellipse(x+w*.33,self.h-y-85,x+w*.67,self.h-y-5,fill=1,stroke=1)
        self.svg.append(f'<ellipse cx="{x+w/2}" cy="{y+45}" rx="{w*.17}" ry="40" fill="white" stroke="{INK}"/>')
        self.rect(x,y+95,w,h-95,'#FFFFFF',INK,30);self.label(x,y+100,w,h-105,text,23)
    def actor(self,key,x,y,w,h,text):
        cx=x+w/2;cy=y+38
        self.ids[key]=(cx-55,y+75,110,40)
        self.c.setFillColor(self.color('#FFFFFF'));self.c.setStrokeColor(self.color(INK));self.c.circle(cx,self.h-cy,25,fill=1,stroke=1)
        self.svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="25" ry="25" fill="white" stroke="{INK}"/>')
        for pts in [[(cx,y+63),(cx,y+145)],[(cx-55,y+95),(cx+55,y+95)],[(cx,y+145),(cx-45,y+195)],[(cx,y+145),(cx+45,y+195)]]:self.path(pts,False)
        self.text(cx,y+205,text,23,center=True)
    def note(self,s,y=None):pass  # Explanations belong in the report, outside the figure.
    def save(self):
        self.c.save()
        # Tight vector bounds with a small white margin, shared by PDF and SVG.
        bounds=[]
        for el in ET.fromstring('<svg>'+''.join(self.svg[1:])+'</svg>'):
            a=el.attrib
            if el.tag=='rect':
                x,y,w,h=map(float,(a['x'],a['y'],a['width'],a['height']))
            elif el.tag=='ellipse':
                rx,ry=float(a['rx']),float(a['ry']);x,y=float(a['cx'])-rx,float(a['cy'])-ry;w,h=2*rx,2*ry
            elif el.tag=='text':
                size=float(a['font-size']);w=pdfmetrics.stringWidth(el.text or '', 'Arial-Bold' if a['font-weight']=='700' else 'Arial',size)
                x=float(a['x'])-(w/2 if a['text-anchor']=='middle' else 0);y=float(a['y'])-size;h=size*1.3
            else:
                pts=[tuple(map(float,p.split(','))) for p in a['points'].split()]
                x=min(p[0] for p in pts);y=min(p[1] for p in pts);w=max(p[0] for p in pts)-x;h=max(p[1] for p in pts)-y
            bounds.append((x,y,x+w,y+h))
        left=max(0,min(b[0] for b in bounds)-24);top=max(0,min(b[1] for b in bounds)-24)
        right=min(self.w,max(b[2] for b in bounds)+24);bottom=min(self.h,max(b[3] for b in bounds)+24)
        self.crop=(left,top,right,bottom)
        page=PdfReader(OUT/(self.stem+'.pdf')).pages[0]
        page.mediabox.lower_left=(left,self.h-bottom);page.mediabox.upper_right=(right,self.h-top)
        writer=PdfWriter();writer.add_page(page);writer.add_metadata({'/Title':self.title})
        with open(OUT/(self.stem+'.pdf'),'wb') as stream:writer.write(stream)
        (OUT/(self.stem+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{right-left}" height="{bottom-top}" viewBox="{left} {top} {right-left} {bottom-top}">'+''.join(self.svg)+'</svg>',encoding='utf-8')
        self.save_drawio()
        subprocess.run([POP,'-scale-to','2200','-singlefile','-png',str(OUT/(self.stem+'.pdf')),str(OUT/self.stem)],check=True,capture_output=True)
    def save_drawio(self):
        left,top,right,bottom=self.crop
        root=ET.Element('mxfile',host='app.diagrams.net');di=ET.SubElement(root,'diagram',name=self.title,id=self.stem);model=ET.SubElement(di,'mxGraphModel',grid='1',gridSize='10',page='1',pageWidth=str(right-left),pageHeight=str(bottom-top));rt=ET.SubElement(model,'root');ET.SubElement(rt,'mxCell',id='0');ET.SubElement(rt,'mxCell',id='1',parent='0')
        def vertex(key,x,y,w,h,value,style):
            if key=='v0':x,y,w,h=left,top,right-left,bottom-top
            c=ET.SubElement(rt,'mxCell',id=key,value=value,style=style,vertex='1',parent='1');ET.SubElement(c,'mxGeometry',x=str(x-left),y=str(y-top),width=str(w),height=str(h),**{'as':'geometry'})
        # Export every vector primitive, including lanes, Gantt bars, labels and lifelines.
        # All are native editable cells; there is no embedded full-diagram bitmap.
        svg=ET.fromstring('<svg>'+''.join(self.svg)+'</svg>')
        for i,el in enumerate(svg):
            a=el.attrib;key=f'v{i}';tag=el.tag
            common=f'html=0;strokeColor={a.get("stroke","none")};fillColor={a.get("fill","none")};strokeWidth={a.get("stroke-width","1.7")};dashed={int("stroke-dasharray" in a)};'
            if tag=='rect':vertex(key,float(a['x']),float(a['y']),float(a['width']),float(a['height']),'',common+f'rounded={int(float(a.get("rx",0))>0)};arcSize=12;')
            elif tag=='ellipse':vertex(key,float(a['cx'])-float(a['rx']),float(a['cy'])-float(a['ry']),float(a['rx'])*2,float(a['ry'])*2,'',common+'ellipse;')
            elif tag=='text':
                size=float(a['font-size']);bold=a.get('font-weight')=='700';value=el.text or '';width=max(10,pdfmetrics.stringWidth(value,'Arial-Bold' if bold else 'Arial',size)+6);x=float(a['x'])-(width/2 if a.get('text-anchor')=='middle' else 0);y=float(a['y'])-size
                vertex(key,x,y,width,size*1.3,value,f'text;html=0;whiteSpace=nowrap;align=left;verticalAlign=top;spacing=0;fontFamily=Arial;fontSize={size};fontColor={a.get("fill",INK)};fontStyle={int(bold)};')
            elif tag in ('polyline','polygon'):
                pts=[tuple(map(float,p.split(','))) for p in a['points'].split()]
                if tag=='polygon':
                    # Preserve arbitrary polygons as editable draw.io stencil geometry.
                    import base64,zlib
                    from urllib.parse import quote
                    minx=min(x for x,y in pts);miny=min(y for x,y in pts);w=max(x for x,y in pts)-minx;h=max(y for x,y in pts)-miny
                    if not w or not h:continue
                    st=ET.Element('shape',w=str(w),h=str(h),aspect='variable',strokewidth='inherit');fg=ET.SubElement(st,'foreground');pa=ET.SubElement(fg,'path')
                    ET.SubElement(pa,'move',x=str(pts[0][0]-minx),y=str(pts[0][1]-miny))
                    for x,y in pts[1:]:ET.SubElement(pa,'line',x=str(x-minx),y=str(y-miny))
                    ET.SubElement(pa,'close');ET.SubElement(fg,'fillstroke')
                    raw=quote(ET.tostring(st,encoding='unicode'),safe="~()*!.'-").encode();enc=base64.b64encode(zlib.compress(raw)[2:-4]).decode()
                    vertex(key,minx,miny,w,h,'',common+f'shape=stencil({enc});')
                else:
                    c=ET.SubElement(rt,'mxCell',id=key,value='',style=common+'endArrow=none;startArrow=none;rounded=0;',edge='1',parent='1');g=ET.SubElement(c,'mxGeometry',relative='1',**{'as':'geometry'});ET.SubElement(g,'mxPoint',x=str(pts[0][0]-left),y=str(pts[0][1]-top),**{'as':'sourcePoint'});ET.SubElement(g,'mxPoint',x=str(pts[-1][0]-left),y=str(pts[-1][1]-top),**{'as':'targetPoint'});arr=ET.SubElement(g,'Array',**{'as':'points'})
                    for x,y in pts[1:-1]:ET.SubElement(arr,'mxPoint',x=str(x-left),y=str(y-top))
        ET.ElementTree(root).write(OUT/(self.stem+'.drawio'),encoding='utf-8',xml_declaration=True)

def lanes(f,top='Водитель',bottom='Parkly: клиент, сервер и БД'):
    f.rect(40,110,1520,610,'#FFFFFF','#B9C9DF');f.path([(40,390),(1560,390)],False)
    f.text(60,125,top,21,True,color=BLUE);f.text(60,680,bottom,21,True,color=BLUE)
    f.note('Человечек: пользовательская задача. Шестерёнка: сервисная задача. Ромб X: исключающий шлюз.')

# 1-3. BPMN TO-BE: two parts of the principal process and catalog preparation.
f=Figure(1,'bpmn-booking','TO-BE: поиск и создание брони, часть 1',1600,850,6);lanes(f)
f.node('start',75,235,38,38,'','start',fill='#E6F4EC')
f.node('auth',155,205,225,100,'Войти или зарегистрироваться','user',PALE,size=20)
f.node('query',440,205,235,100,'Указать запрос и интервал','user',PALE)
f.node('search',440,475,235,110,'Проверить время и найти парковки','service',PALE)
f.node('pick',760,205,235,100,'Открыть выбранную парковку','user',PALE)
f.node('spaces',760,475,235,110,'Получить доступность мест','service',PALE)
f.node('confirm',1075,205,235,100,'Выбрать место; проверить и подтвердить','user',PALE)
f.node('save',1075,475,235,110,'Проверить JWT и время; записать бронь','service',PALE)
f.node('result',1390,493,70,70,'X','diamond',fill='#FFF8E8')
f.node('end',1495,235,38,38,'','end',fill='#FCECEC')
for a,b in [('start','auth'),('auth','query')]:f.edge(a,b)
f.edge('query','search','b','t');f.edge('search','pick','r','l',via=[(715,530),(715,255)]);f.edge('pick','spaces','b','t');f.edge('spaces','confirm','r','l',via=[(1035,530),(1035,255)]);f.edge('confirm','save','b','t');f.edge('save','result')
f.edge('result','end','t','b',via=[(1425,350),(1514,350)],label='201: бронь создана',at=(1400,325))
f.edge('result','spaces','b','b',via=[(1425,650),(877.5,650)],label='409: обновить места',at=(1150,650))
f.save()

f=Figure(2,'bpmn-cancel','TO-BE: просмотр и отмена брони, часть 2',1600,850,6);lanes(f)
f.node('start',80,240,38,38,'','start',fill='#E6F4EC');f.node('open',160,205,235,110,'Открыть собственную бронь','user',PALE)
f.node('get',160,485,235,105,'Проверить владельца и получить детали','service',PALE)
f.node('cancel',480,205,235,110,'Запросить и подтвердить отмену','user',PALE)
f.node('check',480,485,235,105,'Заблокировать запись; проверить статус и начало','service',PALE,size=22)
f.node('gate',815,502,70,70,'X','diamond',fill='#FFF8E8')
f.node('update',975,475,265,115,'Установить CANCELLED и сохранить время отмены','service',PALE,size=22)
f.node('show',1300,205,225,110,'Увидеть отменённую бронь','user',PALE)
f.node('refuse',975,615,265,75,'Показать отказ 404 / 409','service',PALE,size=21)
f.node('end',1392,505,42,42,'','end',fill='#FCECEC')
f.edge('start','open');f.edge('open','get','b','t');f.edge('get','cancel','r','l',via=[(425,537.5),(425,260)]);f.edge('cancel','check','b','t');f.edge('check','gate');f.edge('gate','update',label='Можно',at=(930,495));f.edge('gate','refuse','b','l',via=[(850,653)],label='Нельзя',at=(850,610));f.edge('update','show','t','l',via=[(1107.5,260)]);f.edge('show','end','b','t');f.edge('refuse','end','r','b',via=[(1413,653)])
f.save()

f=Figure(3,'bpmn-catalog','TO-BE: подготовка учебного каталога',1600,850,7);lanes(f,'Разработчик / оператор развёртывания','Миграции Flyway и PostgreSQL')
f.node('start',80,245,38,38,'','start',fill='#E6F4EC');f.node('sql',155,205,260,110,'Подготовить миграции: парковки, тарифы и места','user',PALE,size=22)
f.node('run',500,205,235,110,'Запустить сервер Parkly','user',PALE)
f.node('validate',500,480,235,110,'Проверить версии и контрольные суммы','service',PALE,size=22)
f.node('gate',825,498,70,70,'X','diamond',fill='#FFF8E8')
f.node('apply',1000,470,250,120,'Применить V1–V3; создать 4 парковки и 48 мест','service',PALE,size=22)
f.node('ready',1315,470,220,120,'Запустить API; каталог доступен для поиска','service',PALE,size=22)
f.node('fix',795,205,285,110,'Исправить миграцию / окружение','user',PALE,size=22)
f.node('end',1410,650,40,40,'','end',fill='#FCECEC')
f.edge('start','sql');f.edge('sql','run');f.edge('run','validate','b','t');f.edge('validate','gate');f.edge('gate','apply',label='Корректно',at=(946,485));f.edge('apply','ready');f.edge('ready','end','b','t');f.edge('gate','fix','t','b',via=[(860,350),(937,350)],label='Ошибка',at=(860,365));f.edge('fix','run','t','t',via=[(937,175),(617,175)])
f.note('Административного экрана в приложении нет. Изменения каталога выполняются SQL-миграциями.',735);f.save()

# 4-6. Nine-stage, 27-task planned Gantt; dates intentionally not fabricated.
stages=[
 ('Анализ предметной области',['Изучение задачи и аналогов','Моделирование процессов TO-BE','Определение требований']),
 ('Проектирование системы',['Разработка функциональной модели','Проектирование архитектуры, БД и API','Разработка макетов интерфейса']),
 ('Настройка инфраструктуры',['Настройка проекта и модулей','Настройка PostgreSQL и миграций','Разработка сервера и моделей данных']),
 ('Авторизация и профиль',['Реализация авторизации','Разработка форм входа и регистрации','Разработка профиля и смены темы']),
 ('Каталог и поиск',['Подготовка каталога парковок','Реализация поиска и доступности мест','Разработка истории поиска']),
 ('Бронирование мест',['Разработка выбора и подтверждения','Реализация расчёта стоимости','Защита от пересечения бронирований']),
 ('Управление бронированиями',['Разработка списка и деталей брони','Реализация отмены бронирования','Обработка конфликтов и ошибок сети']),
 ('Тестирование',['Модульное тестирование','Интеграционное тестирование','Проверка интерфейса и исправления']),
 ('Подготовка к защите',['Оформление пояснительной записки','Подготовка презентации','Проверка сборки и демонстрации'])]
durations=[(2,2,1),(1,2,2),(1,2,2),(2,2,1),(1,3,1),(2,1,2),(2,2,1),(1,2,2),(3,1,1)]
gantt_labels=[
    ['Задача и аналоги','Процессы TO-BE','Требования'],
    ['Функциональная модель','Архитектура, БД и API','Макеты интерфейса'],
    ['Проект и модули','PostgreSQL и миграции','Сервер и модели данных'],
    ['Авторизация','Вход и регистрация','Профиль и тема'],
    ['Каталог парковок','Поиск и доступность','История поиска'],
    ['Выбор и подтверждение','Расчёт стоимости','Защита интервалов'],
    ['Список и детали брони','Отмена бронирования','Конфликты и ошибки сети'],
    ['Модульные тесты','Интеграционные тесты','Интерфейс и исправления'],
    ['Пояснительная записка','Презентация','Сборка и демонстрация'],
]
for part in range(3):
    f=Figure(4+part,f'gantt-{part+1}',f'Диаграмма Ганта, часть {part+1}',1800,680,15)
    x0=900;unit=56;left=30;right=1740;top=116;row=42;bottom=top+12*row
    columns=[left,110,650,770,x0,right]
    # A two-level time scale and the same aligned table on all three sheets.
    f.rect(left,30,right-left,bottom-30,'#FFFFFF','#CCD1D5')
    f.rect(left,30,x0-left,top-30,'#F1F2F3','none')
    for label,a,b in [('№',left,110),('Наименование работы',110,650),('Дни',650,770),('Предш.',770,x0)]:
        f.label(a,30,b-a,top-30,label,21,True)
    for week in range(3):
        xx=x0+week*5*unit
        f.rect(xx,30,5*unit,43,'#E7EAEC','#CCD1D5')
        f.label(xx,30,5*unit,43,f'Неделя {part*3+week+1}',21,True)
        for day in range(5):
            f.rect(xx+day*unit,73,unit,43,'#F7F8F9','#CCD1D5')
            f.label(xx+day*unit,73,unit,43,str(part*15+week*5+day+1),19)
    for r in range(12):
        yy=top+r*row
        fill='#EDEFF1' if r%4==0 else '#FFFFFF' if r%2 else '#F8F9FA'
        f.rect(left,yy,right-left,row,fill,'none')
        f.rect(left,yy+row-0.7,right-left,0.7,'#DDE0E3','none')
    for xx in columns[1:-1]:f.rect(xx,30,0.8,bottom-30,'#CCD1D5','none')
    for day in range(16):
        f.rect(x0+day*unit,top,1.3 if day%5==0 else 0.6,bottom-top,'#B8BFC5' if day%5==0 else '#E0E4E7','none')
    bars=[];chart_labels=[]
    for group in range(3):
        stage_index=part*3+group;name,tasks=stages[stage_index];base=top+group*4*row
        f.label(left,base,80,row,str(stage_index+1),20,True)
        f.text(122,base+7,name,21,True)
        f.label(650,base,120,row,'5',20,True)
        sx=x0+group*5*unit+3;ex=x0+(group+1)*5*unit-3;sy=base+17
        f.rect(sx,sy,ex-sx,7,INK,'none')
        f.poly([(sx,sy),(sx+8,sy),(sx,sy+17)],INK,INK)
        f.poly([(ex,sy),(ex-8,sy),(ex,sy+17)],INK,INK)
        chart_labels.append((sx,ex,base,name,True,'#EDEFF1'))
        offset=0
        for j,(task,duration) in enumerate(zip(tasks,durations[stage_index])):
            yy=base+(j+1)*row;ident=f'{stage_index+1}.{j+1}'
            predecessor=f'{stage_index+1}.{j}' if j else (f'{stage_index}.3' if stage_index else '—')
            f.label(left,yy,80,row,ident,19)
            f.text(136,yy+8,task,20)
            f.label(650,yy,120,row,str(duration),20)
            f.label(770,yy,130,row,predecessor,19)
            xx=x0+(group*5+offset)*unit
            bars.append((xx+3,yy+12,xx+duration*unit-3,yy+30))
            fill='#FFFFFF' if (group*4+j+1)%2 else '#F8F9FA'
            chart_labels.append((xx+3,xx+duration*unit-3,yy,gantt_labels[stage_index][j],False,fill))
            offset+=duration
    # Finish-to-start links are drawn before bars so arrowheads remain unobtrusive.
    for first,second in zip(bars,bars[1:]):
        x1,y1=first[2],(first[1]+first[3])/2;x2,y2=second[0],(second[1]+second[3])/2
        f.path([(x1,y1),(x1+8,y1),(x1+8,y2-15),(x2+5,y2-15),(x2+5,y2-9)],True)
    for x1,y1,x2,y2 in bars:f.rect(x1,y1,x2-x1,y2-y1,'#589465','#3E7549',2)
    for x1,x2,yy,label,bold,fill in chart_labels:
        size=18;width=pdfmetrics.stringWidth(label,'Arial-Bold' if bold else 'Arial',size)
        label_x=x2+18 if x2+18+width<=right-8 else x1-18-width
        assert label_x>=x0+8 and label_x+width<=right-8,(label,label_x,width)
        f.rect(label_x-3,yy+8,width+6,25,fill,'none')
        f.text(label_x,yy+8,label,size,bold)
    f.save()

# 7-9. C4: context, containers and actual server components.
f=Figure(7,'c4-context','Контекст системы в модели C4',1500,750,17)
f.person('driver',100,230,320,300)
f.node('system',920,250,480,260,'Parkly\n[Программная система]\nПоиск парковок, бронирование места и управление собственными бронями','round',size=28)
f.edge('driver','system',label='Ищет парковку, выбирает время,\nсоздаёт и отменяет бронь',at=(665,310))
f.note('Единственный пользователь мобильного приложения — водитель. Внешние платежи и датчики не подключены.');f.save()

f=Figure(8,'c4-containers','Контейнеры системы в модели C4',1500,1250,18)
f.person('driver',100,105,300,285);f.rect(70,490,1360,640,'#FFFFFF',INK,dash=True);f.text(750,510,'Parkly [Программная система]',25,True,True)
f.node('app',150,640,470,220,'Мобильное приложение\n[Kotlin, Jetpack Compose]\nИнтерфейс водителя, состояние экранов, локальная история и тема',size=25)
f.node('server',900,640,450,220,'Серверное приложение\n[Kotlin, Ktor]\nJWT, проверка правил, SQL-запросы и транзакции',size=25)
f.node('db',560,900,450,210,'База данных\n[PostgreSQL]\nПользователи, парковки, места и брони','db',size=22)
f.edge('driver','app','b','t',via=[(250,450),(385,450)],label='Работает с приложением',at=(370,420))
f.edge('app','server',label='Запросы и ответы\n[HTTP / JSON + Bearer JWT]',at=(750,680))
f.edge('server','db','b','r',via=[(1125,1005)],label='Чтение и запись\n[JDBC / SQL]',at=(1230,940))
f.note('Показана локальная debug-конфигурация: HTTP, порт 8080. Для удалённого размещения требуется HTTPS.',1170);f.save()

f=Figure(9,'c4-components','Компоненты серверного приложения в модели C4',1700,1350,19)
f.node('mobile',80,110,400,170,'Android-клиент\n[Compose / Api]\nОтправляет HTTP-запросы',size=24)
f.node('db',1190,110,410,180,'База данных\n[PostgreSQL]\nЧетыре таблицы и ограничения','db',size=24)
f.rect(50,410,1600,790,'#FFFFFF',INK,dash=True);f.text(850,425,'Серверное приложение [Kotlin / Ktor]',26,True,True)
f.node('routing',100,550,390,210,'HTTP-маршруты и Authentication\n[Application.kt]\nРазбор DTO, JWT, HTTP-ответы',size=24)
f.node('store',650,550,390,210,'Store\n[Database.kt]\nПользователи, каталог, брони; SQL и транзакции',size=24)
f.node('pool',1200,550,390,210,'HikariCP / JDBC\n[Database.kt]\nПул соединений с PostgreSQL',size=24)
f.node('tokens',100,940,300,180,'Tokens / Passwords\n[Application.kt, Domain.kt]\nJWT и PBKDF2',size=22)
f.node('time',580,940,300,180,'TimeSlot\n[Domain.kt]\nИнтервал и цена',size=24)
f.node('status',1040,940,500,180,'StatusPages / ApiError\n[Application.kt / shared]\nПреобразование ошибок в HTTP',size=24)
f.edge('mobile','routing','b','t',label='HTTP / JSON',at=(310,355));f.edge('routing','store',label='Вызывает операции',at=(567,600));f.edge('store','pool',label='Получает соединение',at=(1120,600));f.edge('pool','db','t','b',label='SQL',at=(1450,350))
f.edge('routing','tokens','b','t',via=[(295,850),(250,850)],label='Выдача / проверка',at=(220,825));f.edge('store','tokens','b','r',via=[(845,820),(450,820),(450,1030)],label='Хеширование пароля',at=(650,840));f.edge('store','time','r','t',via=[(1100,655),(1100,880),(730,880)],label='Время и цена',at=(1050,890));f.edge('routing','status','r','t',via=[(560,655),(560,800),(1290,800)],label='Ошибки HTTP',at=(1240,805))
f.note('Операции каталога и бронирования реализованы методами Store; отдельные микросервисы не выделены.',1250);f.save()

# 10. Database table detail with explicit keys and cardinalities.
f=Figure(10,'erd','Логическая модель базы данных',1650,1350,21)
def entity(key,x,y,w,title,fields):
    h=68+len(fields)*43;f.node(key,x,y,w,h,'',fill='#F8FAFD');f.rect(x,y,w,58,'#DDE7F5',BLUE);f.text(x+16,y+14,title,26,True)
    for i,(name,typ) in enumerate(fields):
        yy=y+70+i*43;f.text(x+16,yy,name,21,('PK' in name),color=BLUE if 'FK' in name else INK);f.text(x+w-16,yy,typ,18,center=False,color=GRAY) if False else None
        f.text(x+w-190,yy,typ,18,color=GRAY)
    # Native editable table body in draw.io stays a single multiline node.
    for i,n in enumerate(f.nodes):
        if n[0]==key:f.nodes[i]=(key,x,y,w,h,title+'\n\n'+'\n'.join(a+' : '+b for a,b in fields),'box','#F8FAFD',20,False)
entity('users',80,130,650,'users',[('PK id','BIGINT'),('name','VARCHAR(80)'),('UQ email','VARCHAR(254)'),('password_hash','TEXT'),('created_at','TIMESTAMPTZ')])
entity('lots',920,130,650,'parking_lots',[('PK id','BIGINT'),('name','TEXT'),('address','TEXT'),('description','TEXT'),('hourly_rate','INTEGER'),('is_active','BOOLEAN')])
entity('bookings',80,680,650,'bookings',[('PK id','BIGINT'),('FK user_id','BIGINT'),('FK parking_space_id','BIGINT'),('starts_at','TIMESTAMPTZ'),('ends_at','TIMESTAMPTZ'),('total_price','INTEGER'),('status','VARCHAR(16)'),('created_at','TIMESTAMPTZ'),('cancelled_at','TIMESTAMPTZ')])
entity('spaces',920,730,650,'parking_spaces',[('PK id','BIGINT'),('FK parking_lot_id','BIGINT'),('number','VARCHAR(10)'),('is_active','BOOLEAN')])
f.edge('users','bookings','b','t',arrow=False);f.text(425,430,'1',22);f.text(425,640,'0..N',22)
f.edge('lots','spaces','b','t',arrow=False);f.text(1265,475,'1',22);f.text(1265,690,'0..N',22)
f.edge('spaces','bookings','l','r',via=[(825,850),(825,907.5)],arrow=False);f.text(880,820,'1',22);f.text(750,920,'0..N',22)
f.note('UQ: (parking_lot_id, number). EXCLUDE: одно место + пересечение [starts_at, ends_at) для CONFIRMED.',1200)
f.save()

# 11. Functional hierarchy plus dependency links.
f=Figure(11,'function-tree','Дерево зависимостей функций приложения',1800,1200,23)
f.node('root',700,110,400,100,'Бронирование парковочных мест','round',size=27,bold=True)
groups=[('access','Доступ',['Зарегистрироваться','Войти в систему','Выйти из аккаунта']),('search','Поиск парковок',['Выбрать интервал','Найти парковку','Получить доступность']),('book','Создание брони',['Выбрать место','Проверить цену','Подтвердить бронь']),('manage','Управление бронями',['Получить свои брони','Открыть детали','Отменить будущую бронь']),('local','Локальные настройки',['Просмотреть историю','Очистить историю','Переключить тему'])]
for col,(key,title,children) in enumerate(groups):
    x=55+col*350;f.node(key,x,330,285,95,title,'round',size=25,bold=True);f.edge('root',key,'b','t',via=[(900,265),(x+142.5,265)])
    for j,ch in enumerate(children):
        ck=key+str(j);yy=540+j*150;f.node(ck,x,yy,285,90,ch,'round',size=23);f.edge(key,ck,'l','l',via=[(x-22,377.5),(x-22,yy+45)])
f.edge('search2','book0','r','l',via=[(710,885),(710,585)],label='A',at=(710,735),dash=True)
f.edge('book2','manage1','r','l',via=[(1060,885),(1060,735)],label='B',at=(1060,810),dash=True)
f.text(60,1040,'A — доступные места для выбора. B — созданная бронь для просмотра деталей.',22)
f.note('Сплошные связи: декомпозиция функций. Пунктир: зависимость по данным. Доступ защищённых операций — по JWT.',1120);f.save()

# 12. Use case: actor, include and extend with directions and conditions.
f=Figure(12,'use-case','Диаграмма прецедентов приложения',1650,1600,24)
f.actor('driver',40,200,215,230,'Водитель')
f.rect(320,105,1280,1340,'#FFFFFF',INK);f.text(960,125,'Parkly — бронирование парковочных мест',28,True,True)
uc=[('register',430,230,'Зарегистрироваться'),('login',1070,230,'Войти в систему'),('search',430,440,'Найти парковку'),('interval',1070,440,'Проверить интервал'),('book',430,650,'Создать бронь'),('price',1070,650,'Рассчитать цену'),('list',430,860,'Просмотреть свои брони'),('conflict',1070,860,'Обработать конфликт места'),('cancel',430,1070,'Отменить будущую бронь'),('ownership',1070,1070,'Проверить право отмены'),('history',430,1280,'Просмотреть историю'),('theme',1070,1280,'Переключить тему')]
for key,x,y,title in uc:f.node(key,x,y,390,110,title,'ellipse',size=24)
for key in ['register','search','book','list','cancel','history']:
    yy=f.anchor(key,'l')[1];f.edge('driver',key,'r','l',via=[(290,295),(290,yy)],arrow=False)
for key in ['login','theme']:
    yy=f.anchor(key,'r')[1];f.edge('driver',key,'r','r',via=[(270,295),(270,1480),(1550,1480),(1550,yy)],arrow=False)
f.edge('search','interval',label='«include»',at=(945,455),dash=True)
f.edge('book','price',label='«include»',at=(945,665),dash=True)
f.edge('cancel','ownership',label='«include»',at=(945,1085),dash=True)
f.edge('conflict','book','l','r',via=[(960,915),(960,735)],label='«extend»\n[место занято]',at=(960,810),dash=True)
f.note('Вход — предусловие защищённых операций. Расчёт цены выполняется при создании брони; платежей нет.',1515);f.save()

# 13-15. UML sequence diagrams with return messages, activation and alternative branches.
def sequence(num,stem,title,names,rows,foot,refpage,height=1650,alternatives=None):
    f=Figure(num,stem,title,1600,height,refpage);xs=[115+i*(1370/(len(names)-1)) for i in range(len(names))]
    for i,(x,name) in enumerate(zip(xs,names)):
        f.node(f'p{i}',x-105,115,210,100,name,size=22,bold=True);f.path([(x,215),(x,height-170)],False,True)
    yy=285
    for idx,(a,b,label,ret) in enumerate(rows):
        if a==b:
            x=xs[a];f.path([(x,yy),(x+75,yy),(x+75,yy+45),(x,yy+45)],True,ret)
            f.text(x+85,yy-5,'\n'.join(f.wrap(label,300,20)),20);yy+=160
        else:
            # Narrow adjacent lifelines use two-line labels; long calls use available span.
            x1,x2=xs[a],xs[b];width=abs(x2-x1)-20;lines=f.wrap(label,width,21);th=len(lines)*27
            f.rect((x1+x2)/2-max(pdfmetrics.stringWidth(q,'Arial',21) for q in lines)/2-8,yy-th-12,max(pdfmetrics.stringWidth(q,'Arial',21) for q in lines)+16,th+6,'#FFFFFF','none')
            f.text((x1+x2)/2,yy-th-10,'\n'.join(lines),21,center=True);f.path([(x1,yy),(x2,yy)],True,ret,ret)
            f.edges.append((f'p{a}',f'p{b}','b','b',[(x1,yy),(x2,yy)],label,ret,True));yy+=105
    assert yy<height-100,(stem,yy,height)
    f.note(foot,height-100);f.save()

sequence(13,'sequence-search','Последовательность: поиск и проверка доступности',
 ['Водитель','Android-клиент\nViewModel / Api','Ktor / Store','PostgreSQL'],[
 (0,1,'Задать запрос и интервал; нажать «Найти»',False),(1,2,'GET /parking-lots?query&from&to + JWT',False),(2,2,'Проверить JWT и TimeSlot',False),(2,3,'SELECT парковок; COUNT мест без пересечений',False),(3,2,'Парковки, тарифы, availableSpaces',True),(2,1,'200 OK: List<ParkingDto>',True),(1,0,'Показать результаты поиска',True),(0,1,'Открыть выбранную парковку',False),(1,2,'GET /parking-lots/{id}/spaces + интервал',False),(2,3,'SELECT мест и NOT EXISTS пересечений',False),(3,2,'Номера мест и available',True),(2,1,'200 OK: List<SpaceDto>',True),(1,0,'Показать сетку свободных и занятых мест',True)],
 'Доступность относится к выбранному интервалу; список не удерживает место до подтверждения.',25,1950,
 '401: повторный вход. 400: исправить интервал. Пустой список: отдельное состояние поиска.')

sequence(14,'sequence-booking','Последовательность: создание брони и расчёт цены',
 ['Водитель','Android-клиент','Ktor / Store','TimeSlot','PostgreSQL'],[
 (0,1,'Выбрать место и подтвердить бронь',False),(1,2,'POST /bookings + JWT + BookingRequest',False),(2,3,'parse(startsAt, endsAt, clock)',False),(3,2,'Проверенный интервал',True),(2,4,'BEGIN; SELECT тарифа активного места',False),(4,2,'hourly_rate',True),(2,3,'price(hourlyRate)',False),(3,2,'Минуты × тариф / 60',True),(2,4,'INSERT bookings … RETURNING id; COMMIT',False),(4,2,'id созданной брони',True),(2,4,'SELECT деталей собственной брони',False),(4,2,'Детали записи',True),(2,1,'201 Created: BookingDto',True),(1,0,'Показать подтверждённую бронь',True)],
 'userId берётся из JWT; сервер рассчитывает цену. EXCLUDE защищает запись при конкуренции.',26,2050,
 '23P01 при INSERT: ROLLBACK → HTTP 409. Клиент обновляет места и предлагает выбрать другое.')

sequence(15,'sequence-cancel','Последовательность: отмена собственной брони',
 ['Водитель','Android-клиент','Ktor / Store','PostgreSQL'],[
 (0,1,'Открыть бронь; подтвердить отмену',False),(1,2,'POST /bookings/{id}/cancel + JWT',False),(2,3,'BEGIN; SELECT по id и user_id FOR UPDATE',False),(3,2,'Статус и время начала собственной брони',True),(2,2,'Проверить CONFIRMED и начало в будущем',False),(2,3,"UPDATE status='CANCELLED', cancelled_at; COMMIT",False),(3,2,'Изменение сохранено',True),(2,3,'SELECT обновлённых деталей',False),(3,2,'Обновлённая запись',True),(2,1,'200 OK: BookingDto',True),(1,0,'Показать отмену; обновить список броней',True)],
 'Запись остаётся в истории. CANCELLED не участвует в ограничении пересечения интервалов.',27,1730,
 'Нет собственной записи: 404. Статус изменён или время наступило: 409 и ROLLBACK.')

# 16. User path: real navigation and state branches (not the linear Figma demo).
f=Figure(16,'user-journey','Путь пользователя приложения Parkly',1650,1850,28)
items=[('launch',650,100,350,85,'Запуск приложения'),('login',380,280,330,90,'Вход'),('register',940,280,330,90,'Регистрация'),('search',650,480,350,100,'Поиск парковок'),('spaces',120,740,360,100,'Парковка и выбор места'),('bookings',650,740,350,100,'Мои брони'),('profile',1200,740,350,100,'Профиль'),('confirm',120,960,360,100,'Проверка и подтверждение'),('details',650,1190,350,100,'Детали брони'),('cancel',650,1410,350,100,'Подтверждение отмены'),('cancelled',650,1630,350,100,'Отменённая бронь'),('history',650,970,350,100,'История / очистка истории'),('theme',1200,970,350,100,'Переключить тему'),('logout',1200,1190,350,100,'Выйти из аккаунта')]
for key,x,y,w,h,title in items:f.node(key,x,y,w,h,title,'round',size=26)
f.edge('launch','login','b','t',via=[(825,235),(545,235)]);f.edge('launch','register','b','t',via=[(825,235),(1105,235)]);f.edge('login','search','b','t',via=[(545,420),(825,420)]);f.edge('register','search','b','t',via=[(1105,420),(825,420)])
for key in ['spaces','bookings','profile']:f.edge('search',key,'b','t',via=[(825,660),(f.anchor(key,'t')[0],660)])
f.edge('spaces','confirm','b','t');f.edge('confirm','details','b','l',via=[(300,1240)]);f.edge('bookings','details','r','r',via=[(1080,790),(1080,1240)])
f.edge('search','history','r','r',via=[(1110,530),(1110,1020)]);f.edge('history','search','l','l',via=[(560,1020),(560,530)],label='Повторить поиск',at=(550,895))
f.edge('details','cancel','b','t',label='До начала брони',at=(1010,1330));f.edge('cancel','cancelled','b','t');f.edge('cancelled','bookings','l','l',via=[(540,1680),(540,790)])
f.edge('profile','theme','b','t');f.edge('theme','profile','r','r',via=[(1590,1020),(1590,790)])
f.edge('profile','logout','l','l',via=[(1140,790),(1140,1240)]);f.edge('logout','login','r','l',via=[(1615,1240),(1615,1750),(65,1750),(65,325)])
f.note('Пустой поиск и ошибка возвращают к поиску; конфликт создания возвращает к выбору места.',1770);f.save()

assert len(catalog)==16
all_drawio=ET.Element('mxfile',host='app.diagrams.net')
for item in catalog:
    all_drawio.append(ET.parse(OUT/(item['stem']+'.drawio')).getroot().find('diagram'))
ET.ElementTree(all_drawio).write(OUT/'Все диаграммы Parkly.drawio',encoding='utf-8',xml_declaration=True)
(OUT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
writer=PdfWriter()
for item in catalog:
    writer.append(str(OUT/(item['stem']+'.pdf')),outline_item=f"{item['number']}. {item['title']}")
writer.add_metadata({'/Title':'Parkly — полный комплект диаграмм по образцу','/Author':'Parkly coursework'})
with open(DELIVERY/'Диаграммы Parkly по образцу.pdf','wb') as stream:writer.write(stream)
index=['# Диаграммы Parkly по образцу','', 'Полный состав основных рисунков предоставленного примера: 16 из 16. Приложение Г примера содержит скриншоты экранов, а не дополнительные диаграммы.','', 'Все схемы адаптированы к коду Parkly. Рисунки 4–6 — плановый график на 9 недель (27 подзадач), а не отчёт о фактических датах. Даты и ФИО не выдуманы.','', '| № в примере | Страница примера | Диаграмма Parkly | Файл |','|---|---|---|---|']
for v in catalog:index.append(f"| {v['number']} | {v['reference_page']} | {v['title']} | {v['stem']} |")
index+=['','Каждая диаграмма доступна в PNG, PDF, SVG и draw.io. SVG и PDF сохраняют векторный текст. draw.io содержит редактируемые фигуры, линии и надписи; их можно менять в diagrams.net. BPMN: человечек — пользовательская задача, шестерёнка — сервисная задача, X — исключающий шлюз.','', 'В существующем проекте дополнительно сохранены IDEF0 и диаграмма классов, которые требовались исходной методичкой. Они не исключены из-за отличий примера.','', 'Для диаграмм использованы Application.kt, Database.kt, Domain.kt, AppViewModel.kt, Api.kt, Preferences.kt и SQL-миграции V1–V3. В C4 показан HTTP локальной debug-сборки; для удалённого развёртывания требуется HTTPS.','', 'Границы: нет платежей, физических датчиков занятости, шлагбаума и административного экрана. Каталог готовится миграциями. Доступ к данным и отмене проверяется на сервере; JWT — предусловие защищённых сценариев.','', 'Архив содержит этот индекс, 16 комплектов изображений и редактируемых исходников, общий PDF и скрипт построения.']
(OUT/'Состав и соответствие.md').write_text('\n'.join(index),encoding='utf-8')
shutil.copy2(OUT/'Состав и соответствие.md',DELIVERY/'Состав и соответствие.md')
with zipfile.ZipFile(R/'output/Parkly-диаграммы-по-образцу.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.iterdir()):z.write(p,'Диаграммы/'+p.name)
    z.write(DELIVERY/'Диаграммы Parkly по образцу.pdf','Диаграммы Parkly по образцу.pdf')
    z.write(Path(__file__),'Исходник/build_reference_diagrams.py')
print('Created 16 diagrams in four formats and combined PDF')
