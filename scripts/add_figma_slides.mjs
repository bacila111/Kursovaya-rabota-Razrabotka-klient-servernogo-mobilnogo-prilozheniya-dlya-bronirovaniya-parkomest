import fs from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
export default async function({presentation:p}) {
 const root=fileURLToPath(new URL('../',import.meta.url));
 const bg='#F5F6F0',green='#155C49',ink='#18221C',muted='#526458';
 function text(s,t,x,y,w,h,size=30,bold=false,color=ink){
  const q=s.shapes.add({geometry:'textbox',name:t.slice(0,40),position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  q.text=t;q.text.style={fontSize:size,typeface:'Arial',bold,color,verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};return q;
 }
 const url='https://www.figma.com/proto/RFzTx1e3DEMdPogUC5KrQ1/Parkly?node-id=4-14&starting-point-node-id=4%3A14';
 const original=p.slides.items.slice();
 const a=p.slides.add();a.background.fill=bg;text(a,'Макеты интерфейса в Figma',60,38,1160,70,44,true);
 const names=['Вход','Поиск парковок','Выбор места','Тёмный профиль'];
 for(let i=0;i<4;i++){
  const x=60+i*302;text(a,names[i],x,125,275,40,25,true,green);
  const bytes=await fs.readFile(root+'/docs/figma/'+names[i]+' — Figma.png');
  a.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',alt:'Макет Figma: '+names[i],fit:'contain',position:{left:x,top:175,width:250,height:480}});
 }
 a.speakerNotes.text='Макеты подготовлены 19.11.2026 в Figma: 32 редактируемых экрана 360 × 800, по 16 состояний в каждой теме. Здесь показаны четыре экспорта из исходного файла. Макеты демонстрируют визуальное проектирование. Фактические экраны работающего Android-клиента представлены на следующих слайдах. Источник: https://www.figma.com/design/RFzTx1e3DEMdPogUC5KrQ1/Parkly .';
 a.moveTo(6);
 const b=p.slides.add();b.background.fill=bg;text(b,'Переходы прототипа Figma',60,38,1160,70,44,true);
 const labels=['Вход','Поиск','Выбор места','Подтверждение','Детали брони','Диалог отмены','Отменённая бронь','Мои брони','Профиль'];
 const positions=labels.map((_,i)=>i<5?[60+i*240,160]:[1020-(i-5)*240,350]);
 for(let i=0;i<labels.length;i++){
  const [x,y]=positions[i];b.shapes.add({geometry:'rect',position:{left:x,top:y,width:200,height:95},fill:'#FFFFFF',line:{fill:green,width:2}});
  text(b,labels[i],x+13,y+25,174,65,24,true,green);
  if(i<4)b.shapes.add({geometry:'rightArrow',position:{left:x+207,top:y+38,width:26,height:18},fill:green,line:{fill:'none',width:0}});
  else if(i===4)b.shapes.add({geometry:'downArrow',position:{left:x+91,top:y+110,width:18,height:65},fill:green,line:{fill:'none',width:0}});
  else if(i<8)b.shapes.add({geometry:'leftArrow',position:{left:x-33,top:y+38,width:26,height:18},fill:green,line:{fill:'none',width:0}});
 }
 text(b,'32 экрана, две темы, 36 переходов',60,520,1160,50,31,true,green);
 text(b,'Поля и данные демонстрационные. Нажатие на экран продолжает маршрут.',60,580,1160,50,25,false,muted);
 const link=text(b,'Открыть интерактивный прототип Figma',60,645,1060,38,25,true,green);link.hyperlink={uri:url,isExternal:true};
 b.speakerNotes.text='Показан основной демонстрационный маршрут. Вход и регистрация связаны взаимными ссылками. Профиль переключает тему. История, пустой поиск, ошибка сети, загрузка и интервал возвращают к поиску. Конфликт возвращает к выбору места. Переходы основной цепочки привязаны к экрану, поля статические, данные состояний не синхронизируются, настоящая авторизация в Figma не выполняется. Прототип: '+url;
 b.moveTo(7);
 for(let i=6;i<original.length;i++){
  for(const v of original[i].shapes.items)if(String(v.text)===String(i+1))v.text=String(i+3);
 }
 original[11].speakerNotes.text=String(original[11].speakerNotes.text).replace('Макеты Figma исключены из текущей подготовки по просьбе пользователя.','Макеты Figma и демонстрационный прототип включены в материалы 19.11.2026.');
 text(a,'7',1180,676,40,24,16,false,muted);text(b,'8',1180,676,40,24,16,false,muted);
 return {slideCount:p.slides.items.length};
}
