"""Build the report from the user's Markdown dialect and package its dependencies."""
from pathlib import Path
import re, shutil, json, zipfile
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import Image

R=Path(__file__).resolve().parents[1]
OUT=R/'output/coursework/report';OUT.mkdir(parents=True,exist_ok=True)
SOURCE=Path('C:/Users/Kirill/StudioProjects/cursach')
if not SOURCE.exists():SOURCE=R
MD=R/'docs/coursework/Отчёт Parkly.md'
shutil.copy2(MD,OUT/MD.name)
for folder in ['assets/diagrams','assets/screens','assets/figma','sources/server','sources/shared','sources/app','sources/sql','verification']:
    (OUT/folder).mkdir(parents=True,exist_ok=True)
for p in (R/'docs/diagrams/reference-set').glob('*.png'):shutil.copy2(p,OUT/'assets/diagrams'/p.name)
for stem in ['02-idef0-context','03-idef0-decomposition','04-classes']:
    shutil.copy2(R/'docs/diagrams'/(stem+'.png'),OUT/'assets/diagrams'/(stem+'.png'))
for stem in ['00-auth','01-registration','02-search','03-spaces','04-confirmation','05-booking','06-cancelled','07-bookings','08-profile','09-dark-profile','10-history','11-empty-search']:
    shutil.copy2(R/'docs/screenshots'/(stem+'.png'),OUT/'assets/screens'/(stem+'.png'))
for src,dst in [('Вход — Figma.png','login.png'),('Поиск парковок — Figma.png','search.png'),('Выбор места — Figma.png','spaces.png'),('Тёмный профиль — Figma.png','profile-dark.png')]:
    shutil.copy2(R/'docs/figma'/src,OUT/'assets/figma'/dst)
for module,files,package in [('server',['Application.kt','Database.kt','Domain.kt'],'server'),('shared',['Models.kt'],'shared'),('app',['MainActivity.kt','AppViewModel.kt','Api.kt','Preferences.kt'],'android')]:
    for file in files:shutil.copy2(SOURCE/module/'src/main/kotlin/ru/parkly'/package/file,OUT/'sources'/module/file)
for p in (SOURCE/'server/src/main/resources/db/migration').glob('*.sql'):shutil.copy2(p,OUT/'sources/sql'/p.name)
for p in (R/'docs/evidence').glob('*'):
    if p.is_file() and p.suffix in ('.xml','.json','.txt'):shutil.copy2(p,OUT/'verification'/p.name)

D=Document();sec=D.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.left_margin=Cm(3);sec.right_margin=Cm(1.5);sec.top_margin=Cm(2);sec.bottom_margin=Cm(2)
sec.header_distance=Cm(1);sec.footer_distance=Cm(1)
for name in ['Normal','Title','Heading 1','Heading 2','Heading 3','Caption']:
    style=D.styles[name];style.font.name='Times New Roman';style.font.size=Pt(14);style.font.color.rgb=RGBColor(0,0,0)
    fonts=style.element.get_or_add_rPr().get_or_add_rFonts()
    for key in list(fonts.attrib):
        if 'theme' in key.lower():del fonts.attrib[key]
    for key in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+key),'Times New Roman')
    pf=style.paragraph_format;pf.line_spacing=1.5;pf.space_before=Pt(0);pf.space_after=Pt(0)
    pf.widow_control=True
    if name=='Normal':pf.first_line_indent=Cm(1.25);pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    elif name.startswith('Heading'):
        pf.first_line_indent=Cm(0);pf.space_before=Pt(12);pf.space_after=Pt(12);pf.keep_with_next=True
        style.font.bold=True;pf.alignment=WD_ALIGN_PARAGRAPH.LEFT
        if name=='Heading 1':pf.page_break_before=True;pf.alignment=WD_ALIGN_PARAGRAPH.CENTER
    else:pf.first_line_indent=Cm(0)
for name in ['UnnumberedHeading','ContentsTitle','AppendixHeading']:
    s=D.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH);s.base_style=D.styles['Heading 1']
    np=OxmlElement('w:numPr');ni=OxmlElement('w:numId');ni.set(qn('w:val'),'0');np.append(ni);s.element.get_or_add_pPr().append(np)
    ol=OxmlElement('w:outlineLvl');ol.set(qn('w:val'),'0' if name=='UnnumberedHeading' else '9');s.element.get_or_add_pPr().append(ol)
