// V6のWKWebView試験器から評価。ファイル読込・再生・シークを実機のデコーダで検査。
const $=s=>document.querySelector(s);
const film=$('video'), voice=$('audio');
film.muted=voice.muted=true;
const proof=[];
const wait=async (test,label,max=11000)=>{
  const start=performance.now();
  while(!test()){
    if(performance.now()-start>max)throw new Error(label+' / '+film.currentTime+' / '+film.readyState+' '+$('#frame').textContent+' '+$('#notice').textContent);
    await new Promise(ok=>setTimeout(ok,35));
  }
  proof.push(label);
};
const go=async g=>{
  $('#stamp').click();
  $('#cue').value='G'+g;
  $('#goForm').requestSubmit();
  await at(g);
};
const at=async g=>wait(()=>!film.seeking && film.readyState>=2 && film.paused &&
   Math.floor(film.currentTime*30+.0005)+1===g && Number($('#seek').value)===g,'G'+g);
await wait(()=>film.readyState>=1&&$('#poster img').naturalWidth>0,'読込');
$('#poster').click();
await wait(()=>!film.paused&&film.currentTime>.42,'本編');
$('#toggle').click();
await go(1471);
$('#next').click(); await at(1472);
$('#prev').click(); await at(1471);
await go(2053);
$('[data-mode=old]').click();await at(2008);
$('[data-mode=pair]').click();await at(2053);
await wait(()=>film.videoWidth/film.videoHeight>3.54 && film.muted,'左右比較');
await wait(()=>$('#labels span').textContent.endsWith('G2008') &&
    $('#labels span:last-child').textContent.endsWith('G2053'),'点火時刻の対照');
$('#toggle').click();await wait(()=>!film.paused&&film.currentTime>68.67,'比較の再生');
$('#toggle').click();
$('[data-mode=new]').click();
await wait(()=>!film.seeking&&film.readyState>1&&film.videoWidth/film.videoHeight<2,'V7へ');
await go(2374);
$('[data-mode=old]').click();await at(2630);
$('[data-mode=new]').click();await at(2374);
$('#joints button:nth-child(5)').click();
await wait(()=>!film.paused&&film.currentTime>75.7&&film.currentTime<76.5,'発射から月面へ');
await at(2295);
$('#spots button:nth-child(5)').click();
await wait(()=>$('#stillOld').naturalWidth>0 && $('#stillNew').naturalWidth>0,'接写の比較');
$('#spots button:nth-child(3)').click();
$('#moments button:nth-child(2)').click();
await wait(()=>$('#stillOld').complete && $('#stillNew').complete &&
    $('#stillNew').naturalWidth===640 && $('#stillOld').naturalWidth===640 &&
    $('#left').textContent==='V6 01:12:15' && $('#right').textContent==='V7 01:14:00','同じ画角での霜');
$('#locate').click();await at(2221);
await voice.play();
await wait(()=>voice.currentTime>.17,'管制音声');
voice.pause();
await go(3200);
$('#toggle').click();
await wait(()=>!film.paused && film.currentTime<1.8,'末尾から先頭');
film.pause();
if (window.testErrors.length) throw new Error(JSON.stringify(window.testErrors));
return JSON.stringify({ok:true,proof,uri:location.protocol,errors:window.testErrors});
