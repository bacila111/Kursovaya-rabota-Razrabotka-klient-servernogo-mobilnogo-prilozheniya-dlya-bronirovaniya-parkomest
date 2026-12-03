import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const build=path.join(root,'.local/slides-build'), qa=path.join(root,'.local/slides-qa');
const runtime=process.env.PRESENTATION_RUNTIME;
const skill=process.env.PRESENTATION_TOOLS;
if(!runtime||!skill) throw new Error('Set PRESENTATION_RUNTIME and PRESENTATION_TOOLS to the presentation runtime and validation tools directories.');
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node','node_modules');
const require=createRequire(path.join(runtime,'node','runtime-entry.cjs'));
await fs.mkdir(build,{recursive:true});await fs.mkdir(qa,{recursive:true});
const {Presentation,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const p=Presentation.create({slideSize:{width:1280,height:720}});
const C={bg:'#F5F6F0',ink:'#18221C',green:'#155C49',muted:'#526458',line:'#CCD7CD',lime:'#D7F4A5',white:'#FFFFFF',red:'#AD3F3F'};
const font='Arial';
function text(s,t,x,y,w,h,size=30,bold=false,color=C.ink,align='left') {
 const v=s.shapes.add({geometry:'textbox',name:t.slice(0,40),position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 v.text=t;v.text.style={fontSize:size,typeface:font,bold,color,alignment:align,verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};return v;
}
function slide(title,notes='') {const s=p.slides.add();s.background.fill=C.bg;text(s,title,60,38,1160,70,44,true);s.speakerNotes.text=notes;return s;}
function box(s,x,y,w,h,title,body) {
 s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:C.white,line:{fill:C.green,width:2}});
 text(s,title,x+18,y+16,w-36,45,28,true,C.green);
 text(s,body,x+18,y+70,w-36,h-80,25);
}
function arrow(s,x,y,w=70,h=22) {s.shapes.add({geometry:'rightArrow',position:{left:x,top:y,width:w,height:h},fill:C.green,line:{fill:'none',width:0}});}
async function image(s,stem,x,y,w,h) {
 const bytes=await fs.readFile(path.join(root,'docs/screenshots',stem+'.png'));
 s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',alt:stem,fit:'contain',position:{left:x,top:y,width:w,height:h}});
}
function table(s,values,x,y,width,height,widths) {
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height,values,columnWidths:widths});
 t.borders.assign({style:'solid',fill:C.line,width:1});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++) {
  const cell=t.getCell(r,c);cell.fill=r===0?C.green:C.white;
  cell.text.style={fontSize:24,typeface:font,color:r===0?C.white:C.ink,bold:r===0,verticalAlignment:'middle',insets:12};
 }
 return t;
}
{
 const s=p.slides.add();s.background.fill=C.bg;
 text(s,'Parkly',60,45,780,110,88,true,C.green);
 text(s,'Клиент-серверное\nмобильное приложение\nдля бронирования\nпарковочных мест',64,190,800,310,52,true);
 text(s,'Kotlin · Compose · Ktor · PostgreSQL',66,550,790,55,28,false,C.muted);
 text(s,'Студент: __________________   Группа: __________',66,640,900,35,22,false,C.muted);
 await image(s,'02-search',935,95,280,500);
 s.speakerNotes.text='Представляю учебное приложение Parkly для бронирования парковочных мест. Клиент и сервер написаны на Kotlin. Приложение работает с собственной базой PostgreSQL. На экране показан фактический результат успешной проверки Android-клиента. Перед защитой заполните ФИО и группу. Источник изображения: docs/screenshots/02-search.png, успешный инструментальный прогон 17.11.2026.';
}
{
 const s=slide('Цель и задачи','Цель — реализовать полный маршрут от выбора парковки до подтверждения и отмены. Важен не только интерфейс: два пользователя могут одновременно выбрать одну ячейку. Поэтому основной технический вопрос — согласованность записи на сервере и в БД. Источник: требования и исходный код Parkly.');
 text(s,'Найти парковку и получить подтверждение\nконкретного места на заданное время',60,160,1150,150,42,true,C.green);
 const tasks=['Проанализировать предметную область и три аналога','Спроектировать интерфейс, API и базу данных','Реализовать Android-клиент и собственный сервер','Проверить основной маршрут и конкурентное бронирование'];
 tasks.forEach((t,i)=>text(s,`${i+1}. ${t}`,64,355+i*67,1140,55,28));
}
{
 const s=slide('Сравнение аналогов','Аналоги рассмотрены по официальным инструкциям, а не по недоступным внутренним алгоритмам. JustPark и YourParkingSpace описывают поиск по назначению и времени. SpotHero отдельно поясняет управление ёмкостью без удержания определённой ячейки. Parkly выбирает конкретное место, поэтому ограничение привязано к идентификатору места. Источники: https://support-uk.justpark.com/hc/en-gb/articles/115000683113-How-to-reserve-a-parking-space-using-the-JustPark-app ; https://support.yourparkingspace.co.uk/hc/en-us/articles/211990625-How-do-I-book-a-parking-space ; https://blog.spothero.com/how-spothero-works . Дата обращения 17.11.2026.');
 table(s,[['Сервис','Поиск и время','Бронирование','Особенность'],['JustPark','Есть','С оплатой','Условия предложения'],['YourParkingSpace','Есть','Почасовое / месячное','Несколько моделей'],['SpotHero','Есть','Парковочная ёмкость','Без закрепления ячейки'],['Parkly','Название / адрес','Конкретное место','Учебный сценарий']],60,155,1160,420,[260,290,300,310]);
 text(s,'Для первой версии исключены платежи и внешняя инфраструктура',60,615,1150,55,28,false,C.muted);
}
{
 const s=slide('Клиент-серверная архитектура','Клиент получает данные через REST API. В нём находятся Compose, ViewModel, Ktor Client и DataStore. Сервер проверяет JWT, время и права, рассчитывает стоимость, выполняет JDBC-запросы. PostgreSQL хранит согласованное состояние. Клиент не получает соединения с БД или её реквизитов. Диаграмма состоит из редактируемых объектов. Источники: app/Api.kt, server/Application.kt, server/Database.kt и SQL-миграции проекта.');
 box(s,60,210,320,280,'Android','Compose\nViewModel\nKtor Client\nDataStore');arrow(s,392,330,62);
 box(s,470,210,320,280,'Kotlin / Ktor','REST API\nJWT\nStore / TimeSlot\nJDBC / HikariCP');arrow(s,802,330,62);
 box(s,880,210,320,280,'PostgreSQL','Пользователи\nПарковки и места\nБронирования\nМиграции Flyway');
 text(s,'Общий модуль shared задаёт JSON-контракт клиента и сервера',60,560,1160,75,30,false,C.muted);
}
{
 const s=slide('Модель базы данных','Четыре таблицы связаны внешними ключами. Одна парковка содержит много мест, место имеет несколько броней в непересекающиеся интервалы, пользователь — несколько собственных записей. Цена сохраняется как результат операции. Статус CANCELLED освобождает время, сохраняя историю. Источник: server/src/main/resources/db/migration/V1__initial.sql. Все блоки и подписи редактируются в PowerPoint.');
 box(s,60,150,460,205,'users','id · name · email\npassword_hash · created_at');
 box(s,760,150,460,205,'parking_lots','id · name · address\nhourly_rate · is_active');
 box(s,60,425,460,205,'bookings','user_id · parking_space_id\nstarts_at · ends_at\ntotal_price · status');
 box(s,760,425,460,205,'parking_spaces','id · parking_lot_id\nnumber · is_active');
 for(const x of [260,960])s.shapes.add({geometry:'downArrow',position:{left:x,top:358,width:20,height:64},fill:C.green,line:{fill:'none',width:0}});
 text(s,'1 : N',300,370,100,40,25,true,C.green);text(s,'1 : N',1000,370,100,40,25,true,C.green);
 s.shapes.add({geometry:'leftArrow',position:{left:530,top:530,width:220,height:22},fill:C.green,line:{fill:'none',width:0}});
 text(s,'1 : N',580,480,120,45,26,true,C.green);
}
{
 const s=slide('Правило пересечения интервалов','Используются полуоткрытые интервалы. Правая граница не входит в бронь. Поэтому 10:00–11:00 и 11:00–12:00 совместимы. Пересечение означает start1 < end2 и end1 > start2. PostgreSQL применяет EXCLUDE к идентификатору места и tstzrange только для CONFIRMED. Источник: TimeSlot и V1__initial.sql. Визуальная шкала — редактируемая диаграмма.');
 ['10:00','10:30','11:00','11:30','12:00'].forEach((v,i)=>text(s,v,200+i*185,170,100,40,25,false,C.ink,'center'));
 const ranges=[['Бронь А',250,370,C.green,'10:00–11:00'],['Бронь Б',620,370,C.green,'11:00–12:00'],['Конфликт',435,370,C.red,'10:30–11:30']];
 ranges.forEach(([label,x,w,color,t],i)=>{text(s,label,60,260+i*100,180,60,28,true);s.shapes.add({geometry:'rect',position:{left:x,top:255+i*100,width:w,height:50},fill:color,line:{fill:'none',width:0}});text(s,t,x+8,264+i*100,w-16,40,24,true,C.white,'center');});
 text(s,'start1 < end2  AND  end1 > start2',65,590,1150,60,40,true,C.green);
}
{
 const s=slide('Вход и поиск парковок','Регистрация и вход обязательны. Поиск показывает подсказку, кнопку очистки, загрузку и разные состояния пустого ответа и ошибки. Запрос связан с SavedStateHandle, история и тема — с DataStore. Изображения получены из работающей программы. Источники: docs/screenshots/00-auth.png и 02-search.png; Android-тест 17.11.2026.');
 await image(s,'00-auth',125,145,300,534);await image(s,'02-search',785,145,300,534);
 text(s,'Авторизация',60,110,440,45,25,true,C.green,'center');text(s,'Поиск по адресу и времени',700,110,500,45,25,true,C.green,'center');
}
{
 const s=slide('Бронирование места','Пользователь выбирает доступную ячейку, проверяет время и цену и отправляет подтверждение. Сервер повторяет проверки. Номер записи и состояние показываются только после успешного ответа. На изображениях фактические экраны одного успешного прогона. Источники: docs/screenshots/03-spaces.png, 04-confirmation.png, 05-booking.png.');
 for(const [stem,label,x] of [['03-spaces','Выбор места',65],['04-confirmation','Подтверждение',470],['05-booking','Результат',875]]){text(s,label,x,125,300,40,26,true,C.green,'center');await image(s,stem,x,177,300,510);}
}
{
 const s=slide('Серверная обработка подтверждения','Клиент не выбирает владельца и не передаёт доверенную цену. Сервер получает пользователя из JWT, разбирает интервал, проверяет активность места, вычисляет стоимость и выполняет INSERT. Исключающее ограничение защищает даже два одновременных запроса. После commit возвращается BookingDto. Источник: Store.book(), TimeSlot.parse(), Tokens и миграция V1.');
 ['JWT определяет пользователя','TimeSlot проверяет начало, шаг и длительность','Store получает тариф и рассчитывает цену','Транзакция и EXCLUDE обеспечивают согласованную запись','Успех возвращает детали; пересечение — HTTP 409'].forEach((t,i)=>text(s,`${i+1}. ${t}`,65,155+i*94,1150,75,30,i===3,i===3?C.green:C.ink));
}
{
 const s=slide('Результаты тестирования','Восемь модульных тестов проверили время и пароли. Тринадцать интеграционных тестов выполнены с PostgreSQL, включая одновременные запросы, права доступа и JWT. Два инструментальных Android-теста успешно прошли на AOSP ATD API 35. Повторный демонстрационный запуск также успешен, но не добавлен к числу уникальных тестов. Lint: 0 ошибок и 12 предупреждений. Нагрузочная проверка и все конфигурации устройств не заявляются. Источники: server/build/test-results, app/build/outputs/androidTest-results, .local/demo-test.log, lint-results-debug.txt.');
 table(s,[['Уровень','Тестов','Результат'],['Модульный','8','Успешно'],['PostgreSQL + API','13','Успешно'],['Android','2','Успешно']],60,170,820,330,[390,160,270]);
 text(s,'23',955,210,260,150,120,true,C.green,'center');text(s,'теста прошли',930,375,300,55,28,true,C.green,'center');
 text(s,'Конкурентная бронь: один успех, один конфликт, одна запись',60,555,1160,85,32,true);
}
{
 const s=slide('Обработка ошибок и локальное состояние','Различаются пустой результат, ошибка связи и конфликт бронирования. После неизвестного исхода записи клиент предлагает проверить список собственных броней. Состояние запроса восстанавливается при пересоздании Activity. История ограничена десятью уникальными элементами и разделена по аккаунтам. Сетевые ручные сценарии полностью не выполнялись, их наличие в коде не представлено как успешный тест. Источник изображения: docs/screenshots/11-empty-search.png.');
 await image(s,'11-empty-search',75,150,290,516);
 text(s,'Пустой ответ — отдельный экран\n\nОшибка поиска — повтор последнего запроса\n\nHTTP 409 — обновление доступности\n\nНеизвестный исход — проверка собственных броней',470,165,730,430,30);
}
{
 const s=slide('Результаты и дальнейшее развитие','Разработана учебная программная система: Android-клиент, собственный сервер и база данных. Подтверждены основной маршрут и согласованность бронирования. Каталог демонстрационный. Оплата, датчики, карта и управление въездом не подключены. Следующие шаги — административный интерфейс, несколько конфигураций Android, сценарии сетевых отказов и инфраструктура размещения. Макеты Figma исключены из текущей подготовки по просьбе пользователя. Источник изображения: docs/screenshots/09-dark-profile.png.');
 text(s,'Реализовано',60,170,700,55,36,true,C.green);
 text(s,'Полный клиент-серверный маршрут\nСобственная PostgreSQL и миграции\nЗащита от пересекающихся броней\nИстория поиска и две темы',60,250,760,230,31);
 text(s,'Развитие',60,520,700,50,32,true,C.green);
 text(s,'Администрирование, сетевые отказы,\nкарта и инфраструктурные интеграции',60,585,780,85,27);
 await image(s,'09-dark-profile',910,145,285,507);
}
{
 const s=slide('Демонстрация приложения','После доклада воспроизвести видео «Демонстрация Parkly.mp4». Длительность около 45 секунд, запись получена во время реального успешного инструментального прогона Android. На ней видны регистрация, поиск, подтверждение и отмена брони, профиль, тема и история. Это учебные данные. Для живого показа сначала запустить сервер и локальную БД по README.');
 text(s,'Регистрация → поиск → выбор места\nПодтверждение → отмена → история и тема',60,195,1160,190,43,true,C.green);
 text(s,'Файл: Демонстрация Parkly.mp4',65,465,1120,70,32);
 text(s,'Учебный каталог · денежные средства не списываются',65,575,1120,75,27,false,C.muted);
}

for(let i=0;i<p.slides.items.length;i++)text(p.slides.items[i],String(i+1),1180,676,40,24,16,false,C.muted,'right');
await fs.writeFile(path.join(build,'presentation.inspect.ndjson'),(await p.inspect({kind:'slide,textbox,table,image',maxChars:100000})).ndjson??'');
for(let i=0;i<p.slides.items.length;i++){
 const b=await p.export({slide:p.slides.items[i],format:'png',scale:1});
 await fs.writeFile(path.join(qa,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await b.arrayBuffer()));
}
// The Windows bundle's PDF alias is unavailable; export the verified PPTX via PowerPoint instead.
const candidate=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const final=path.join(root,'output/coursework/Презентация Parkly итог.pptx');
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:path.join(runtime,'python','python.exe'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','3','--require-native-table-slide','10'],explicitTotalSlideCount:13,requiredNativeTableOwnerSlides:[3,10],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(build,'validation-final.json')});
console.log('Created',p.slides.items.length,'slides:',final);
