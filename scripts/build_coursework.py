from pathlib import Path
import re, json
from docx import Document
from docx.shared import Cm, Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'coursework'; OUT.mkdir(parents=True,exist_ok=True)
current_chapter=0
table_counts={};figure_counts={};last_table_caption=''
D=Document(); sec=D.sections[0]
sec.page_width=Cm(21); sec.page_height=Cm(29.7)
sec.left_margin=Cm(3); sec.right_margin=Cm(1); sec.top_margin=Cm(2); sec.bottom_margin=Cm(2)
sec.header_distance=Cm(1);sec.footer_distance=Cm(1)
sec.different_first_page_header_footer=True
for n in ['Normal','Title','Heading 1','Heading 2','Heading 3','Caption','TOC 1','TOC 2','TOC 3']:
    if n not in D.styles:continue
    s=D.styles[n];s.font.name='Times New Roman';s.font.size=Pt(14);s.font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
    s.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Times New Roman')
    f=s.paragraph_format;f.line_spacing=1.5;f.space_before=Pt(0);f.space_after=Pt(0)
    if n=='Normal':f.first_line_indent=Cm(1.25);f.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    elif n.startswith('Heading'):
        f.first_line_indent=Cm(0);f.keep_with_next=True;f.space_before=Pt(12);f.space_after=Pt(12);s.font.bold=True
        if n=='Heading 1':f.page_break_before=True;f.alignment=WD_ALIGN_PARAGRAPH.CENTER
    else:f.first_line_indent=Cm(0)
for name in ['TOC 1','TOC 2','TOC 3']:
    if name in D.styles:D.styles[name].paragraph_format.line_spacing=1.5
item=D.styles.add_style('AppendixItem',WD_STYLE_TYPE.PARAGRAPH)
item.base_style=D.styles['Normal'];item.font.name='Times New Roman';item.font.size=Pt(12);item.font.bold=True
item.paragraph_format.first_line_indent=Cm(0);item.paragraph_format.keep_with_next=True
item.paragraph_format.space_before=Pt(10);item.paragraph_format.space_after=Pt(8)
tc=D.styles.add_style('TableCaption',WD_STYLE_TYPE.PARAGRAPH);tc.base_style=D.styles['Normal']
tc.font.name='Times New Roman';tc.font.size=Pt(14);tc.font.italic=True
tc.paragraph_format.first_line_indent=Cm(0);tc.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
tc.paragraph_format.line_spacing=1;tc.paragraph_format.space_before=Pt(6);tc.paragraph_format.space_after=Pt(0);tc.paragraph_format.keep_with_next=True
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
settings=D.settings.element
update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)

def para(s='',style=None,center=False):
    p=D.add_paragraph(s,style)
    if center:p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0)
    return p
def center(s,space=0,bold=False):
    p=para(s,center=True);p.paragraph_format.space_after=Pt(space)
    for r in p.runs:r.bold=bold
    return p
def table(headers,rows):
    t=D.add_table(rows=1, cols=len(headers));t.style='Table Grid';t.autofit=False
    for c,h in zip(t.rows[0].cells,headers):c.text=h.replace('YourParkingSpace','YourParking\nSpace')
    hdr=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(hdr)
    for row in rows:
        for c,v in zip(t.add_row().cells,row):c.text=v
    for j,row in enumerate(t.rows):
        no_split=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no_split)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.0;p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4)
                p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.keep_with_next=j<len(t.rows)-1
                for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(10);r.bold=(j==0)
    return t
def image(path,caption):
    p=para(center=True);p.paragraph_format.keep_with_next=True
    p.add_run().add_picture(str(path),width=Inches(4 if 'screenshots' in str(path) else 6.5))
    c=para(caption,'Caption',True)
    for r in c.runs:r.font.size=Pt(12);r.bold=False;r.italic=False
    c.paragraph_format.line_spacing=1;c.paragraph_format.space_after=Pt(6)
