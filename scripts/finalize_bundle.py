from pathlib import Path
import shutil, subprocess, zipfile, json
import xml.etree.ElementTree as ET
from PIL import Image,ImageOps,ImageDraw
R=Path(__file__).resolve().parents[1]

def qa_sheets(folder,pattern,cols=2,rows=2):
    files=sorted((R/folder).glob(pattern)); dest=R/'.local/qa-sheets'/Path(folder).name;dest.mkdir(parents=True,exist_ok=True)
    for start in range(0,len(files),cols*rows):
        canvas=Image.new('RGB',(1000*cols,1440*rows),'#ddd');draw=ImageDraw.Draw(canvas)
        for i,p in enumerate(files[start:start+cols*rows]):
            im=Image.open(p).convert('RGB');im.thumbnail((990,1398));x=(i%cols)*1000;y=(i//cols)*1440
            canvas.paste(im,(x+(1000-im.width)//2,y+30));draw.text((x+10,y+8),p.name,fill='black')
        canvas.save(dest/f'sheet-{start//(cols*rows)+1:02}.jpg',quality=90)
    print(folder,len(files),'pages/slides')

def package():
    readme=R/'README.md';s=readme.read_text(encoding='utf-8')
    a=s.index('Для инструментальной проверки рекомендуется') if 'Для инструментальной проверки рекомендуется' in s else s.index('17 ноября 2026 года оба инструментальных')
    b=s.index('\n\n```powershell',a)
    s=s[:a]+'17 ноября 2026 года оба инструментальных теста успешно прошли на отдельном эмуляторе Parkly_API35: Android 15, API 35, AOSP ATD, 2 ГБ RAM. Всего прошли 23 теста: 8 модульных, 13 интеграционных и 2 Android-теста. Предыдущая незавершённая попытка на API 37 заменена успешной проверкой на API 35.'+s[b:]
    a=s.index('План разработки и структура записки') if 'План разработки и структура записки' in s else s.index('План разработки находится')
    b=s.index('\n\n## Документация',a)
    s=s[:a]+'''План разработки находится в `План разработки.md`. Подготовлены пояснительная записка DOCX/PDF с исследованием трёх аналогов, презентация PPTX/PDF на 15 слайдов, доклад с ответами и видеозапись работающего приложения. Итоговые материалы находятся в `output/coursework`, исходные тексты — в `docs/coursework`, схемы с редактируемыми файлами draw.io — в `docs/diagrams`, реальные скриншоты — в `docs/screenshots`. Макеты Figma и демонстрационный прототип добавлены 19 ноября 2026 года; ссылки и границы прототипа описаны в `docs/Figma.md`.

В титульном листе и задании нужно заполнить ФИО, группу, руководителя, даты и подписи. Границы проверки зафиксированы в `docs/Результаты проверки.md` и протоколе записки.''' + s[b:]
    readme.write_text(s,encoding='utf-8')
    ev=R/'docs/evidence';ev.mkdir(exist_ok=True)
    summaries=[]
    for category,folder in [('unit','server/build/test-results/test'),('integration','server/build/test-results/integrationTest'),('android','app/build/outputs/androidTest-results/connected/debug')]:
        for p in (R/folder).rglob('TEST-*.xml'):
            shutil.copy2(p,ev/(category+'-'+p.name))
            root=ET.parse(p).getroot();summaries.append({'category':category,'tests':root.get('tests'),'failures':root.get('failures'),'errors':root.get('errors'),'skipped':root.get('skipped')})
    shutil.copy2(R/'app/build/reports/lint-results-debug.txt',ev/'lint-results-debug.txt')
    (ev/'summary.json').write_text(json.dumps({'date':'2026-11-17','device':'Android 15 API 35 AOSP ATD, 2 GB RAM','reports':summaries},ensure_ascii=False,indent=2),encoding='utf-8')
    (R/'docs/Результаты проверки.md').write_text('''# Результаты проверки Parkly

Дата: 17 ноября 2026 года.

## Подтверждено

| Проверка | Результат |
|---|---|
| Модульные тесты сервера | 8 пройдено, 0 ошибок и пропусков |
| Интеграционные тесты с PostgreSQL | 13 пройдено, 0 ошибок и пропусков |
| Android-тесты | 2 пройдено, 0 ошибок и пропусков |
| Android Lint | 0 ошибок, 12 предупреждений |
| Сборка приложения | Debug APK собран и установлен |
| Миграции PostgreSQL | V1, V2 и V3 применены; 4 учебные парковки, 48 мест |
| Демонстрация | Настоящая видеозапись успешного Android-сценария, около 45 секунд |

Итого 23 уникальных автоматических теста. Последний запуск Gradle завершился BUILD SUCCESSFUL. Использован эмулятор Parkly_API35: Android 15 / API 35, AOSP ATD x86_64, 2 ГБ RAM. Успешный повтор заменяет незавершённую попытку на нестабильном API 37. JUnit XML сохранены в `docs/evidence`.

Серверные тесты проверяют регистрацию, нормализацию почты, хеширование паролей, дубликаты почты, неверные учётные данные, поиск на русском, доступность, цену, создание и отмену брони, соседние интервалы, доступ к чужой брони, запрет отмены начавшейся брони и JWT.

Два конкурентных запроса проверены с настоящей PostgreSQL: один создал бронь, второй получил конфликт, в БД осталась одна подтверждённая бронь. Исправлен поиск на русском в БД с локалью C, добавлена миграция V3.

Android-проверки охватывают регистрацию, поиск, выбор места, подтверждение и отмену брони, сохранение строки при пересоздании Activity, тёмную тему, историю, очистку истории и пустой поиск. Отдельный тест проверяет лимит 10 элементов, порядок, устранение повторов и изоляцию аккаунтов. Скриншоты получены из настоящего приложения во время успешного теста.

## Границы проверки

Пересоздание Activity проверено автоматически. Физический поворот отдельно не проводился. Ручные проверки потери сети и восстановления, крупного системного шрифта, клавиатуры на физическом телефоне и потери ответа на создание брони не проводились. Их нельзя считать пройденными на основании серверных тестов. Предусмотренные обработка ошибок и блокировка повторной отправки требуют отдельной проверки в реальной нестабильной сети.

Оплата, фактическое занятие места автомобилем, шлагбаум и промышленная эксплуатация не входят в учебный прототип. Данные парковок демонстрационные. Публикация и размещение сервера в интернете не выполнялись.

## Материалы

`docs/evidence` содержит JUnit XML, сводку и Lint. После сборки HTML-отчёты доступны в `server/build/reports/tests` и `app/build/reports`. В `output/coursework` находятся записка, презентация, доклад и видео. Шесть схем в `docs/diagrams` доступны также в редактируемом формате draw.io. Макеты Figma и демонстрационный прототип добавлены 19 ноября 2026 года; ссылки и границы прототипа описаны в `docs/Figma.md`. В бланках записки оставлены поля личных данных и подписей.
''',encoding='utf-8')
    (R/'output/coursework/Начать здесь.md').write_text('''# Parkly — комплект курсовой работы

Тема: Разработка клиент-серверного мобильного приложения для бронирования парковочных мест.

1. «Курсовая работа Parkly.docx» — редактируемая записка; PDF — версия для просмотра и печати.
2. «Презентация Parkly с макетами.pptx» — 15 слайдов, заметки докладчика и источники; PDF — версия для просмотра.
3. «Доклад и ответы.md» — текст выступления и вопросы к защите.
4. «Демонстрация Parkly.mp4» — реальная запись приложения, около 45 секунд, без звука.
5. Parkly-debug.apk — приложение для эмулятора Android, локальный сервер обязателен.
6. Parkly-source.zip / папка «Исходный проект» — Android Studio, сервер, SQL, инструкции, тесты, схемы и скриншоты.

Перед сдачей заполните ФИО, группу, руководителя, даты и подписи в титуле и бланке задания. Согласуйте индивидуальный календарный план с руководителем. При необходимости переименуйте PDF в «Курсовая работа_ФамилияИИ.pdf». Макеты Figma и прототип добавлены 19.11.2026. Ссылки и описание — в docs/Figma.md, редактируемая копия — docs/figma/Parkly.fig. Схемы также можно редактировать в draw.io.

Запуск: распакуйте исходники, откройте корневую папку в Android Studio, используйте JBR 21. Запустите `./scripts/Start-Local.ps1` в PowerShell 7: нужен установленный PostgreSQL 18. Затем запустите app на эмуляторе. Подробности, Docker и физический телефон описаны в README.md. У APK адрес API http://10.0.2.2:8080 — для Android-эмулятора. На чужом ПК .env создаётся заново со случайными секретами; локальные пароли и БД не вложены.

Проверено 17.11.2026: 8 модульных + 13 интеграционных + 2 Android-теста, все успешно. Lint: 0 ошибок, 12 предупреждений. Физический поворот, крупный шрифт, нестабильная сеть и потерянный ответ требуют ручного прогона; подробности в docs/Результаты проверки.md. Прототип использует учебные парковки, оплаты и подключения к реальной парковочной инфраструктуре нет.
''',encoding='utf-8')
    shutil.copy2(R/'app/build/outputs/apk/debug/app-debug.apk',R/'output/Parkly-debug.apk')
    names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode('utf-8').split('\0')
    files=sorted({p for p in names if p and (R/p).is_file()})
    for p in files:
        assert '.local' not in Path(p).parts and '.env'!=Path(p).name and 'local.properties'!=Path(p).name,p
    source=R/'output/Parkly-source.zip'
    with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(R/p,p)
    full=R/'output/Parkly-полный-комплект.zip'
    with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(R/p,'Исходный проект/'+p)
        for p in sorted((R/'output/coursework').iterdir()):
            if p.is_file():z.write(p,'Материалы/'+p.name)
        z.write(R/'output/coursework/Начать здесь.md','Начать здесь.md')
        z.write(R/'output/Parkly-debug.apk','Parkly-debug.apk')
    for p in [source,full]:
        with zipfile.ZipFile(p) as z:assert z.testzip() is None
        print(p.name,p.stat().st_size)
    print(json.dumps(summaries,ensure_ascii=False))

if __name__=='__main__':
    import sys
    if '--qa' in sys.argv:
        qa_sheets('.local/docx-final2','page-*.png')
        qa_sheets('.local/pptx-native-qa','slide-*.png',2,2)
    else:package()
