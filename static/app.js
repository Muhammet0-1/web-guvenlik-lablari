'use strict';
const $ = id => document.getElementById(id);
const descriptions = {
  simple: 'GET basit bir istektir: preflight olmadan gider. İzin başlığı olmadığı için gövde JavaScript’e açılmaz.',
  denied: 'Tarayıcı önce OPTIONS gönderir. Preflight reddedilince PATCH göndermez.',
  allowed: 'OPTIONS izinlidir, PATCH gider ve son yanıttaki izin başlığı gövdeyi okunabilir kılar.',
  missing: 'OPTIONS izinlidir ve PATCH gider. Son yanıttaki CORS başlığı eksik olduğundan gövde okunamaz.'
};
$('uiOrigin').textContent = `Arayüz: ${location.origin}`;
$('apiOrigin').textContent = `API: ${window.LAB_API}`;
function explain() { $('explanation').textContent = descriptions[$('scenario').value]; }
$('scenario').addEventListener('change', explain); explain();
window.lastRun = null;
$('run').addEventListener('click', async () => {
  $('run').disabled = true; $('scenario').disabled = true;
  $('events').replaceChildren(); $('body').textContent = '—'; $('readable').textContent = 'Çalışıyor…';
  $('received').textContent = 'Kayıt bekleniyor'; $('readable').className = '';
  try {
    const scenario = $('scenario').value;
    const start = await fetch('/lab/start', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({scenario}), cache:'no-store'});
    if (!start.ok) throw new Error('Deney başlatılamadı');
    const run = await start.json(); $('runId').textContent = `Deneme kimliği: ${run.id}`;
    let readable = false, responseBody = null;
    try {
      const options = {mode:'cors', credentials:'omit', cache:'no-store'};
      if (scenario !== 'simple') Object.assign(options, {method:'PATCH', headers:{'Content-Type':'application/json','X-Lab-Run':run.id},body:JSON.stringify({marker:'SYNTHETIC-LAB'})});
      const response = await fetch(`${window.LAB_API}/exercise/${run.id}/${scenario}`, options);
      responseBody = await response.json(); readable = true;
    } catch (_) { /* The server log, not this error, establishes which requests arrived. */ }
    const logResponse = await fetch(`/lab/log?id=${run.id}`, {cache:'no-store'});
    if (!logResponse.ok) throw new Error('Sunucu kaydı alınamadı');
    const {events} = await logResponse.json();
    $('readable').textContent = readable ? 'Yanıt okunabildi' : 'Yanıt okunamadı';
    $('readable').className = readable ? 'good' : 'blocked';
    $('browserDetail').textContent = readable ? 'Fetch gövdeyi JavaScript’e açtı.' : 'Fetch başarısız oldu. Tek başına bu hata, isteğin sunucuya ulaşıp ulaşmadığını kanıtlamaz.';
    $('body').textContent = readable ? JSON.stringify(responseBody, null, 2) : 'Gövde JavaScript tarafından okunamadı.';
    $('received').textContent = events.length ? `${events.length} istek alındı` : 'İstek alınmadı';
    for (const event of events) { const li=document.createElement('li'); li.textContent=`${event.method} · ${event.scenario}`; $('events').append(li); }
    window.lastRun = {...run, readable, responseBody, events};
  } catch (error) { $('readable').textContent = 'Deney tamamlanamadı'; $('browserDetail').textContent = error.message; window.lastRun = {error:error.message}; }
  finally { $('run').disabled=false; $('scenario').disabled=false; }
});
