import SwiftUI
import WebKit

/// Il sito dentro l'app. Le pagine di rakings.github.io restano nell'app; tutti gli altri link
/// (RK9, Battlefy, Limitless, social...) si aprono in Safari, come nell'app Android.
final class Sito: NSObject, ObservableObject, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    static let base = URL(string: "https://rakings.github.io/VGCrAKings/")!
    static let host = "rakings.github.io"

    let web: WKWebView
    @Published var offline = false

    override init() {
        let conf = WKWebViewConfiguration()
        conf.websiteDataStore = .default()                 // impostazioni, like e preferenze restano salvate
        conf.allowsInlineMediaPlayback = true
        conf.applicationNameForUserAgent = "rAKingsApp-iOS"
        conf.preferences.javaScriptCanOpenWindowsAutomatically = true
        // ponte sito <-> app per le notifiche native (vedi Sito.ponteJS e fcm-adapter.js)
        let stato = UserDefaults.standard.string(forKey: Notifiche.chiaveStato) ?? "default"
        conf.userContentController.addUserScript(WKUserScript(source: Sito.ponteJS.replacingOccurrences(of: "__STATO__", with: stato),
                                                              injectionTime: .atDocumentStart, forMainFrameOnly: true))
        web = WKWebView(frame: .zero, configuration: conf)
        super.init()
        web.configuration.userContentController.add(PonteDebole(self), name: "rakingsNativo")
        NotificationCenter.default.addObserver(forName: Notifiche.aperturaLink, object: nil, queue: .main) { [weak self] n in
            if let url = n.object as? URL { self?.apriNotifica(url) }
        }
        web.navigationDelegate = self
        web.uiDelegate = self
        web.allowsBackForwardNavigationGestures = true
        web.isOpaque = false
        web.backgroundColor = UIColor(named: "Sfondo")
        web.scrollView.backgroundColor = UIColor(named: "Sfondo")
        web.scrollView.contentInsetAdjustmentBehavior = .never   // il sito gestisce da solo notch e barra in basso
        web.load(URLRequest(url: Sito.indirizzoAvvio()))
    }

    /// ?app=ios&v=<versione>&src=play: il sito toglie i parametri subito dopo averli letti.
    static func indirizzoAvvio(hash: String? = nil) -> URL {
        var c = URLComponents(url: base, resolvingAgainstBaseURL: false)!
        let v = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "1"
        c.queryItems = [URLQueryItem(name: "app", value: "ios"),
                        URLQueryItem(name: "v", value: v),
                        URLQueryItem(name: "src", value: "play")]
        if let hash, !hash.isEmpty { c.fragment = hash }
        return c.url!
    }

    func ricarica() {
        offline = false
        if web.url == nil { web.load(URLRequest(url: Sito.indirizzoAvvio())) } else { web.reload() }
    }

    /// rakingsvgc://apri?h=<hash> (dai widget): porta il sito sulla sezione giusta.
    func apri(link: URL) {
        guard link.scheme == "rakingsvgc" else { return }
        let h = URLComponents(url: link, resolvingAgainstBaseURL: false)?
            .queryItems?.first(where: { $0.name == "h" })?.value ?? ""
        if let cur = web.url, cur.host == Sito.host, !h.isEmpty {
            let js = "location.hash=" + jsStringa("#" + h)
            web.evaluateJavaScript(js, completionHandler: nil)
        } else {
            web.load(URLRequest(url: Sito.indirizzoAvvio(hash: h)))
        }
    }

    private func jsStringa(_ s: String) -> String {
        let d = try? JSONSerialization.data(withJSONObject: [s])
        let a = d.flatMap { String(data: $0, encoding: .utf8) } ?? "[\"\"]"
        return String(a.dropFirst().dropLast())
    }

    private func dentroApp(_ url: URL) -> Bool {
        guard let s = url.scheme?.lowercased() else { return false }
        if s == "about" || s == "blob" || s == "data" { return true }
        return (s == "https" || s == "http") && url.host == Sito.host
    }

    // MARK: notifiche native

    /// Il sito trova window.Notification (come in Safari) e window.__rkNativo.chiedi(comando) che risponde con una Promise.
    static let ponteJS = """
    (function(){if(window.__rkNativo)return;var cb={},n=0,stato="__STATO__";
    window.__rkRisposta=function(id,v){var f=cb[id];delete cb[id];if(f)f(v)};
    function chiedi(c){return new Promise(function(ok){var id=++n;cb[id]=ok;try{window.webkit.messageHandlers.rakingsNativo.postMessage({id:id,cmd:c})}catch(e){delete cb[id];ok(null)}})}
    window.__rkNativo={chiedi:chiedi,stato:function(s){stato=s}};
    window.Notification={get permission(){return stato},requestPermission:function(f){return chiedi("permesso").then(function(ok){stato=ok?"granted":"denied";if(typeof f==="function")f(stato);return stato})}};
    chiedi("stato").then(function(s){if(s)stato=s});})();
    """

    func userContentController(_ ucc: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let corpo = message.body as? [String: Any], let id = corpo["id"] as? Int, let cmd = corpo["cmd"] as? String else { return }
        let rispondi: (Any) -> Void = { [weak self] v in
            DispatchQueue.main.async {
                let d = (try? JSONSerialization.data(withJSONObject: [v])).flatMap { String(data: $0, encoding: .utf8) } ?? "[null]"
                self?.web.evaluateJavaScript("window.__rkRisposta&&window.__rkRisposta(\(id),\(d)[0])", completionHandler: nil)
            }
        }
        switch cmd {
        case "stato": Notifiche.aggiornaStato { rispondi($0) }
        case "permesso": Notifiche.chiediPermesso { rispondi($0) }
        case "token": Notifiche.token { rispondi($0) }
        case "cancellaToken": Notifiche.cancellaToken { rispondi(true) }
        default: rispondi(NSNull())
        }
    }

    /// tocco su una notifica: le pagine del sito si aprono nell'app, gli altri link in Safari
    func apriNotifica(_ url: URL) {
        if dentroApp(url) {
            if let h = url.fragment, !h.isEmpty, web.url?.host == Sito.host {
                web.evaluateJavaScript("location.hash=" + jsStringa("#" + h), completionHandler: nil)
            } else {
                web.load(URLRequest(url: url))
            }
        } else {
            UIApplication.shared.open(url)
        }
    }

    // MARK: navigazione

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.cancel) }
        // nuova finestra (target=_blank): ci pensa createWebViewWith qui sotto
        guard let frame = action.targetFrame else { return decisionHandler(.allow) }
        // gli iframe (es. video) restano dentro la pagina
        if !frame.isMainFrame { return decisionHandler(.allow) }
        if dentroApp(url) { return decisionHandler(.allow) }
        UIApplication.shared.open(url)                 // Safari, Mail, Telegram, Instagram...
        decisionHandler(.cancel)
    }

    /// window.open / target=_blank: link esterni in Safari, quelli del sito nella stessa finestra.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url {
            if dentroApp(url) { webView.load(action.request) } else { UIApplication.shared.open(url) }
        }
        return nil
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) { offline = false }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        let e = error as NSError
        if e.code == NSURLErrorCancelled { return }
        if webView.url == nil || webView.backForwardList.currentItem == nil { offline = true }
    }

    /// Se iOS chiude la pagina per liberare memoria, la riapre invece di lasciare lo schermo bianco.
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }

    // MARK: finestre di avviso del sito (alert / confirm)

    private func presenta(_ ac: UIAlertController) {
        let scena = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first
        var top = scena?.windows.first(where: { $0.isKeyWindow })?.rootViewController
        while let p = top?.presentedViewController { top = p }
        top?.present(ac, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let ac = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        ac.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        presenta(ac)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let ac = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        ac.addAction(UIAlertAction(title: "Annulla", style: .cancel) { _ in completionHandler(false) })
        ac.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        presenta(ac)
    }
}

/// Collega la WKWebView a SwiftUI.
struct VistaSito: UIViewRepresentable {
    @ObservedObject var sito: Sito
    func makeUIView(context: Context) -> WKWebView { sito.web }
    func updateUIView(_ uiView: WKWebView, context: Context) {}
}

/// WKUserContentController tiene forte il gestore dei messaggi: questo involucro evita che Sito non venga mai liberato.
final class PonteDebole: NSObject, WKScriptMessageHandler {
    weak var bersaglio: WKScriptMessageHandler?
    init(_ b: WKScriptMessageHandler) { bersaglio = b }
    func userContentController(_ ucc: WKUserContentController, didReceive message: WKScriptMessage) {
        bersaglio?.userContentController(ucc, didReceive: message)
    }
}
