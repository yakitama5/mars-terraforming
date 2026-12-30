// room_native.swift からローカル試写室を開く。外部の通信は WebKit 側でも遮断する。
const q = s => document.querySelector(s);
const film = q('video'), data = window.screeningData, tests = [];
film.muted = true;
const pause = ms => new Promise(done=>setTimeout(done,ms));
const verify = async (predicate,title)=>{
  const start = performance.now();
  while (!predicate()) {
    if (performance.now()-start > 10000)
      throw new Error(title+' / '+film.readyState+' / '+film.currentTime+' / '+q('#frame').textContent+' / '+q('#error').textContent);
    await pause(40);
  }
  tests.push(title);
};
const frame = (g,action) => verify(()=>film.paused && film.readyState>=(g===1?1:2) && !film.seeking &&
   Math.floor(film.currentTime*30+.00001)+1===g && Number(q('#frame').textContent.slice(1))===g,action);
const go = async (selector,g,title)=>{
  q(selector).click();
  await verify(()=>!film.paused && !film.seeking && film.currentTime>=(g+1)/30 && film.currentTime<(g+60)/30,title);
  film.pause();
};
await frame(1,'本編の冒頭');
await go('#start',1,'映像と音声の再生');
await go('#chapters button:nth-child(6)',2265,'月面の開始');
await go('#cues button[data-g="2007"]',2007,'点火の頭出し');
q('#seek').value = 2007;
q('#seek').dispatchEvent(new Event('input'));
await frame(2007,'点火');
q('#prev').click();
await frame(2006,'1コマ戻る');
q('#next').click();
await frame(2007,'1コマ進む');
await go('#cues button[data-g="1857"]',1857,'V8 の five');
q('#seek').value = 2007;
q('#seek').dispatchEvent(new Event('input'));
await frame(2007,'V8 の点火に戻る');
for (const [key,g] of [['prior',2053],['pair',2007],['light',2007],['main',2007]]){
  q('[data-version="'+key+'"]').click();
  await frame(g,key);
  await verify(()=>film.currentSrc.endsWith(data.versions[key].file),key+' の実ファイル');
  if (key==='prior') {
    await go('#cues button[data-g="1951"]',1951,'V7 の five');
    q('#seek').value = 2053;
    q('#seek').dispatchEvent(new Event('input'));
    await frame(2053,'V7 の点火に戻る');
  }
}
q('#still').value = '11';
q('#still').dispatchEvent(new Event('change'));
q('#angles button:nth-child(2)').click();
await verify(()=>['#old','#new'].every(s=>q(s).complete && q(s).naturalWidth===1280),'原寸比較');
q('#locate').click();
await frame(2007,'画像から本編に移動');
await verify(()=>document.documentElement.scrollWidth<=innerWidth,'横幅');
if (window.testErrors.length) throw new Error(JSON.stringify(window.testErrors));
return JSON.stringify({tests,errors:window.testErrors,agent:navigator.userAgent});
