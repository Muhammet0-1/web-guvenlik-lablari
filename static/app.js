'use strict';
const $ = id => document.getElementById(id);
const descriptions = {
  broken:'Yalnız /profile anahtarı kullanılır. İlk isteğin verisi ikinci kullanıcıya dönebilir: A → B ve B → A sıralarını deneyin.',
  context:'Anahtar, yol ve kullanıcı bağlamını birleştirir. Her kullanıcı kendi bölmesinde saklanır; tekrar kendi verisinde HIT alır.',
  public:'Katalog iki kullanıcı için de PUBLIC-CATALOG üretir. Ortak HIT bu senaryoda izolasyon ihlali değildir.',
  'no-store':'Her istek origin’den yeni veri üretir. Model cache kaydı oluşturmaz; tekrarlar da MISS kalır.'
};
let busy=false;
window.lastResult=null;
function setBusy(value){busy=value;for(const id of ['run','reset','scenario','user'])$(id).disabled=value;}
function explain(){$('explanation').textContent=descriptions[$('scenario').value];}
function render(data){
  $('stats').textContent=`${data.sequence} olay · ${data.cache_entries} cache kaydı · ${data.origin_calls} origin üretimi`;
  $('events').replaceChildren();
  for(const e of data.events){const tr=document.createElement('tr');tr.className=e.violation?'violation':'';for(const text of [e.sequence,e.user,e.key,e.status,e.origin_marker||'— (HIT)',e.returned_marker]){const td=document.createElement('td');td.textContent=text;tr.append(td);}$('events').append(tr);}
  const e=data.event;
  if(!e){$('decision').textContent='Temiz başlangıç';$('decision').className='';$('key').textContent='Anahtar henüz oluşmadı.';$('origin').textContent='—';$('originDetail').textContent='MISS olursa yeni veri üretilir.';$('returned').textContent='—';$('returned').className='';$('verdict').textContent='Tüm olaylar ve cache kayıtları temizlendi.';return;}
  $('decision').textContent=e.status;$('decision').className=e.status==='HIT'?'good':'neutral';
  $('key').textContent=`${e.key}${e.stored?'':' · saklanmadı'}`;
  $('origin').textContent=e.origin_marker||'Çağrılmadı';
  $('originDetail').textContent=e.origin_marker?`Yeni üretim #${e.returned_generation}`:'HIT: önceki üretim cache’den döndü.';
  $('returned').textContent=e.returned_marker;$('returned').className=e.violation?'bad':'good';
  $('verdict').textContent=e.violation?`İzolasyon ihlali · beklenen: ${e.expected_marker}`:(e.scenario==='public'?'Ortak public veri · ihlal değil':`Kendi sentetik verisi · ${e.user}`);
}
async function post(path,body){const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),credentials:'omit',cache:'no-store'});if(!response.ok)throw new Error('Yerel model isteği reddetti.');return response.json();}
async function perform(path,body){if(busy)return;setBusy(true);window.lastResult=null;try{const data=await post(path,body);render(data);window.lastResult=data;}catch(error){$('decision').textContent='Deney tamamlanamadı';$('key').textContent=error.message;window.lastResult={error:error.message};}finally{setBusy(false);}}
$('run').addEventListener('click',()=>perform('/lab/request',{scenario:$('scenario').value,user:$('user').value}));
$('reset').addEventListener('click',()=>perform('/lab/reset',{}));
$('scenario').addEventListener('change',()=>{explain();perform('/lab/reset',{});});
explain();
