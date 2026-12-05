import Foundation
import UIKit

/// Dati dei widget CP bar, Bacheca, Top 8 dei locali e Top usage (stesse fonti dell'app Android).
struct RigaCP {
    let pos: Int
    let nome: String
    let paese: String
    let cp: Int
}

struct DatiCP {
    var righe: [RigaCP] = []
    var soglia = 0
    var sogliaPos = 0
    var giocatore: RigaCP?
    var cercato = ""                  // nome scelto nelle impostazioni del widget

    static let esempio = DatiCP(righe: [RigaCP(pos: 1, nome: "Samuel Pereira", paese: "ESP", cp: 1303),
                                        RigaCP(pos: 2, nome: "Louis Fontvieille", paese: "FRA", cp: 1259),
                                        RigaCP(pos: 3, nome: "Francesco Pio P", paese: "ITA", cp: 1065)],
                                soglia: 350, sogliaPos: 90)
}

struct Annuncio {
    let titolo: String
    let testo: String
    let autore: String
    let fissato: Bool
    let link: URL
    var foto: Data?
}

struct TopLocale {
    let titolo: String
    let negozio: String
    let citta: String
    let data: String
    let giocatori: Int
    let top: [String]
    let squadra: [String]             // squadra del vincitore (nomi, niente immagini)
    let link: URL
}

struct UsoPokemon {
    let nome: String
    let perc: Double
    let strumento: String
}

struct DatiUsage {
    var reg = ""
    var tornei = 0
    var righe: [UsoPokemon] = []
}

extension Carica {
    static func numero(_ x: Any?) -> Int {
        if let n = x as? NSNumber { return n.intValue }
        if let s = x as? String { return Int(s) ?? 0 }
        return 0
    }

    static func oggetto(fresco: TimeInterval = 600) async -> [String: Any] {
        guard let d = await datiWidget(fresco: fresco),
              let o = (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] else { return [:] }
        return o
    }

    /// file scaricato e tenuto da parte per qualche ora (classifica CP completa, usage)
    static func conMemoria(_ indirizzo: String, chiave: String, ore: Double) async -> Data? {
        let ud = UserDefaults.standard
        if Date().timeIntervalSince1970 - ud.double(forKey: chiave + "_quando") < ore * 3600,
           let d = ud.data(forKey: chiave) { return d }
        if let d = await scarica(indirizzo), (try? JSONSerialization.jsonObject(with: d)) != nil {
            ud.set(d, forKey: chiave)
            ud.set(Date().timeIntervalSince1970, forKey: chiave + "_quando")
            return d
        }
        return ud.data(forKey: chiave)
    }

    // MARK: CP bar

    static func cp(giocatore: String?) async -> DatiCP {
        let o = await oggetto()
        let c = o["cp"] as? [String: Any] ?? [:]
        var d = DatiCP()
        d.soglia = numero(c["sg"])
        d.sogliaPos = numero(c["sp"])
        d.righe = (c["r"] as? [[Any]] ?? []).compactMap { (a: [Any]) -> RigaCP? in
            guard a.count >= 4 else { return nil }
            return RigaCP(pos: numero(a[0]), nome: "\(a[1])", paese: "\(a[2])", cp: numero(a[3]))
        }
        let q = (giocatore ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        d.cercato = q
        guard !q.isEmpty else { return d }
        d.giocatore = trova(d.righe, q)
        // oltre i primi 150: classifica completa (scaricata al massimo una volta al giorno)
        if d.giocatore == nil, let u = c["tutti"] as? String,
           let dati = await conMemoria(u, chiave: "cp_tutti", ore: 24),
           let tutti = (try? JSONSerialization.jsonObject(with: dati)) as? [[Any]] {
            let righe = tutti.compactMap { (a: [Any]) -> RigaCP? in
                guard a.count >= 5 else { return nil }
                return RigaCP(pos: numero(a[0]), nome: "\(a[2])", paese: "\(a[3])", cp: numero(a[4]))
            }
            d.giocatore = trova(righe, q)
        }
        return d
    }

    /// prima il nome uguale (senza badare a maiuscole, accenti e spazi), poi un nome che lo contiene
    private static func trova(_ righe: [RigaCP], _ q: String) -> RigaCP? {
        let n = norma(q.folding(options: .diacriticInsensitive, locale: nil))
        guard !n.isEmpty else { return nil }
        let chiave: (RigaCP) -> String = { norma($0.nome.folding(options: .diacriticInsensitive, locale: nil)) }
        return righe.first { chiave($0) == n } ?? righe.first { chiave($0).contains(n) }
    }

    // MARK: Bacheca

    static func bacheca(quanti: Int) async -> [Annuncio] {
        let o = await oggetto()
        var out: [Annuncio] = []
        for x in (o["bk"] as? [[String: Any]] ?? []).prefix(quanti) {
            var a = Annuncio(titolo: x["t"] as? String ?? "", testo: x["d"] as? String ?? "",
                             autore: x["p"] as? String ?? "", fissato: x["pin"] as? Bool ?? false,
                             link: Collegamento.daSito(x["u"] as? String), foto: nil)
            if let img = x["img"] as? String, !img.isEmpty, let dati = await scarica(img),
               let im = UIImage(data: dati)?.preparingThumbnail(of: CGSize(width: 180, height: 180)) {
                a.foto = im.jpegData(compressionQuality: 0.8)        // piccola: i widget hanno poca memoria
            }
            out.append(a)
        }
        return out
    }

    // MARK: Top 8 dei locali

    static func locali() async -> [TopLocale] {
        let o = await oggetto()
        return (o["lc"] as? [[String: Any]] ?? []).map { (x: [String: Any]) -> TopLocale in
            let tm = x["tm"] as? [String: Any]
            return TopLocale(titolo: x["t"] as? String ?? "", negozio: x["s"] as? String ?? "",
                             citta: x["c"] as? String ?? "", data: x["d"] as? String ?? "",
                             giocatori: numero(x["n"]), top: x["top"] as? [String] ?? [],
                             squadra: tm?["0"] as? [String] ?? [], link: Collegamento.daSito(x["u"] as? String))
        }
    }

    // MARK: Top usage

    static func usage() async -> DatiUsage {
        let o = await oggetto()
        guard let u = o["us"] as? String, let d = await conMemoria(u, chiave: "usage", ore: 6),
              let j = (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] else { return DatiUsage() }
        var r = DatiUsage()
        r.reg = j["reg"] as? String ?? ""
        r.tornei = numero(j["ev"])
        r.righe = (j["r"] as? [[Any]] ?? []).compactMap { (a: [Any]) -> UsoPokemon? in
            guard a.count >= 3 else { return nil }
            let primo = (a[2] as? [[Any]])?.first?.first
            return UsoPokemon(nome: "\(a[0])", perc: (a[1] as? NSNumber)?.doubleValue ?? 0,
                              strumento: primo.map { "\($0)" } ?? "")
        }
        return r
    }
}
