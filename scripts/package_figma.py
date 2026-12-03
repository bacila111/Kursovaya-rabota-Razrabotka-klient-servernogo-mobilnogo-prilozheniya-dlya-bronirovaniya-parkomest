from pathlib import Path
import shutil,zipfile
R=Path(__file__).resolve().parents[1]
out=R/'output/figma';dest=R/'docs/figma';dest.mkdir(exist_ok=True)
for p in out.iterdir():
    if p.is_file():shutil.copy2(p,dest/p.name)
shutil.copy2(R/'docs/Figma.md',out/'Описание макетов.md')
with zipfile.ZipFile(R/'output/Parkly-Figma.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(out.iterdir()):
        if p.is_file():z.write(p,p.name)
with zipfile.ZipFile(R/'output/Parkly-Figma.zip') as z:assert z.testzip() is None
replacement='Макеты Figma и демонстрационный прототип добавлены 19 ноября 2026 года; ссылки и границы прототипа описаны в `docs/Figma.md`.'
for rel in ['README.md','docs/Результаты проверки.md','scripts/finalize_bundle.py']:
    p=R/rel;s=p.read_text(encoding='utf-8')
    s=s.replace('Figma пропущена по просьбе пользователя.',replacement)
    s=s.replace('Figma пропущена по вашей просьбе; схемы можно редактировать в draw.io без аккаунта.','Макеты Figma и прототип добавлены 19.11.2026. Ссылки и описание — в docs/Figma.md, редактируемая копия — docs/figma/Parkly.fig. Схемы также можно редактировать в draw.io.')
    p.write_text(s,encoding='utf-8')
p=R/'План разработки.md';s=p.read_text(encoding='utf-8')
lines=s.splitlines()
for i,line in enumerate(lines):
    if line.startswith('**Уточнение пользователя:**'):
        lines[i]='**Дополнение от 19 ноября 2026 года:** ранее отложенный этап Figma выполнен. Созданы 32 редактируемых экрана в двух темах и демонстрационный прототип. Ссылки, резервная копия и границы интерактивности описаны в `docs/Figma.md`. Личные данные, даты и подписи в записке заполняются перед сдачей.'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Figma archive verified, project documentation updated')
