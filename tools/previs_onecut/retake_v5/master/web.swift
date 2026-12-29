// macOS標準のWebKitで同じローカルHTMLを開く。個人の閲覧データと音声出力は使わない。
import AppKit
import WebKit
import Foundation

@MainActor final class Rehearsal: NSObject, WKNavigationDelegate {
    let browser: WKWebView
    let panel: NSPanel
    let folder: URL
    let trial: Bool
    var finished = false
    override init() {
        let config = WKWebViewConfiguration()
        if #available(macOS 14, *) { config.preferences.inactiveSchedulingPolicy = .none }
        config.websiteDataStore = .nonPersistent()
        config.mediaTypesRequiringUserActionForPlayback = []
        let diagnostic=WKUserScript(source:"window.errors=[];window.addEventListener('error',e=>errors.push(e.message+' at '+e.lineno))",injectionTime:.atDocumentStart,forMainFrameOnly:true)
        config.userContentController.addUserScript(diagnostic)
        browser = WKWebView(frame:NSRect(x:0, y:0, width:1440, height:900), configuration:config)
        panel = NSPanel(contentRect:browser.frame, styleMask:[.borderless,.nonactivatingPanel],backing:.buffered, defer:false)
        panel.isReleasedWhenClosed=false
        panel.ignoresMouseEvents=true
        panel.hasShadow=false
        panel.isFloatingPanel=false
        panel.alphaValue=0
        panel.contentView=browser
        panel.orderBack(nil)
        folder = URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true).standardizedFileURL
        trial = CommandLine.arguments[2]=="test"
        super.init()
        browser.navigationDelegate = self
    }
    func begin() {
        let file = folder.appendingPathComponent(trial ? "v5_retake_assets/baseline/ui/test.html" : "v5_retake_assets/master/Dear_Mars_review_v5.html")
        browser.loadFileURL(file,allowingReadAccessTo:folder)
        DispatchQueue.main.asyncAfter(deadline:.now()+50) { [self] in
            if !finished { abort("WebKitの読み込み時間を超過") }
        }
    }
    func abort(_ reason:String) -> Never {
        FileHandle.standardError.write(Data((reason+"\n").utf8))
        exit(1)
    }
    func webView(_ view:WKWebView, didFail navigation:WKNavigation!, withError error:Error) {
        abort(error.localizedDescription)
    }
    func webView(_ view:WKWebView, didFailProvisionalNavigation navigation:WKNavigation!, withError error:Error) {
        abort(error.localizedDescription)
    }
    func webView(_ view:WKWebView, decidePolicyFor action:WKNavigationAction,decisionHandler:@escaping (WKNavigationActionPolicy) -> Void) {
        guard let url=action.request.url,url.isFileURL,url.path.hasPrefix(folder.path+"/") else {
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }
    func webView(_ view:WKWebView, didFinish navigation:WKNavigation!) {
        FileHandle.standardError.write(Data("ローカルHTMLをロード\n".utf8))
        let probe = #"""
        const get=id=>document.getElementById(id)
        const video=get('movie')
        if (!video) throw new Error("movieなし")
        video.muted=true
        const report={platform:navigator.userAgent,seeks:[]}
        const state=()=>[document.visibilityState,document.querySelectorAll('.chip').length,video.src,video.currentSrc,video.networkState,video.error?.message,window.errors?.join(' ')].join(' / ')
        const spec=JSON.parse(get("data").textContent)
        const wait=dt=>new Promise(done=>setTimeout(done,dt))
        async function until(test,label){
           const limit=Date.now()+5700
           while(Date.now()<limit){
              if(test())return
              if(video.error)throw new Error(video.error.message||'動画を開けません')
              await wait(50)
           }
           throw new Error([label,state(),video.currentTime,video.readyState,video.paused,get('scrub').value].join(' '))
        }
        if(window.errors.length||!video.src) throw new Error('スクリプト '+state())
        get('begin').click()
        await until(()=>!video.paused&&video.currentTime>.24,'冒頭の再生')
        video.pause()
        report.start=video.currentTime
        async function check(mode,g){
          const frame=mode==='old' ? spec.match[g-1]:g
          const width=mode==='pair'&&!trial?2560:1280
          const length=mode==='old'||trial?spec.oldMarks.at(-1):spec.marks.at(-1)
          await until(()=>!video.seeking&&video.paused&&video.readyState>=2&&
             parseInt(get('scrub').value)===frame&&Math.abs(30*video.currentTime-frame+1)<.65&&video.videoWidth===width&&
             Math.abs(video.duration*30-length)<.1&&video.currentSrc.endsWith(spec.urls[mode].split('/').at(-1)),mode+' '+frame)
          report.seeks.push({mode,frame,currentTime:video.currentTime,width:video.videoWidth,height:video.videoHeight})
        }
        document.querySelector('[data-tab=notes]').click()
        for(const i of [0,1,2,3,4,5,6,7]){
           document.querySelectorAll('.frame')[i].click()
           await check('sfx',spec.notes[i].frame)
        }
        const g=spec.notes[7].frame
        for(const mode of ['silent','old','pair','sfx']){
           document.querySelector('[data-mode='+mode+']').click()
           await check(mode,g)
        }
        report.overflow=document.documentElement.scrollWidth-innerWidth
        report.soundCount=spec.sounds.length
        report.volume=video.volume
        if(report.overflow>0||!get('error').hidden)throw new Error('レイアウトまたは読込エラー')
        return JSON.stringify(report)
        """#
        view.callAsyncJavaScript(probe, arguments:["trial":trial],in:nil,in:.page) { [self] result in
            finished=true
            switch result {
            case .failure(let error): abort(String(describing:error))
            case .success(let data):
                guard let s=data as? String else {abort("WebKit 結果なし")}
                let id=CommandLine.arguments[2]
                guard trial || (id.count==2 && Int(id) != nil) else {abort("試写の識別子")}
                let destination=folder.appendingPathComponent(trial ? "v5_retake_assets/baseline/ui" : "v5_retake_assets/E/"+id+"/ui")
                do {
                    try FileManager.default.createDirectory(at:destination,withIntermediateDirectories:true)
                    try Data(s.utf8).write(to:destination.appendingPathComponent("webkit.json"), options:.atomic)
                } catch { abort(error.localizedDescription) }
                print("WebKitの再生と位置の検査完了")
                exit(0)
            }
        }
    }
}

@main
struct WebCheck {
    @MainActor static func main(){
        let app=NSApplication.shared
        app.setActivationPolicy(.prohibited)
        let rehearsal=Rehearsal()
        rehearsal.begin()
        withExtendedLifetime(rehearsal){app.run()}
    }
}
