// retake_v6/master/room_native.swift が開いたローカルの index.html 内で実行。
const el = id => document.getElementById(id);
const player=el("movie");
const results=[];
player.muted=true;
async function until(ok, title){
  const start=performance.now();
  while(!ok()){
    if(performance.now()-start>9000 || player.error)
      throw Error([title,player.readyState,player.currentTime,player.error?.message,el('frame').value].join(" / "));
    await new Promise(done=>setTimeout(done,32));
  }
  results.push(title);
}
function frameAt(g,first=1){
  return until(()=>player.paused && player.readyState>=(g===first?1:2) && !player.seeking &&
    Math.floor(player.currentTime*30+.00001)+first===g &&
    Number(el('frame').value)===g && Number(el('seek').value)===g, "G"+g);
}
function jump(section,g,first=1){
  el(section).querySelector('[data-g="'+g+'"]').click();
  return frameAt(g,first);
}
await frameAt(1);
el("start").click();
await until(()=>!player.paused && player.currentTime>.55,"冒頭の再生");
player.pause();
for (const g of [1231,1321,1501,1621,1741,1891,2011,2281]) await jump("rail",g);
for (const g of [1230,1566,1713,2138,2551,3177,3327,3678]) await jump("events",g);
el("prev").click(); await frameAt(3677);
el("next").click(); await frameAt(3678);
el("seek").value=4504;
el("seek").dispatchEvent(new Event("input"));
await frameAt(4504);
const modes=el("modes").children;
if(modes.length===4){
  const selectAt=async(i,name,g,first=1)=>{
    modes[i].click();
    await until(()=>player.currentSrc.endsWith(name) && player.readyState>=1,name);
    await frameAt(g,first);
  };
  await selectAt(1,"Dear_Mars_v9_preview.mp4",4504);
  await jump("chapters",3254);
  await selectAt(2,"Dear_Mars_v9_voyage.mp4",1231,1231);
  await jump("events",2138,1231);
  await selectAt(3,"Dear_Mars_720p30_mb_v9.mp4",2138);
  await selectAt(0,"Dear_Mars_720p30_mb_v9_sfx.mp4",2138);
}
el("home").click();
await frameAt(1);
await until(()=>el("err").hidden && document.documentElement.scrollWidth<=innerWidth &&
  Array.from(document.images).every(i=>i.complete&&i.naturalWidth>0),"縮小画・横幅・エラーなし");
if(window.testErrors.length) throw Error(JSON.stringify(window.testErrors));
return JSON.stringify({results,errors:window.testErrors,agent:navigator.userAgent,modes:modes.length});
