import SwiftUI

/// Grafica dei widget Tornei: la stessa del widget Android (quadrato in diagonale celeste/giallo,
/// VR in alto a sinistra, Regionale in basso a destra, LIVE durante il torneo).
enum Colori {
    static let nero = Color(red: 0x14 / 255, green: 0x0C / 255, blue: 0x12 / 255)
    static let celeste = Color(red: 0x86 / 255, green: 0xD8 / 255, blue: 0xF0 / 255)
    static let giallo = Color(red: 1, green: 0xD2 / 255, blue: 0x1F / 255)
    static let rosso = Color(red: 0xE1 / 255, green: 0x1D / 255, blue: 0x2E / 255)
    static let sfondo = LinearGradient(colors: [Color(red: 0.08, green: 0.04, blue: 0.06), Color(red: 0.36, green: 0.05, blue: 0.10)],
                                       startPoint: .topLeading, endPoint: .bottomTrailing)
}

enum Testi {
    static let it = (Locale.preferredLanguages.first ?? "en").hasPrefix("it")
    static var premi: String { it ? "TORNEI CON PREMI" : "PRIZE TOURNAMENTS" }
    static var nessuno: String { it ? "Nessun torneo in arrivo" : "No upcoming tournaments" }
    static var wTornei: String { it ? "Tornei" : "Tournaments" }
    static var dTornei: String { it ? "Prossimi VR, Regionali e tornei con premi" : "Next VR, Regional and prize tournaments" }

    static func etichetta(_ e: Evento) -> String {
        switch e.k ?? "" {
        case "vr": return "VICTORY ROAD"
        case "int": return it ? "INTERNAZIONALE" : "INTERNATIONAL"
        case "ww": return it ? "MONDIALE" : "WORLDS"
        case "sp": return "SPECIAL EVENT"
        default: return it ? "REGIONALE" : "REGIONAL"
        }
    }

    private static func data(_ s: String) -> Date? {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.date(from: s)
    }

    /// «4–6 dic» / «28 nov – 1 dic» nella lingua del telefono
    static func intervallo(_ da: String, _ a: String?) -> String {
        guard let d1 = data(da) else { return da }
        let f = DateFormatter()
        f.setLocalizedDateFormatFromTemplate("dMMM")
        guard let a, a != da, let d2 = data(a) else { return f.string(from: d1) }
        let cal = Calendar.current
        if cal.component(.month, from: d1) == cal.component(.month, from: d2) {
            let s2 = f.string(from: d2), g2 = String(cal.component(.day, from: d2))
            if let r = s2.range(of: g2) {
                return s2.replacingCharacters(in: r, with: "\(cal.component(.day, from: d1))–\(g2)")
            }
        }
        return f.string(from: d1) + " – " + f.string(from: d2)
    }
}

extension Font {
    /// Bricolage Grotesque ExtraBold, lo stesso carattere dei widget Android
    static func bric(_ size: CGFloat) -> Font { .custom("BricolageGrotesque-96ptExtraBold", fixedSize: size) }
}

struct TriangoloBasso: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: r.maxX, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY))
        p.addLine(to: CGPoint(x: r.minX, y: r.maxY))
        p.closeSubpath()
        return p
    }
}

struct Diagonale: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: r.minX, y: r.maxY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.minY))
        return p
    }
}

struct Live: View {
    let lato: CGFloat
    var body: some View {
        HStack(spacing: lato * 0.02) {
            Circle().fill(Color.white).frame(width: lato * 0.03, height: lato * 0.03)
            Text("LIVE").font(.bric(lato * 0.055)).foregroundColor(.white)
        }
        .padding(.horizontal, lato * 0.03).padding(.vertical, lato * 0.008)
        .background(Capsule().fill(Colori.rosso))
    }
}

/// Testo di un torneo dentro il suo triangolo.
struct Blocco: View {
    let e: Evento
    let live: Bool
    let sopra: Bool
    let lato: CGFloat
    let testo: Color
    let colEtichetta: Color

    var body: some View {
        VStack(alignment: sopra ? .leading : .trailing, spacing: lato * 0.01) {
            Text(Testi.etichetta(e)).font(.bric(lato * 0.062)).foregroundColor(colEtichetta).lineLimit(1)
            Text(e.n).font(.bric(lato * 0.098)).foregroundColor(testo)
                .lineLimit(2).multilineTextAlignment(sopra ? .leading : .trailing)
            Text(Testi.intervallo(e.d, e.e)).font(.bric(lato * 0.066)).foregroundColor(testo).lineLimit(1)
            if live { Live(lato: lato) }
        }
        .minimumScaleFactor(0.5)
        .frame(width: lato * 0.6, height: lato * 0.42, alignment: sopra ? .topLeading : .bottomTrailing)
        .padding(lato * 0.075)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: sopra ? .topLeading : .bottomTrailing)
    }
}

