import Foundation

/// Dati dei widget: gli stessi di widget.json che usa l'app Android (creato ogni ora da widget.yml).
struct Evento: Decodable {
    let k: String?          // vr, reg, int, ww, sp
    let n: String
    let d: String           // AAAA-MM-GG
    let e: String?
    let u: String?
}

struct Premio: Decodable {
    let p: String
    let n: String
    let d: String
    let u: String?
}

struct EventoLive: Decodable {
    let id: String
    let name: String?
    let start: String?
    let end: String?
    let status: String?
}

private struct FileWidget: Decodable {
    let vr: Evento?
    let rg: Evento?
    let money: [Premio]?
    let live: [String: String]?
    let cal: [String: String]?      // giorno -> lettere dei tipi di torneo (o m v g r s i w)
}

private struct IndiceLive: Decodable { let events: [EventoLive]? }

struct Tornei {
    var vr: Evento?
    var rg: Evento?
    var premi: [Premio] = []
    var liveVr = ""          // id del VR in diretta su VGC Stats
    var liveRg = ""          // id del Regionale in diretta
    var cal: [String: String] = [:]
    var vuoto: Bool { vr == nil && rg == nil && premi.isEmpty }

    static let esempio = Tornei(
        vr: Evento(k: "vr", n: "Victory Road December Challenge", d: "2026-12-13", e: "2026-12-14", u: nil),
        rg: Evento(k: "reg", n: "Las Vegas", d: "2026-12-04", e: "2026-12-06", u: nil),
        premi: [Premio(p: "100€", n: "Maddo's Cup #14", d: "2026-12-12", u: nil),
                Premio(p: "$80", n: "Donuts Grand Championship Qualifier", d: "2026-12-06", u: nil),
                Premio(p: "50€", n: "Torre Lotta Cup #5", d: "2026-12-05", u: nil)],
        liveVr: "", liveRg: "1")
}

enum Carica {
    static let sito = "https://rakings.github.io/VGCrAKings/"
    private static let memoria = "widget_json"
    private static let memoriaQuando = "widget_json_quando"

    static func scarica(_ indirizzo: String) async -> Data? {
        guard let url = URL(string: indirizzo) else { return nil }
        let richiesta = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 15)
        guard let r = try? await URLSession.shared.data(for: richiesta),
              (r.1 as? HTTPURLResponse)?.statusCode == 200 else { return nil }
        return r.0
    }

    /// Tornei, calendario e tornei in diretta.
    /// widget.json (se non c'e' rete usa l'ultima copia buona).
    /// fresco: se l'ultima copia ha meno di questi secondi non si riscarica (es. frecce del calendario)
    static func datiWidget(fresco: TimeInterval = 0) async -> Data? {
        let ud = UserDefaults.standard
        if fresco > 0, Date().timeIntervalSince1970 - ud.double(forKey: memoriaQuando) < fresco,
           let d = ud.data(forKey: memoria) { return d }
        if let d = await scarica(sito + "widget.json"), (try? JSONDecoder().decode(FileWidget.self, from: d)) != nil {
            ud.set(d, forKey: memoria)
            ud.set(Date().timeIntervalSince1970, forKey: memoriaQuando)
            return d
        }
        return ud.data(forKey: memoria)
    }

    static func tornei(fresco: TimeInterval = 0) async -> Tornei {
        let dati = await datiWidget(fresco: fresco)
        guard let d = dati, let f = try? JSONDecoder().decode(FileWidget.self, from: d) else { return Tornei() }
        var t = Tornei(vr: f.vr, rg: f.rg, premi: Array((f.money ?? []).prefix(3)), cal: f.cal ?? [:])
        if let rg = f.rg, inCorso(rg), let u = f.live?["reg"] { t.liveRg = await cercaLive(u, rg, vr: false) }
        if let vr = f.vr, inCorso(vr), let u = f.live?["vr"] { t.liveVr = await cercaLive(u, vr, vr: true) }
        return t
    }

    static func oggi() -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: Date())
    }

    static func inCorso(_ e: Evento) -> Bool {
        let t = oggi()
        return e.d <= t && (e.e ?? e.d) >= t
    }

    static func norma(_ s: String?) -> String {
        (s ?? "").lowercased().filter { $0.isASCII && ($0.isLetter || $0.isNumber) }
    }

    /// Stessa regola dell'app Android: Regionale = date che si sovrappongono, VR = stesso giorno di inizio o stesso nome.
    private static func cercaLive(_ indirizzo: String, _ e: Evento, vr: Bool) async -> String {
        guard let d = await scarica(indirizzo),
              let ix = try? JSONDecoder().decode(IndiceLive.self, from: d) else { return "" }
        let fine = e.e ?? e.d, nome = norma(e.n)
        for x in ix.events ?? [] where x.status == "running" {
            let xs = x.start ?? "", xe = x.end ?? xs
            let ok = vr ? (xs == e.d || norma(x.name).hasSuffix(nome)) : (xs <= fine && xe >= e.d)
            if ok { return x.id }
        }
        return ""
    }
}

/// Link che aprono l'app sulla sezione giusta (rakingsvgc://apri?h=...).
enum Collegamento {
    static func apri(_ hash: String) -> URL {
        var c = URLComponents()
        c.scheme = "rakingsvgc"
        c.host = "apri"
        c.queryItems = [URLQueryItem(name: "h", value: hash)]
        return c.url!
    }

    static func evento(_ e: Evento?, live: String, vr: Bool) -> URL {
        if !live.isEmpty { return apri((vr ? "stats-vr-" : "stats-reg-") + live) }
        return daSito(e?.u)
    }

    /// https://rakings.github.io/VGCrAKings/#e=abc  ->  rakingsvgc://apri?h=e=abc
    static func daSito(_ u: String?) -> URL {
        guard let u, let i = u.firstIndex(of: "#") else { return apri("") }
        return apri(String(u[u.index(after: i)...]))
    }
}