def markdown(path):
    global current_chapter,last_table_caption
    lines=path.read_text(encoding='utf-8').splitlines(); i=0
    while i<len(lines):
        s=lines[i].strip()
        if not s:i+=1;continue
        if s.startswith('|'):
            block=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[: -]+',x or ' ') for x in cells):block.append(cells)
                i+=1
            if block:
                chunks=[block[1:]] if len(block)<=15 else [block[1:12],block[12:]]
                for chunk_index,chunk in enumerate(chunks):
                    if chunk_index:
                        continuation=para('Продолжение таблицы '+last_table_caption,'TableCaption')
                        continuation.paragraph_format.page_break_before=True
                    table(block[0],chunk)
            para();continue
        m=re.match(r'!\[(.*?)\]\((.*?)\)',s)
        if m:
            figure_counts[current_chapter]=figure_counts.get(current_chapter,0)+1
            number=f'{current_chapter}.{figure_counts[current_chapter]}'
            para(('Макеты показаны' if 'Макеты' in m[2] else 'Интерфейс показан' if 'screenshots' in m[2] else 'Схема представлена')+' на рисунке '+number+'.')
            image(ROOT/'docs'/m[2],re.sub(r'^Рисунок\s+\d+', 'Рисунок '+number,m[1]));i+=1;continue
        m=re.match(r'^(#{1,3}) (.*)',s)
        if m:
            chapter=re.match(r'ГЛАВА (\d+)',m[2])
            if chapter:current_chapter=int(chapter[1])
            para(m[2],f'Heading {len(m[1])}')
        elif re.match(r'^Таблица \d+',s):
            table_counts[current_chapter]=table_counts.get(current_chapter,0)+1
            last_table_caption=f'{current_chapter}.{table_counts[current_chapter]}'
            para('Сведения представлены в таблице '+last_table_caption+'.')
            para(re.sub(r'^Таблица \d+', 'Таблица '+last_table_caption,s),'TableCaption')
        elif re.match(r'^(Файл макетов|Интерактивный прототип): https://',s):
            label,url=s.split(': ',1)
            p=para(label+': ');p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.first_line_indent=Cm(0)
            link=OxmlElement('w:hyperlink')
            from docx.opc.constants import RELATIONSHIP_TYPE as RT
            link.set(qn('r:id'),D.part.relate_to(url,RT.HYPERLINK,is_external=True))
            run=OxmlElement('w:r');pr=OxmlElement('w:rPr');size=OxmlElement('w:sz');size.set(qn('w:val'),'24');pr.append(size);run.append(pr)
            tx=OxmlElement('w:t');tx.text=url;run.append(tx);link.append(run);p._p.append(link)
        else:para(re.sub(r'\*\*(.*?)\*\*',r'\1',s))
        i+=1

center('МИНОБРНАУКИ РОССИИ')
center('Федеральное государственное бюджетное образовательное учреждение\nвысшего образования')
center('«МИРЭА — Российский технологический университет»',14)
center('РТУ МИРЭА',18)
center('Институт информационных технологий')
center('Кафедра математического обеспечения и стандартизации\nинформационных технологий',32)
center('КУРСОВАЯ РАБОТА',12,True)
center('по дисциплине\n«Разработка клиент-серверных мобильных приложений»',18)
center('Разработка клиент-серверного мобильного приложения\nдля бронирования парковочных мест',24,True).style=D.styles['Title']
para('Студент группы _________________________________')
para('ФИО студента ___________________________________')
para('Руководитель ___________________________________')
para('Подпись студента __________  Подпись руководителя __________')
para('Работа представлена к защите «____» ____________ 2026 г.')
para('Допущен к защите «____» ____________ 2026 г.')
center('МОСКВА 2026')

para('ЗАДАНИЕ НА КУРСОВУЮ РАБОТУ','Heading 1')
para('Студент __________________________________  Группа __________')
para('Тема: Разработка клиент-серверного мобильного приложения для бронирования парковочных мест.')
para('Исходные данные: индивидуальное задание, методические указания по дисциплине, официальная документация средств разработки и материалы предметной области.')
para('Перечень вопросов: анализ предметной области и аналогов; функциональные и нефункциональные требования; пользовательский интерфейс; IDEF0 и диаграмма классов; логическая модель базы данных; реализация Android-клиента и Kotlin-сервера; интеграция и тестирование.')
para('Обязательный графический материал: диаграмма вариантов использования, IDEF0 A-0 и декомпозиция A0, диаграмма классов, модель БД, архитектурная схема и экраны приложения.')
para('Срок представления к защите: «____» ______________ 2026 г.')
para('Задание выдал _____________________ «____» __________ 2026 г.')
para('Задание получил ___________________ «____» __________ 2026 г.')

para('ПЛАН ГРАФИК РАБОТЫ','Heading 1')
table(['Этап','Результат','Плановый срок','Отметка'],[
['Анализ','Предметная область и три аналога','________','Подготовлено'],
['Проектирование','Требования, диаграммы и модель БД','________','Подготовлено'],
['Программная реализация','Android, Ktor, PostgreSQL','________','Подготовлено'],
['Проверка','Серверные и Android-тесты','________','Выполнено'],
['Оформление','Записка, приложения, презентация и видео','________','Подготовлено'],
['Предъявление руководителю','Проверка и согласование работы','________','________'],
['Защита','Доклад и демонстрация','________','________']])
para('Плановые даты, сведения об обучающемся, руководителе и даты подписания заполняются по индивидуальному заданию кафедры.')

para('СОДЕРЖАНИЕ','Heading 1')
toc=D.add_paragraph();toc.paragraph_format.first_line_indent=Cm(0)
begin=OxmlElement('w:fldChar');begin.set(qn('w:fldCharType'),'begin')
instr=OxmlElement('w:instrText');instr.set(qn('xml:space'),'preserve');instr.text=' TOC \\o "1-3" \\h \\z \\u '
sep=OxmlElement('w:fldChar');sep.set(qn('w:fldCharType'),'separate')
end=OxmlElement('w:fldChar');end.set(qn('w:fldCharType'),'end')
for e in [begin,instr,sep,end]:toc.add_run()._r.append(e)