struct QuadratoTornei: View {
    let t: Tornei

    var body: some View {
        GeometryReader { g in
            let L = min(g.size.width, g.size.height)
            let due = t.vr != nil && t.rg != nil
            let uno = due ? nil : (t.vr ?? t.rg)
            let unoVr = uno != nil && t.vr != nil
            ZStack {
                (due ? Colori.celeste : Colori.nero)
                TriangoloBasso().fill(due ? Colori.giallo : (unoVr ? Colori.celeste : Colori.giallo))
                Diagonale().stroke(Color.white, lineWidth: max(2, L * 0.012))
                if due, let vr = t.vr, let rg = t.rg {
                    Blocco(e: vr, live: !t.liveVr.isEmpty, sopra: true, lato: L, testo: Colori.nero, colEtichetta: Colori.nero)
                    Blocco(e: rg, live: !t.liveRg.isEmpty, sopra: false, lato: L, testo: Colori.nero, colEtichetta: Colori.nero)
                } else if let e = uno {
                    Blocco(e: e, live: !(unoVr ? t.liveVr : t.liveRg).isEmpty, sopra: true, lato: L,
                           testo: .white, colEtichetta: unoVr ? Colori.celeste : Colori.giallo)
                } else {
                    Text(Testi.nessuno).font(.bric(L * 0.08)).foregroundColor(.white)
                        .multilineTextAlignment(.center).padding(L * 0.1)
                }
            }
            .frame(width: L, height: L)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    /// Tocco sul widget piccolo: il torneo in diretta, altrimenti il Regionale, altrimenti il VR.
    var link: URL {
        if !t.liveRg.isEmpty || (t.rg != nil && t.liveVr.isEmpty) { return Collegamento.evento(t.rg, live: t.liveRg, vr: false) }
        if t.vr != nil { return Collegamento.evento(t.vr, live: t.liveVr, vr: true) }
        return Collegamento.apri("")
    }
}

/// Formato medio: quadrato a sinistra, i 3 tornei con premi piu' ricchi a destra.
struct MedioTornei: View {
    let t: Tornei

    var body: some View {
        GeometryReader { g in
            let h = g.size.height
            let pad = h * 0.08, lato = h - 2 * pad          // il quadrato sta dentro i margini
            HStack(spacing: pad) {
                ZStack {
                    QuadratoTornei(t: t)
                    // meta' in alto = primo torneo, meta' in basso = secondo (come su Android)
                    VStack(spacing: 0) {
                        Link(destination: Collegamento.evento(t.vr ?? t.rg, live: t.vr != nil ? t.liveVr : t.liveRg, vr: t.vr != nil)) {
                            Color.clear.contentShape(Rectangle())
                        }
                        Link(destination: Collegamento.evento(t.rg ?? t.vr, live: t.rg != nil ? t.liveRg : t.liveVr, vr: t.rg == nil)) {
                            Color.clear.contentShape(Rectangle())
                        }
                    }
                }
                .frame(width: lato, height: lato)
                .clipShape(RoundedRectangle(cornerRadius: lato * 0.12, style: .continuous))
                .overlay(RoundedRectangle(cornerRadius: lato * 0.12, style: .continuous).stroke(Color.black, lineWidth: max(2, lato * 0.014)))

                VStack(alignment: .leading, spacing: h * 0.035) {
                    Text(Testi.premi).font(.bric(h * 0.075)).foregroundColor(Colori.giallo)
                    if t.premi.isEmpty {
                        Text(Testi.nessuno).font(.system(size: h * 0.08)).foregroundColor(.white.opacity(0.7))
                    }
                    ForEach(Array(t.premi.enumerated()), id: \.offset) { _, x in
                        // nome su tutta la larghezza, sotto premio (giallo) e data: i nomi non vengono piu' tagliati subito
                        Link(destination: Collegamento.daSito(x.u)) {
                            VStack(alignment: .leading, spacing: h * 0.005) {
                                Text(x.n).font(.system(size: h * 0.078, weight: .semibold)).foregroundColor(.white).lineLimit(1)
                                HStack(spacing: h * 0.03) {
                                    Text(x.p).font(.bric(h * 0.075)).foregroundColor(Colori.giallo)
                                    Text(Testi.intervallo(x.d, nil)).font(.system(size: h * 0.068)).foregroundColor(.white.opacity(0.65))
                                }
                            }
                        }
                    }
                    Spacer(minLength: 0)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .padding(pad)
        }
    }
}