D.styles['AppendixHeading'].base_style=D.styles['Heading 2']
D.styles['AppendixHeading'].paragraph_format.page_break_before=False
D.styles['ContentsTitle'].paragraph_format.page_break_before=False
for name in ['TOC 1','TOC 2','TOC 3']:
    if name not in D.styles:D.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    s=D.styles[name];s.font.name='Times New Roman';s.font.size=Pt(12)
    s.paragraph_format.line_spacing=1.15;s.paragraph_format.first_line_indent=Cm(0)
    s.paragraph_format.space_before=Pt(0);s.paragraph_format.space_after=Pt(0)
D.styles['Caption'].font.size=Pt(12);D.styles['Caption'].font.italic=False;D.styles['Caption'].font.bold=False
D.styles['Caption'].paragraph_format.line_spacing=1
D.styles['Caption'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
D.styles['Caption'].paragraph_format.space_before=Pt(4)
D.styles['Caption'].paragraph_format.space_after=Pt(8)

# Native multilevel heading numbering. No numbers are typed into heading text.
numbering=D.part.numbering_part.element
aid=max([int(e.get(qn('w:abstractNumId'))) for e in numbering.findall(qn('w:abstractNum'))]+[0])+1
nid=max([int(e.get(qn('w:numId'))) for e in numbering.findall(qn('w:num'))]+[0])+1
abstract=OxmlElement('w:abstractNum');abstract.set(qn('w:abstractNumId'),str(aid))
multi=OxmlElement('w:multiLevelType');multi.set(qn('w:val'),'multilevel');abstract.append(multi)
for level in range(3):
    lvl=OxmlElement('w:lvl');lvl.set(qn('w:ilvl'),str(level))
    for tag,val in [('start','1'),('numFmt','decimal'),('pStyle',f'Heading{level+1}'),('lvlText','.'.join('%'+str(i+1) for i in range(level+1))),('lvlJc','left')]:
        e=OxmlElement('w:'+tag);e.set(qn('w:val'),val);lvl.append(e)
    pp=OxmlElement('w:pPr');indent=OxmlElement('w:ind');indent.set(qn('w:left'),'0');indent.set(qn('w:hanging'),'0');pp.append(indent);lvl.append(pp)
    abstract.append(lvl)
numbering.append(abstract);num=OxmlElement('w:num');num.set(qn('w:numId'),str(nid));e=OxmlElement('w:abstractNumId');e.set(qn('w:val'),str(aid));num.append(e);numbering.append(num)
for level in range(3):
    np=OxmlElement('w:numPr')
    for tag,val in [('ilvl',str(level)),('numId',str(nid))]:
        e=OxmlElement('w:'+tag);e.set(qn('w:val'),val);np.append(e)
    D.styles[f'Heading {level+1}'].element.get_or_add_pPr().append(np)

def field(p,instruction,cached=''):
    for kind in ['begin','instr','separate','text','end']:
        run=p.add_run()._r
        if kind in ('begin','separate','end'):
            el=OxmlElement('w:fldChar');el.set(qn('w:fldCharType'),kind)
        elif kind=='instr':el=OxmlElement('w:instrText');el.set(qn('xml:space'),'preserve');el.text=' '+instruction+' '
        else:el=OxmlElement('w:t');el.text=cached
        run.append(el)

footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.paragraph_format.first_line_indent=Cm(0);field(footer,'PAGE','1')
update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');D.settings.element.append(update)
figure_no=0;table_no=0

def para(text='',style=None):
    p=D.add_paragraph(style=style)
    # Keep URLs clickable in both Word and PDF, without leaking parser notation.
    pattern=r'\[([^\]]+)\]\((https?://[^)]+)\)|(https?://[^\s)]+)'
    pos=0
    for match in re.finditer(pattern,text):
        p.add_run(text[pos:match.start()]);url=match.group(2) or match.group(3);label=match.group(1) or url
        link=OxmlElement('w:hyperlink');link.set(qn('r:id'),D.part.relate_to(url,RT.HYPERLINK,is_external=True))
        run=OxmlElement('w:r');t=OxmlElement('w:t');t.text=label;run.append(t);link.append(run);p._p.append(link);pos=match.end()
    p.add_run(text[pos:]);return p

def caption(container,label,title):
    global figure_no,table_no
    if label=='Рисунок':figure_no+=1;count=figure_no
    else:table_no+=1;count=table_no
    p=container.add_paragraph(style='Caption');p.add_run(label+' ');field(p,'SEQ '+('Figure' if label=='Рисунок' else 'Table')+' \\* ARABIC',str(count));p.add_run(' - '+title)
    if label=='Таблица':p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    return p

def section(landscape):
    sec=D.add_section(WD_SECTION_START.NEW_PAGE)
    sec.orientation=WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    sec.page_width=Cm(29.7 if landscape else 21);sec.page_height=Cm(21 if landscape else 29.7)
    sec.left_margin=Cm(2 if landscape else 3);sec.right_margin=Cm(1.5);sec.top_margin=Cm(2);sec.bottom_margin=Cm(2)
    return sec

def image_one(path,title,landscape=False):
    p=para();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0)
    p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True
    im=Image.open(OUT/path);width=26.2 if landscape else 16.5;height=21
    width=min(width,height*im.width/im.height)
    p.add_run().add_picture(str(OUT/path),width=Cm(width))
    for d in p._p.xpath('.//wp:docPr'):d.set('descr',title)
    caption(D,'Рисунок',title)

