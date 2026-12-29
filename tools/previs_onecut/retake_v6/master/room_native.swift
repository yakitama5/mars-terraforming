// macOS の WebKit で試写室を開き、外への通信なしで復号と実際の再生位置を検査する。
import AppKit
import WebKit

@MainActor final class Screening: NSObject, WKNavigationDelegate {
    let view: WKWebView
    let panel: NSPanel
    let folder: URL
    let root: URL
    let probe: String

    init(_ args: [String]) throws {
        root = URL(fileURLWithPath:args[1], isDirectory:true).resolvingSymlinksInPath()
        folder = URL(fileURLWithPath:args[2], isDirectory:true).resolvingSymlinksInPath()
        precondition(folder.path == root.path || folder.path.hasPrefix(root.path + "/"))
        probe = try String(contentsOfFile:args[3], encoding:.utf8)
        let c = WKWebViewConfiguration()
        c.websiteDataStore = .nonPersistent()
        c.allowsAirPlayForMediaPlayback = false
        c.mediaTypesRequiringUserActionForPlayback = []
        if #available(macOS 14, *) { c.preferences.inactiveSchedulingPolicy = .none }
        let script = "window.testErrors=[];addEventListener('error',e=>testErrors.push(e.message||'resource'),true)"
        c.userContentController.addUserScript(WKUserScript(source:script,injectionTime:.atDocumentStart,forMainFrameOnly:true))
        view = WKWebView(frame:NSRect(x:0,y:0,width:1366,height:800), configuration:c)
        panel = NSPanel(contentRect:view.frame, styleMask:[.borderless,.nonactivatingPanel],backing:.buffered, defer:false)
        panel.isReleasedWhenClosed = false
        panel.ignoresMouseEvents = true
        panel.hasShadow = false
        panel.isFloatingPanel = false
        panel.alphaValue = 0
        panel.contentView = view
        panel.orderBack(nil)
        super.init()
        view.navigationDelegate = self
    }
    func run() {
        let rules = #"[{"trigger":{"url-filter":"^https?://.*"},"action":{"type":"block"}}]"#
        let cache = URL(fileURLWithPath:CommandLine.arguments[4],isDirectory:true)
        let store = WKContentRuleListStore(url:cache)
        store?.compileContentRuleList(forIdentifier:"LocalFilmTest",encodedContentRuleList:rules) { [self] block, error in
            guard let filter=block else { fail(String(describing:error)) }
            view.configuration.userContentController.add(filter)
            view.loadFileURL(folder.appendingPathComponent("index.html"),allowingReadAccessTo:root)
        }
        let timeout: Double = CommandLine.arguments.count == 6 && CommandLine.arguments[5] == "full" ? 165 : 80
        DispatchQueue.main.asyncAfter(deadline:.now()+timeout) { [self] in fail("検査が時間内に終わらなかった") }
    }
    func fail(_ message:String) -> Never {
        FileHandle.standardError.write(Data((message + "\n").utf8))
        exit(1)
    }
    func webView(_ view: WKWebView, decidePolicyFor action:WKNavigationAction,decisionHandler:@escaping (WKNavigationActionPolicy)->Void) {
        guard let u=action.request.url,u.isFileURL,u.resolvingSymlinksInPath().path.hasPrefix(root.path + "/") else {
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }
    func webView(_ view: WKWebView, didFinish navigation: WKNavigation!) {
        view.callAsyncJavaScript(probe, arguments:[:], in:nil, in:.page) { [self] result in
            switch result {
            case .failure(let e): fail(String(describing:e))
            case .success(let v):
                guard let report=v as? String else { fail("検査結果がない") }
                print(report)
                exit(0)
            }
        }
    }
}

@main
struct LocalScreen {
    @MainActor static func main() throws {
        let app = NSApplication.shared
        app.setActivationPolicy(.prohibited)
        let test = try Screening(CommandLine.arguments)
        test.run()
        withExtendedLifetime(test) { app.run() }
    }
}
