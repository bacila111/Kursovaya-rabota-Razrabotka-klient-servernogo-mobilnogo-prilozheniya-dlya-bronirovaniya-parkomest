from pathlib import Path
from collections import Counter
import json,zipfile,xml.etree.ElementTree as ET,base64,zlib
from urllib.parse import unquote
from pypdf import PdfReader
from PIL import Image

R=Path(__file__).resolve().parents[1];D=R/'docs/diagrams/reference-set'
items=json.loads((D/'catalog.json').read_text(encoding='utf-8'))
assert [x['number'] for x in items]==list(range(1,17))
assert len(PdfReader(R/'output/diagrams/Диаграммы Parkly по образцу.pdf').pages)==16
for item in items:
    stem=item['stem']
    for ext in ['png','pdf','svg','drawio']:assert (D/(stem+'.'+ext)).stat().st_size>100
    Image.open(D/(stem+'.png')).verify()
    reader=PdfReader(D/(stem+'.pdf'));assert len(reader.pages)==1 and len(reader.pages[0].extract_text())>100
    svg=ET.parse(D/(stem+'.svg')).getroot();ns={'s':'http://www.w3.org/2000/svg'}
    assert not svg.findall('.//s:image',ns)
    svg_text=Counter(e.text or '' for e in svg.findall('s:text',ns))
    mx=ET.parse(D/(stem+'.drawio')).getroot()
    cells=mx.findall('.//mxCell');assert len(cells)>2
    mx_text=Counter(e.get('value') for e in cells if e.get('value'))
    assert svg_text==mx_text,stem
    assert not any('Parkly |' in text or 'Исполнитель: студент' in text for text in svg_text),stem
    assert sum(e.tag.endswith('polyline') for e in svg)==sum(e.get('edge')=='1' for e in cells),stem
    for cell in cells:
        style=cell.get('style','');assert 'image=' not in style
        if 'shape=stencil(' in style:
            payload=style.split('shape=stencil(',1)[1].split(')',1)[0]
            stencil=ET.fromstring(unquote(zlib.decompress(base64.b64decode(payload),-15).decode()))
            assert stencil.tag=='shape'
    print(stem,'valid; every vector label preserved in editable source')
assert len(ET.parse(D/'Все диаграммы Parkly.drawio').getroot().findall('diagram'))==16
with zipfile.ZipFile(R/'output/Parkly-диаграммы-по-образцу.zip') as archive:
    assert archive.testzip() is None
    assert len([p for p in archive.namelist() if p.endswith('.png')])==16
print('Complete: 16 figures, 64 individual format files, combined PDF and 16-page draw.io')