def image_pair(pair):
    t=D.add_table(rows=1,cols=2);t.autofit=False
    for cell,(path,title) in zip(t.rows[0].cells,pair):
        cell.width=Cm(8.25);p=cell.paragraphs[0];p.paragraph_format.first_line_indent=Cm(0);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True
        im=Image.open(OUT/path);width=min(7.6,17.5*im.width/im.height)
        p.add_run().add_picture(str(OUT/path),width=Cm(width))
        caption(cell,'Рисунок',title)
    ns=OxmlElement('w:cantSplit');t.rows[0]._tr.get_or_add_trPr().append(ns)
    para().paragraph_format.space_after=Pt(0)

table_titles=['Участники и компоненты процесса','Границы автоматизации','Сравнение систем-аналогов','Функциональные требования','Методы испытаний','Средства разработки','Матрица рисков','Матрица доступа','Маршруты API','Назначение экранов','Результаты испытаний','Проверки авторизации, поиска и создания','Проверки отмены и локального состояния','Сценарии ручных испытаний','Поля таблицы users','Поля таблицы parking_lots','Поля таблицы parking_spaces','Поля таблицы bookings']
def table(block):
    rows=[]
    for line in block:
        cells=[c.strip() for c in line.strip('|').split('|')]
        if all(re.fullmatch(r'[:\- ]+',v or ' ') for v in cells):continue
        rows.append(cells)
    # Names and quantities remain in text; SEQ keeps table numbering editable.
    caption(D,'Таблица',table_titles[table_no])
    D.paragraphs[-1].paragraph_format.keep_with_next=True
    t=D.add_table(rows=0,cols=len(rows[0]));t.style='Table Grid';t.autofit=False
    n=len(rows[0]);widths={3:[3.8,5.7,7.0],4:[2.0,5.1,5.5,3.9]}.get(n,[16.5/n]*n)
    if rows[0][0]=='Риск':widths=[4.3,2.9,2.3,7.0]
    elif rows[0][0]=='Код':widths=[1.4]+([7.5,7.6] if n==3 else [5.5,5.6,4.0])
    elif rows[0][0]=='Данные или операция':widths=[4.0,2.7,4.1,5.7]
    elif rows[0][0]=='Метод и маршрут':widths=[7.2,5.0,4.3]
    elif rows[0][0].startswith('Поле '):widths=[4.4,3.8,8.3]
    elif rows[0][0]=='Проверка':widths=[7.4,2.7,6.4]
    for col,w in zip(t.columns,widths):col.width=Cm(w)
    for ri,row in enumerate(rows):
        cells=t.add_row().cells
        for i,(cell,text) in enumerate(zip(cells,row)):
            cell.width=Cm(widths[i]);p=cell.paragraphs[0];p.text=text
            pf=p.paragraph_format;pf.first_line_indent=Cm(0);pf.alignment=WD_ALIGN_PARAGRAPH.LEFT;pf.line_spacing=1;pf.space_before=Pt(4);pf.space_after=Pt(4)
            for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(11);r.bold=ri==0
            if ri==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'F0F0F0');cell._tc.get_or_add_tcPr().append(shade)
        ns=OxmlElement('w:cantSplit');t.rows[-1]._tr.get_or_add_trPr().append(ns)
        if ri==0:
            repeat=OxmlElement('w:tblHeader');t.rows[-1]._tr.get_or_add_trPr().append(repeat)
            for c in cells:c.paragraphs[0].paragraph_format.keep_with_next=True
    para().paragraph_format.space_after=Pt(0)

