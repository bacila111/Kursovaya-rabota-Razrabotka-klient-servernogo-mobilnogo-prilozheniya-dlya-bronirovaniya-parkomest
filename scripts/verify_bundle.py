from pathlib import Path
import zipfile,json,hashlib
from PIL import Image,ImageChops
from pypdf import PdfReader
R=Path(__file__).resolve().parents[1]
secret_values=[]
for line in (R/'.env').read_text(encoding='utf-8-sig').splitlines():
    if line.startswith(('DB_PASSWORD=','JWT_SECRET=')):
        secret_values.append(line.split('=',1)[1].strip().strip('"').strip("'").encode())
for name in ['Parkly-source.zip','Parkly-полный-комплект.zip']:
    with zipfile.ZipFile(R/'output'/name) as z:
        assert z.testzip() is None
        for p in z.namelist():
            assert not any(s in Path(p).parts for s in ['.env','.local','.git','.gradle','local.properties']),p
            data=z.read(p)
            assert not any(v and v in data for v in secret_values),'Secret found in '+p
        print(name, 'entries',len(z.namelist()), 'valid, no local secrets')
        if name=='Parkly-полный-комплект.zip':
            assert any(p.endswith('gradle-wrapper.jar') for p in z.namelist())
            assert any(p.endswith('Parkly-debug.apk') for p in z.namelist())
            assert sum(p.endswith('.drawio') for p in z.namelist())==6
for stem,count in [('Курсовая работа Parkly',96),('Презентация Parkly с макетами',15)]:
    pdf=PdfReader(R/'output/coursework'/f'{stem}.pdf');assert len(pdf.pages)==count
    assert all(len(p.extract_text().strip())>10 for p in pdf.pages)
    print(stem,len(pdf.pages),'pages, no empty pages')
receipt=json.loads((R/'.local/slides-figma/validation-v2.json').read_text(encoding='utf-8'))
ppt=R/'output/coursework/Презентация Parkly с макетами.pptx'
assert hashlib.sha256(ppt.read_bytes()).hexdigest()==receipt['finalSha256']
print('PPTX matches validated receipt')
with zipfile.ZipFile(ppt) as z:
    rel=z.read('ppt/slides/_rels/slide8.xml.rels').decode()
    assert 'figma.com/proto/' in rel
    slide=z.read('ppt/slides/slide7.xml').decode()
    assert slide.count('<p:pic>')==4
    print('Four Figma mockups and prototype hyperlink present')
