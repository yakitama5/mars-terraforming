// retake_v6/master/room_native.swift で索引をオフライン検査する。
const elem = key => document.getElementById(key);
const report = [];
function check(ok,label) {
  if (!ok) throw Error(label);
  report.push(label);
}
function seek(text,n) {
  elem("prompt").value=text;
  elem("search").dispatchEvent(new Event("submit",{cancelable:true}));
  check(elem("number").textContent==="G"+n && Number(elem("seek").value)===n,"位置 "+n);
}
elem("handoff").open=true;
seek("01:11:07",2138);
check(elem("memo").textContent.includes("G2138　01:11:07"),"修正メモの時刻");
seek("G1231",1231);
elem("prev").click();
check(elem("number").textContent==="G1230","前のコマ");
elem("next").click();
check(elem("number").textContent==="G1231","次のコマ");
for(const opt of Array.from(elem("quick").options).slice(1)){
  elem("quick").value=opt.value;
  elem("quick").dispatchEvent(new Event("change"));
  check(elem("number").textContent==="G"+opt.value,"目印 "+opt.value);
}
seek("02:30:03",4504);
seek("02:30:04",4504);
check(!elem("failure").hidden, "末尾を越える時刻");
seek("G3327",3327);
check(elem("sounds").textContent.includes("ignition")&&elem("sounds").textContent.includes("中央点火の衝撃"),"管制と点火");
check(elem("memo").textContent.includes("timeline.html#g3327")&&elem("memo").textContent.includes("中央点火の衝撃"),"点火の修正依頼");
elem("handoff").open=false;
const ix=JSON.parse(elem("data").textContent);
check(ix.frames.length===4504&&ix.frames.every((r,i)=>r.G===i+1&&r.sample===i*1600&&r.image&&r.camera&&r.raw),"全コマ");
if(ix.frames[0].take!=="検査用"){
  for(const [n,name] of [[917,"Bed01/0917.npz"],[1320,"shore/1342.json"],[2009,"objective/camera/2009.json"],
    [2009,"cut07.blend"],[2011,"cut06.blend"],[2011,"voyage_occhiale_sleeve_8k.fbx"],[2400,"clear_moon/0124.png"],
    [3253,"Jetty01"],[3921,"Traverse01"]]){
    seek("G"+n,n);
    check(elem("more").textContent.includes(name),"別撮り "+n+" "+name);
  }
  for(const [n,name] of [[105,"orbit.py"],[1278,"tidal.py"],[2281,"原板・別名保存"],[2954,"編集用セット"],[820,"stage.blend"],[1321,"voyage_carrack_hull_8k.fbx"],
    [1741,"voyage_occhiale_sleeve_8k.fbx"],[2281,"cut07.blend"],[2802,"animated.blend"],[3582,"mist.py"],[3678,"flight.py"],[4504,"returning.py"]]){
    seek("G"+n,n);
    check(elem("image").textContent.includes(name),"参照先 "+name);
  }
}
if(ix.board){
  check(["comparison","cuts","priorFrame","afterFrame"].every(k=>elem("proposal").contains(elem(k))),"比較枠内の操作");
  elem("proposal").open=true;elem("handoff").open=true;
  const buttons=elem("cuts").children,seen=new Set();
  check(buttons.length===12 && !elem("proposal").hidden,"パターン13の12カット");
  for(const [i,cut] of ix.board.cuts.entries()){
    buttons[i].click();
    await elem("panel").decode();
    check(elem("panel").naturalWidth===1344 && elem("number").textContent==="G"+cut.first
          &&elem("panelTitle").textContent.endsWith(cut.title),"絵コンテ "+cut.n);
    check(elem("memo").textContent.includes(cut.path),"修正メモ 新"+cut.n);
    for(const ref of elem("materials").children){
      ref.click();await elem("full").decode();
      check(elem("artwork").open&&elem("full").naturalWidth>=1024,"原寸 "+ref.textContent);
      seen.add(elem("source").textContent);elem("artwork").close();
    }
    seek("G"+cut.last,cut.last);
    check(elem("extent").textContent.includes("〜"+cut.last+"　"),"末尾 新"+cut.n);
  }
  check(seen.size===9,"参照9枚");
  for(const [id,n] of [["priorFrame",1290],["afterFrame",2371]]){
    elem(id).click();
    check(elem("number").textContent==="G"+n && elem("comparison").hidden &&
          !elem("memo").textContent.includes("パターン13"),"仮割り外 "+n);
  }
  elem("proposal").open=false;
  elem("handoff").open=false;
}
if(ix.library?.length){
  check(!elem("models").hidden && elem("matches").children.length===ix.library.length,"全モデルの表示");
  elem("modelFilter").value="望遠鏡";elem("modelFilter").dispatchEvent(new Event("input"));
  check(elem("matches").textContent.includes("voyage_occhiale_sleeve_8k.fbx") &&
        elem("matches").textContent.includes("04　Dear_Mars_models.zip"),"モデルの照合先");
  seek("G1741",1741);
  check(elem("image").textContent.includes("02　Dear_Mars_print_b.zip") &&
        elem("image").textContent.includes("03　Dear_Mars_shot_b.zip"),"原画と原撮の書庫");
}
for(const button of elem("chapters").children) {
  button.click();
  check(button.getAttribute("aria-current")==="true","章 "+button.textContent);
}
check(elem("chapters").children.length===7,"章数");
check(document.documentElement.scrollWidth<=innerWidth+1,"横幅");
check(!!window.crypto?.subtle,"SHA-256");
const saved=data.movies;
try {
  data.movies=[{name:"unit",bytes:6,block:3,parts:Array(2).fill("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")}];
  const good=await verify(new Blob(["abcabc"]),serial);
  check(good.name==="unit","同一の内容");
  await openFile(new Blob(["abcabd"]));
  check(!elem("failure").hidden&&elem("failure").textContent.includes("内容が異なる")&&elem("video").hidden,"同じ容量の別ファイル");
} finally {
  data.movies=saved;
}
check(window.testErrors.length===0,"例外なし");
return JSON.stringify(report);