lines=MD.read_text(encoding='utf-8').splitlines();i=0
image_rx=re.compile(r'^!\[\]\((\S+) "([^"]+)"\)$')
landscape=False
while i<len(lines):
    line=lines[i].strip()
    if not line:i+=1;continue
    if line=='[TOC]':
        para('Содержание','ContentsTitle');p=para();p.paragraph_format.first_line_indent=Cm(0)
        field(p,'TOC \\o "1-2" \\h \\z \\t "UnnumberedHeading,1"')
    elif line.startswith('#'):
        m=re.fullmatch(r'(#{1,3}) (\*?)(.*)',line);assert m,line
        level=len(m[1]);title=m[3]
        assert not re.match(r'^\d',title) and '**' not in title
        p=para(title,'UnnumberedHeading' if m[2] else f'Heading {level}')
        # Appendices have headings, but do not continue the three numbered chapters.
        if title.startswith('Приложение'):appendix=True
        elif level==1:appendix=False
        if level>1 and locals().get('appendix',False):
            p.style=D.styles['AppendixHeading']
            np=OxmlElement('w:numPr');ni=OxmlElement('w:numId');ni.set(qn('w:val'),'0');np.append(ni);p._p.get_or_add_pPr().append(np)
    elif line.startswith('|'):
        block=[]
        while i<len(lines) and lines[i].strip().startswith('|'):block.append(lines[i].strip());i+=1
        table(block);continue
    elif image_rx.match(line):
        m=image_rx.match(line);path,title=m.groups()
        if '-gantt-' in path:
            if not landscape:section(True);landscape=True
            else:D.add_page_break()
            image_one(path,title,True)
            # Keep the short explanatory paragraph on the same landscape sheet.
            j=i+1
            while j<len(lines) and not lines[j].strip():j+=1
            if j<len(lines) and lines[j].strip() and not lines[j].startswith(('#','!','|','```')):
                para(lines[j].strip());i=j
            k=i+1
            while k<len(lines) and not lines[k].strip():k+=1
            if k>=len(lines) or '-gantt-' not in lines[k]:section(False);landscape=False
        elif '/screens/' in path or '/figma/' in path:
            j=i+1
            while j<len(lines) and not lines[j].strip():j+=1
            next_match=image_rx.match(lines[j].strip()) if j<len(lines) else None
            if next_match and ('/screens/' in next_match[1] or '/figma/' in next_match[1]):
                image_pair([(path,title),next_match.groups()]);i=j
            else:image_one(path,title)
        else:image_one(path,title)
    elif line.startswith('```'):
        m=re.fullmatch(r'```(\w+) (.+)',line);assert m,line
        lang,path=m.groups();assert (OUT/path).is_file(),path
        p=para('Исходный файл: '+path);p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing=1
        for r in p.runs:r.font.size=Pt(12)
        previous=D.paragraphs[-2];previous.paragraph_format.line_spacing=1;previous.paragraph_format.keep_with_next=True
        for r in previous.runs:r.font.size=Pt(12)
        assert lines[i+1].strip()=='```';i+=1
    elif line.startswith('%'):pass
    else:para(line)
    i+=1

D.core_properties.title='Разработка клиент-серверного мобильного приложения для бронирования парковочных мест'
D.core_properties.subject='Курсовая работа. Parkly';D.core_properties.author=''
for s in D.styles:
    for border in s.element.xpath('./w:pPr/w:pBdr'):border.getparent().remove(border)
docx=OUT/'Курсовая работа Parkly.docx';D.save(docx)
(OUT/'report-manifest.json').write_text(json.dumps({'diagrams':19,'main_diagrams':16,'interface_images':16,'figures':figure_no,'tables':table_no,'title_page':False,'markdown':MD.name},ensure_ascii=False,indent=2),encoding='utf-8')
print('Built',docx,'with',figure_no,'figures and',table_no,'tables')
