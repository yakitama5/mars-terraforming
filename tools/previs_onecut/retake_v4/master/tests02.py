"""01と同じ検査手順を、検証済みソースから閲覧版とZIP展開先の両方に適用する。"""
from pathlib import Path
from assemble import read, sha, save
from package02 import PREV, QA, EXPECTED, TOP

HERE=Path(__file__).resolve().parent


def source(name):
    path=HERE/name
    assert sha(path)==read(PREV)['sources'][name]
    return path.read_text()


def chrome():
    text=source('screening_test.cjs')
    start=text.index('const A=resolve')
    end=text.index('const report=')
    text=text[:start]+"""const mode=process.argv[2]
assert(['controls','playback','archive'].includes(mode))
const out=__dirname
const A=mode==='archive'?join(out,'unpacked','Dear_Mars_review_v4'):resolve(out,'../02')
const file=join(A,'Dear_Mars_review_v4.html')
const movie=join(A,'Dear_Mars_720p30_mb_v4.mp4')
const hash=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const approved=JSON.parse(fs.readFileSync(join(out,'package.json')))
const results={file,movie,html:hash(file),sha256:hash(movie),tests:[],errors:[],mode}
assert.equal(results.html,approved.assets['Dear_Mars_review_v4.html'])
assert.equal(results.sha256,approved.assets['Dear_Mars_720p30_mb_v4.mp4'])
"""+text[end:]
    text=text.replace("join(out,mode+'.json')","join(out,'chrome_'+mode+'.json')")
    text=text.replace("  if(mode==='smoke')await smoke(p)","  if(mode==='archive')await archive(p)")
    text=text.replace("x.startsWith('https:')).length,9","x.startsWith('https:')).length,15")
    text=text.replace("if(!r.url().startsWith('file:'))results.errors.push(r.url())",
                      "if(!r.url().startsWith(pathToFileURL(A).href+'/'))results.errors.push(r.url())")
    text=text.replace(" await p.evaluate(()=>{\n   const v=", """ assert.equal(await p.evaluate(()=>document.querySelector('video').currentSrc),pathToFileURL(movie).href)
 results.url=p.url()
 results.videoURL=pathToFileURL(movie).href
 await p.evaluate(()=>{
   const v=""")
    text=text.replace("await p.waitForFunction(g=>!video.seeking&&pending===null&&shown===g&&recent.at(-1)?.g===g,g)",
      """await p.waitForFunction(g=>!video.seeking&&pending===null&&shown===g&&recent.at(-1)?.g===g,g)
 const event=await p.evaluate(()=>recent.at(-1))
 assert.equal(event.g,g)
 assert(Math.abs(event.pts-(g-1)/30)<0.00001)
 ;(results.seek??=[]).push(event)""")
    text=text.replace(" await p.goto(pathToFileURL(file).href)", """ if(mode==='playback')await p.addInitScript(()=>{
   window.recent=[]
   document.addEventListener('loadstart',e=>{
     const v=e.target
     if(v?.tagName!=='VIDEO'||window.observing)return
     window.observing=true
     function sample(wall,x){
       recent.push({g:Math.round(x.mediaTime*30)+1,f:x.presentedFrames,wall,pts:x.mediaTime})
       v.requestVideoFrameCallback(sample)
     }
     v.requestVideoFrameCallback(sample)
   },true)
 })
 await p.goto(pathToFileURL(file).href)""")
    text=text.replace(" await p.evaluate(()=>{\n   const v=", " if(mode!=='playback')await p.evaluate(()=>{\n   const v=")
    text+="""
async function archive(p){
 const links=await p.evaluate(()=>[data.film,data.poster,...data.panels.flatMap(s=>[s.thumb,s.extra,...s.details.map(x=>x.path)]),
    ...data.cuts.flatMap(x=>[x.sheet,x.thumb,x.v3,x.v4]),...Array.from(document.querySelectorAll('a'),a=>a.getAttribute('href'))]
    .filter(x=>x&&!x.startsWith('https:')))
 const unique=[...new Set(links)].sort()
 assert.deepEqual(unique,Object.keys(approved.assets).filter(x=>!x.endsWith('.html')).sort())
 for(const x of unique){
   assert(resolve(A,x).startsWith(A+'/')&&!x.includes('study_only'))
   assert.equal(hash(join(A,x)),approved.assets[x])
 }
 put('links',unique.length)
 await p.click('#play')
 await p.waitForFunction(()=>shown>=30)
 await p.click('#play')
 await p.click('[data-view="1"]')
 await p.click('[data-id="10"]')
 await exact(p,2295)
 await p.keyboard.press('End')
 await exact(p,2735)
 await p.click('[data-view="2"]')
 await p.click('[data-id="16"]')
 await exact(p,2661)
 await p.keyboard.press('k')
 await p.waitForFunction(()=>!wants&&shown===2690)
 await exact(p,2690)
 await p.locator('.tile').first().click()
 await p.waitForFunction(()=>document.getElementById('large').naturalWidth>0)
 await p.click('#back')
 await exact(p,2675)
 await shot(p,'unpacked')
}
"""
    assert 'length,15' in text and 'results.videoURL=' in text
    (QA/'chrome.cjs').write_text(text)


def apple():
    text=source('screening_av.swift')
    text=text.replace('var hashes = Set<SHA256.Digest>()','var hashes = [String]()\n    var timestamps = [[Int64]]()')
    text=text.replace('hashes.insert(hash.finalize())','''hashes.append(Data(hash.finalize()).base64EncodedString())
        timestamps.append([pts.value,Int64(pts.timescale)])''')
    text=text.replace('count==3235 && hashes.count==3235','count==3235 && Set(hashes).count==3235')
    text=text.replace('["os":ProcessInfo','''["path":url.path,"frames":hashes,"pts":timestamps,
        "file_sha256":CommandLine.arguments[2],"os":ProcessInfo''')
    text=text.replace('try await inspect(URL(fileURLWithPath:CommandLine.arguments[1]))','''do {
    let url=URL(fileURLWithPath:CommandLine.arguments[1])
    let contents=try Data(contentsOf:url,options:.mappedIfSafe)
    let hex=SHA256.hash(data:contents).map {String(format:"%02x",$0)}.joined()
    try check(hex==CommandLine.arguments[2],"入力SHA")
    try await inspect(url)
} catch {
    FileHandle.standardError.write(Data("\\(error)\\n".utf8))
    exit(1)
}''')
    (QA/'av.swift').write_text(text)


if __name__=='__main__':
    chrome()
    apple()
    save(QA/'test_sources.json',{name:sha(QA/name) for name in ('chrome.cjs','av.swift')})