for p in sorted((ROOT/'docs/coursework').glob('0[1-4]-*.md')):markdown(p)

para('ПРИЛОЖЕНИЕ А ЭКРАНЫ ПРИЛОЖЕНИЯ','Heading 1')
shots=[('00-auth','Вход'),('01-registration','Регистрация'),('02-search','Поиск парковок'),('03-spaces','Карточка парковки и места'),('04-confirmation','Подтверждение'),('05-booking','Подтверждённая бронь'),('06-cancelled','Отменённая бронь'),('07-bookings','Собственные брони'),('08-profile','Профиль'),('09-dark-profile','Тёмная тема'),('10-history','История поиска'),('11-empty-search','Пустой результат')]
for i in range(0,len(shots),2):
    if i:D.add_page_break()
    t=D.add_table(rows=1,cols=2)
    for shot_index,(cell,(stem,label)) in enumerate(zip(t.rows[0].cells,shots[i:i+2])):
        p=cell.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0)
        p.add_run().add_picture(str(ROOT/'docs/screenshots'/(stem+'.png')),width=Cm(7.6))
        p=cell.add_paragraph(f'Рисунок А.{i+shot_index+1} — {label}')
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0)
        for r in p.runs:r.font.size=Pt(12)

para('ПРИЛОЖЕНИЕ Б ПРОТОКОЛ ПРОВЕРОК','Heading 1')
para('Дата успешной проверки: 17.11.2026. Сервер: Kotlin/Ktor и PostgreSQL. Android: Parkly_API35, AOSP ATD Android 15, 2 ГБ RAM. Автоматические результаты: 8 модульных, 13 интеграционных и 2 Android-теста. Демонстрационный прогон расширенного сценария: OK (2 tests).')
protocol=json.loads((ROOT/'docs/coursework/test_protocol.json').read_text(encoding='utf-8'))
for item in protocol:
    para(item['id']+' '+item['name'],'AppendixItem')
    for label,key in [('Предусловие','pre'),('Шаги','steps'),('Ожидаемый результат','expected'),('Фактический результат','actual')]:para(label+': '+item[key])

para('ПРИЛОЖЕНИЕ В ИСХОДНЫЙ КОД','Heading 1')
para('Приведены программные файлы основных модулей и SQL-миграции. Действующие секреты окружения и локальные файлы базы данных не включены. Полный проект с конфигурацией сборки находится в архиве исходников.')
files=[]
for module in ['shared','server','app']:
    files+=list((ROOT/module/'src/main').rglob('*.kt'))
files+=list((ROOT/'server/src/main/resources/db/migration').glob('*.sql'))
files += [ROOT/'app/src/main/AndroidManifest.xml',ROOT/'app/src/main/res/xml/network_security_config.xml',ROOT/'app/src/debug/res/xml/network_security_config.xml']
for source_index,path in enumerate(sorted(files)):
    p=para(str(path.relative_to(ROOT)).replace('\\','/'),'AppendixItem')
    p.paragraph_format.page_break_before=source_index>0
    for line in path.read_text(encoding='utf-8').splitlines():
        p=para(line or ' ')
        f=p.paragraph_format;f.first_line_indent=Cm(0);f.alignment=WD_ALIGN_PARAGRAPH.LEFT;f.line_spacing=Pt(10);f.widow_control=False;f.space_before=Pt(0);f.space_after=Pt(0)
        for r in p.runs:r.font.name='Courier New';r.font.size=Pt(8)
D.core_properties.title='Разработка клиент-серверного мобильного приложения для бронирования парковочных мест'
D.core_properties.subject='Курсовая работа по разработке клиент-серверных мобильных приложений'
D.core_properties.author=''
# Remove theme overrides and built-in Title borders from the retained Word styles.
for style in D.styles:
    rpr=style.element.find(qn('w:rPr'))
    if rpr is not None:
        fonts=rpr.find(qn('w:rFonts'))
        if fonts is not None:
            for key in list(fonts.attrib):
                if 'theme' in key.lower():del fonts.attrib[key]
            if style.type==WD_STYLE_TYPE.PARAGRAPH:
                for key in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+key),'Times New Roman')
    ppr=style.element.find(qn('w:pPr'))
    if ppr is not None:
        for border in list(ppr.findall(qn('w:pBdr'))):ppr.remove(border)
for p in D.paragraphs:
    ppr=p._p.find(qn('w:pPr'))
    if ppr is not None:
        for border in list(ppr.findall(qn('w:pBdr'))):ppr.remove(border)
path=OUT/'Курсовая работа Parkly.docx';D.save(path)
print(path)
print('Paragraphs',len(D.paragraphs),'Tables',len(D.tables),'Source files',len(files))
