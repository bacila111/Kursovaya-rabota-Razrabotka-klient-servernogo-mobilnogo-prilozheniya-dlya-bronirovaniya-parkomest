from pathlib import Path
import os
from html import escape
import math, subprocess, xml.etree.ElementTree as ET
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs'/'diagrams'; OUT.mkdir(parents=True,exist_ok=True)
POP=os.environ.get("PDFTOPPM", "pdftoppm")
pdfmetrics.registerFont(TTFont('Arial','C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold','C:/Windows/Fonts/arialbd.ttf'))

class Diagram:
    def __init__(self,name,title,w=1200,h=760):
        self.name,self.w,self.h=name,w,h
        self.c=Canvas(str(OUT/(name+'.pdf')),pagesize=(w,h))
        self.c.setTitle(title); self.svg=[]; self.cells=[]; self.n=1
        self.text(40,38,title,30,True)
    def text(self,x,y,s,size=22,bold=False,center=False):
        self.c.setFont('Arial-Bold' if bold else 'Arial',size)
        for i,line in enumerate(s.split('\n')):
            yy=y+i*(size*1.35)
            if center:self.c.drawCentredString(x,self.h-yy-size*.85,line)
            else:self.c.drawString(x,self.h-yy-size*.85,line)
            self.svg.append(f'<text x="{x}" y="{yy+size*.85}" font-family="Arial" font-size="{size}" font-weight="{"bold" if bold else "normal"}" text-anchor="{"middle" if center else "start"}">{escape(line)}</text>')
        width=max(30,max(map(len,s.split('\n')))*size*.58)
        return self.cell(x-width/2 if center else x-2,y-2,width,len(s.split('\n'))*size*1.35,s,f'text;html=0;align={"center" if center else "left"};verticalAlign=top;fontSize={size};fontFamily=Arial;fontStyle={1 if bold else 0};')
    def cell(self,x,y,w,h,value,style):
        self.n+=1; ident=str(self.n)
        self.cells.append((ident,x,y,w,h,value,style));return ident
    def box(self,x,y,w,h,title,body='',ellipse=False):
        self.c.setLineWidth(1.8)
        if ellipse:self.c.ellipse(x,self.h-y-h,x+w,self.h-y)
        else:self.c.rect(x,self.h-y-h,w,h)
        self.svg.append(f'<{"ellipse" if ellipse else "rect"} '+(f'cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}"' if ellipse else f'x="{x}" y="{y}" width="{w}" height="{h}"')+' fill="white" stroke="black" stroke-width="1.8"/>')
        self.cell(x,y,w,h,'','ellipse;whiteSpace=wrap;html=0;fillColor=#ffffff;' if ellipse else 'rounded=0;whiteSpace=wrap;html=0;fillColor=#ffffff;')
        if body:
            self.text(x+w/2,y+14,title,23,True,True)
            self.line(x,y+54,x+w,y+54,arrow=False)
            self.text(x+16,y+70,body,20)
        else:self.text(x+w/2,y+h/2-14,title,22,False,True)
    def line(self,x1,y1,x2,y2,label='',arrow=True):
        self.c.setLineWidth(1.7);self.c.line(x1,self.h-y1,x2,self.h-y2)
        path=f'M{x1},{y1} L{x2},{y2}'
        if arrow:
            a=math.atan2(y2-y1,x2-x1); p=[]
            for d in [-.45,.45]:p.append((x2-13*math.cos(a+d),y2-13*math.sin(a+d)))
            self.c.line(x2,self.h-y2,p[0][0],self.h-p[0][1]);self.c.line(x2,self.h-y2,p[1][0],self.h-p[1][1])
            path+=f' M{p[0][0]},{p[0][1]} L{x2},{y2} L{p[1][0]},{p[1][1]}'
        self.svg.append(f'<path d="{path}" fill="none" stroke="black" stroke-width="1.7"/>')
        self.n+=1
        self.cells.append((str(self.n),x1,y1,x2-x1,y2-y1,'__EDGE__'+label,'endArrow=classic;' if arrow else 'endArrow=none;'))
        if label:self.text((x1+x2)/2+8,(y1+y2)/2-27,label,18)
    def save(self):
        self.c.save()
        (OUT/(self.name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}"><rect width="100%" height="100%" fill="white"/>'+''.join(self.svg)+'</svg>',encoding='utf-8')
        mx=ET.Element('mxfile',host='app.diagrams.net'); dg=ET.SubElement(mx,'diagram',name=self.name,id=self.name); mod=ET.SubElement(dg,'mxGraphModel',dx='1200',dy='800',page='1',pageWidth=str(self.w),pageHeight=str(self.h));rt=ET.SubElement(mod,'root');ET.SubElement(rt,'mxCell',id='0');ET.SubElement(rt,'mxCell',id='1',parent='0')
        for ident,x,y,w,h,value,style in self.cells:
            if value.startswith('__EDGE__'):
                c=ET.SubElement(rt,'mxCell',id=ident,value='',style=style,edge='1',parent='1');g=ET.SubElement(c,'mxGeometry',relative='1',**{'as':'geometry'});ET.SubElement(g,'mxPoint',x=str(x),y=str(y),**{'as':'sourcePoint'});ET.SubElement(g,'mxPoint',x=str(x+w),y=str(y+h),**{'as':'targetPoint'})
            else:
                c=ET.SubElement(rt,'mxCell',id=ident,value=value,style=style,vertex='1',parent='1');ET.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
        ET.ElementTree(mx).write(OUT/(self.name+'.drawio'),encoding='utf-8',xml_declaration=True)
        subprocess.run([POP,'-scale-to','1600','-singlefile','-png',str(OUT/(self.name+'.pdf')),str(OUT/self.name)],check=True,capture_output=True)

d=Diagram('01-use-case','Диаграмма вариантов использования',1200,850)
d.box(320,100,800,690,'')
d.text(720,112,'Система Parkly',24,True,True)
d.c.circle(160,d.h-310,25);d.svg.append('<circle cx="160" cy="310" r="25" fill="none" stroke="black"/>')
for a in [(160,335,160,420),(110,365,210,365),(160,420,110,475),(160,420,210,475)]:d.line(*a,arrow=False)
d.text(160,490,'Водитель',22,False,True)
names=['Регистрация и вход','Поиск парковок','Выбор интервала и места','Создание брони','Просмотр собственных броней','Отмена будущей брони','История поиска и тема']
for i,n in enumerate(names):
    yy=175+i*80;d.box(540,yy,480,60,n,ellipse=True);d.line(215,365,540,yy+30,arrow=False)
d.save()

d=Diagram('02-idef0-context','IDEF0 Контекстная диаграмма A-0')
d.box(370,260,470,220,'Бронировать парковочное\nместо\n\nA0')
d.text(55,285,'Данные пользователя\nЗапрос и интервал',21);d.line(55,370,370,370)
d.text(470,90,'Правила времени и отмены\nОграничения доступа\nЗапрет пересечения броней',21);d.line(600,195,600,260)
d.line(840,370,1130,370);d.text(875,280,'Список мест\nПодтверждение\nили сообщение об ошибке',20)
d.line(600,650,600,480);d.text(340,670,'Android-клиент · Ktor-сервер · PostgreSQL',23)
d.save()

d=Diagram('03-idef0-decomposition','IDEF0 Декомпозиция функции A0',1200,790)
d.box(65,200,235,130,'A1\nПроверить пользователя')
d.box(365,300,235,130,'A2\nНайти парковку и место')
d.box(665,400,235,130,'A3\nСоздать бронь')
d.box(965,500,205,130,'A4\nУправлять бронями')
d.line(20,265,65,265);d.text(20,170,'Учётные данные',18)
d.line(300,265,340,265,arrow=False);d.line(340,265,340,365,arrow=False);d.line(340,365,365,365);d.text(305,235,'Пользователь',17)
d.line(600,365,640,365,arrow=False);d.line(640,365,640,465,arrow=False);d.line(640,465,665,465);d.text(600,335,'Место и интервал',17)
d.line(900,465,940,465,arrow=False);d.line(940,465,940,565,arrow=False);d.line(940,565,965,565);d.text(895,435,'Бронь',17)
d.line(1170,565,1190,565)
d.text(80,92,'Управление: требования доступа, интервалы [начало, конец), ограничения БД',21)
for x,y in [(180,200),(480,300),(780,400),(1070,500)]:d.line(x,145,x,y)
d.text(80,710,'Механизмы: приложение Android, REST API, сервис Store, PostgreSQL',21)
for x,y in [(180,330),(480,430),(780,530),(1070,630)]:d.line(x,680,x,y)
d.save()

d=Diagram('04-classes','Диаграмма основных классов',1200,920)
d.box(35,110,350,225,'AppViewModel','user, query, from, to\nparking, space, bookings\nsearch(), authenticate()\nbook(), cancelBooking()')
d.box(430,110,330,225,'Api','token, HttpClient\nlogin(), register()\nparkings(), spaces()\nbook(), cancel()')
d.box(820,110,340,225,'Store','DataSource, Clock\nregister(), login()\nparkings(), spaces()\nbook(), cancel()')
d.box(35,500,350,190,'Preferences','DataStore\nhistory(), remember()\nclearHistory(), dark()')
d.box(430,500,330,190,'JSON DTO','UserDto, ParkingDto\nSpaceDto, BookingDto\nAuthResponse\nBookingRequest')
d.box(820,500,340,190,'TimeSlot','start: Instant\nend: Instant\nparse(), price()')
d.line(385,220,430,220);d.line(760,220,820,220);d.text(750,175,'REST',18)
d.line(210,335,210,500);d.line(595,335,595,500)
d.line(990,335,990,500)
d.text(90,785,'Клиент: состояние и отображение. Сервер: проверка правил и работа с БД.',23)
d.text(90,830,'Модуль shared определяет контракт обмена; клиент не получает соединение с БД.',21)
d.save()

d=Diagram('05-database','Логическая модель базы данных',1200,960)
d.box(40,110,450,235,'users','PK id: BIGINT\nname: VARCHAR(80)\nUQ email: VARCHAR(254)\npassword_hash: TEXT\ncreated_at: TIMESTAMPTZ')
d.box(690,110,460,235,'parking_lots','PK id: BIGINT\nname, address, description: TEXT\nhourly_rate: INTEGER\nis_active: BOOLEAN')
d.box(690,510,460,235,'parking_spaces','PK id: BIGINT\nFK parking_lot_id: BIGINT\nnumber: VARCHAR(10)\nis_active: BOOLEAN\nUQ (parking_lot_id, number)')
d.box(40,470,480,380,'bookings','PK id: BIGINT\nFK user_id: BIGINT\nFK parking_space_id: BIGINT\nstarts_at, ends_at: TIMESTAMPTZ\ntotal_price: INTEGER\nstatus: VARCHAR(16)\ncreated_at, cancelled_at: TIMESTAMPTZ\nCHECK ends_at > starts_at\nEXCLUDE: место + интервал [)')
d.line(255,345,255,470,label='1 : N')
d.line(920,345,920,510,label='1 : N')
d.line(690,645,520,645,label='1 : N')
d.text(75,900,'CONFIRMED участвует в ограничении пересечений; CANCELLED освобождает интервал.',22)
d.save()

d=Diagram('06-architecture','Архитектура клиент-серверного приложения',1200,700)
d.box(40,205,310,230,'Android-клиент','Jetpack Compose\nViewModel / StateFlow\nKtor Client\nDataStore')
d.box(450,205,310,230,'Сервер Kotlin / Ktor','Маршруты REST\nJWT-аутентификация\nStore и TimeSlot\nJDBC / HikariCP')
d.box(860,205,300,230,'PostgreSQL','Пользователи\nПарковки и места\nБронирования\nМиграции Flyway')
d.line(350,290,450,290);d.text(359,240,'JSON',20)
d.line(450,355,350,355)
d.line(760,290,860,290);d.text(779,240,'SQL',20)
d.line(860,355,760,355)
d.text(80,535,'Сервер определяет пользователя по JWT, вычисляет цену и проверяет правила.',24)
d.text(80,590,'База данных атомарно исключает пересекающиеся подтверждённые брони.',24)
d.save()
print('Generated',len(list(OUT.glob('*.drawio'))),'editable diagrams')
