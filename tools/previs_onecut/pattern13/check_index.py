"""改訂1のオフライン検査に改訂2の撮影先、撮影時刻と差分書庫を指定する。"""
from pathlib import Path


def script():
    path=Path(__file__).resolve().parents[1]/'current/timeline_check.js'
    src=path.read_text(encoding='utf8')

    def change(a,b,new):
        nonlocal src
        if src.count(a)!=1 or src.count(b)!=1 or src.index(a)>=src.index(b):
            raise ValueError('試写検査の変更を確認 '+a)
        src=src[:src.index(a)]+new+src[src.index(b):]

    change('if(ix.frames[0].take', 'if(ix.board){', r"""
check(document.title.includes("改訂2"),"改訂2の編集索引");
check(ix.movies.length===3 && ix.board.cuts.length===12,"試写と絵コンテ");
for(const [n,term] of [[917,"Bed01/0917.npz"],[2400,"clear_moon/0124.png"],[3253,"Jetty01"],[3921,"Traverse01"]]){
  seek("G"+n,n);
  check(elem("more").textContent.includes(term),"改訂1の原板 "+n);
}
const checks=[[1291,"sea/orbit"],[1710,"sea/orbit"],[1711,"bench/workshop"],[2010,"bench/workshop"],
              [2011,"window/observation"],[2266,"window/observation"],[2313,"optics/moon"],
              [2314,"optics/moon"],[2370,"optics/moon"]];
for(const [n,term] of checks){
  seek("G"+n,n);
  const image=elem("image").textContent,more=elem("more").textContent;
  const person=n<1711?"navigator":"astronomer";
  check(image.includes("pattern13/"+term+".py")&&image.includes("set.blend"),"撮影コードとセット "+n);
  check(elem("plan").textContent.includes("produce.py Fix"+n+" "+n)
        &&elem("query").textContent.includes("index13.py "+ix.show+" --at "+n+" --verify"),"照合と再撮影 "+n);
  if(n<=2313) {
    check(image.includes(person+"_8k.fbx")&&image.includes(person+"_8k_rigged.fbx")
          &&more.includes("/Tripo/"+person+"/"),"人物と生成記録 "+n);
  }
}
for(const [n,key] of [[1534,"G1546〜1567"],[1567,"G1546〜1567"],[1961,"砂床"],[1985,"下受け"],
                     [2214,"示指"],[2256,"光点"],[2371,"改訂1"]]){
  seek("G"+n,n);
  check(elem("alert").textContent.includes(key),"演出の目印 "+n);
}
for(const n of [1290,2371]){
  seek("G"+n,n);
  check(elem("plan").textContent.includes("current/reshoot.py"),"改訂1の撮り直し "+n);
}
const windowMoon=ix.frames.filter(r=>r.G>=1291&&r.G<=2370&&r.worksets.length===2);
check(windowMoon.length===48&&windowMoon.every((r,i)=>r.G===2266+i&&r.layers.length===1
      &&r.worksets.every(p=>p.endsWith("set.blend"))),"筒と月の48組");
""")
    change('  seek("G1741",1741);','for(const button of elem("chapters")',r"""
  for(const [name,part] of [["航海士","navigator"],["天文学者","astronomer"]]){
    elem("modelFilter").value=name;
    elem("modelFilter").dispatchEvent(new Event("input"));
    const text=elem("matches").textContent;
    check(text.includes(part+"_8k.fbx")&&text.includes(part+"_8k_rigged.fbx")&&
          text.includes("04　Dear_Mars_r2_figures.zip"),"8K人物の書庫 "+name);
  }
  for(const [n,take] of [[1461,"sea"],[1741,"bench"],[2254,"window"],[2332,"moon"]]){
    seek("G"+n,n);
    const text=elem("image").textContent;
    check(text.includes("02　Dear_Mars_r2_edit.zip")&&text.includes("03　Dear_Mars_r2_camera.zip")&&
          text.includes("03　Dear_Mars_r2_"+take+".zip"),"再撮影の参照先 "+n);
  }
  seek("G2266",2266);
  check(elem("image").textContent.includes("Dear_Mars_r2_window.zip")&&
        elem("more").textContent.includes("Dear_Mars_r2_moon.zip"),"二重露光の書庫");
}
""")
    return src.replace('仮割り外 ','パターン13の外 ')


if __name__=='__main__':
    print(script())
