import SwiftUI

/// Widget Calendario: come quello Android. Mese con i pallini dei tornei, oggi evidenziato,
/// LIVE su oggi durante un Regionale o un VR, legenda sotto. Tocco su un giorno = calendario dell'app su quel giorno.
enum TipiCal {
    static let ordine: [Character] = ["o", "m", "v", "g", "r", "s", "i", "w"]
    static func colore(_ x: Character) -> Color {
        switch x {
        case "o": return Color(red: 0xB7 / 255, green: 0x94 / 255, blue: 1)
        case "m": return Color(red: 1, green: 0x7A / 255, blue: 0)
        case "v": return Colori.celeste
        case "g": return .white
        case "r": return Color(red: 0xF5 / 255, green: 0x9E / 255, blue: 0x0B / 255)
        case "s": return Colori.giallo
        case "i": return Color(red: 0x3D / 255, green: 0xDC / 255, blue: 0x97 / 255)
        default: return .black
        }
    }
    static func nome(_ x: Character) -> String {
        let it = Testi.it
        switch x {
        case "o": return "Online"
        case "m": return it ? "Premi" : "Prizes"
        case "v": return "Victory Road"
        case "g": return "Global Ch."
        case "r": return it ? "Regionale" : "Regional"
        case "s": return "Special"
        case "i": return it ? "Internaz." : "Internat."
        default: return it ? "Mondiale" : "Worlds"
        }
    }
}

enum TemaCal {
    static let testo = Color(red: 1, green: 0xF1 / 255, blue: 0xEF / 255)
    static let tenue = Color(red: 0xE0 / 255, green: 0xAA / 255, blue: 0xA6 / 255)
    static let box = Colori.giallo
}

struct Pallino: View {
    let x: Character
    let r: CGFloat
    var tenue = false
    var body: some View {
        Circle().fill(TipiCal.colore(x).opacity(tenue ? 0.55 : 1))
            .overlay(Circle().stroke(TemaCal.tenue, lineWidth: (x == "g" || x == "w") ? max(0.8, r * 0.28) : 0))
            .frame(width: r * 2, height: r * 2)
    }
}

/// Il mese. prec/succ = le frecce (nel widget sono pulsanti che cambiano mese).
struct Calendario<Prec: View, Succ: View>: View {
    let t: Tornei
    let anno: Int
    let mese: Int            // 1...12
    let prec: Prec
    let succ: Succ

    private var cal: Calendar { var c = Calendar.current; c.locale = Locale.current; return c }

    private func data(_ g: Int) -> String { String(format: "%04d-%02d-%02d", anno, mese, g) }

    private var titolo: String {
        let f = DateFormatter()
        f.setLocalizedDateFormatFromTemplate("LLLLyyyy")
        let d = cal.date(from: DateComponents(year: anno, month: mese, day: 1)) ?? Date()
        let s = f.string(from: d)
        return s.prefix(1).uppercased() + s.dropFirst()
    }

    /// iniziali dei giorni a partire dal primo giorno della settimana del telefono (lunedi' in Italia)
    private var iniziali: [String] {
        let s = cal.veryShortStandaloneWeekdaySymbols, p = cal.firstWeekday - 1
        return (0..<7).map { s[(p + $0) % 7].uppercased() }
    }

    private var vuote: Int {
        let d = cal.date(from: DateComponents(year: anno, month: mese, day: 1)) ?? Date()
        return (cal.component(.weekday, from: d) - cal.firstWeekday + 7) % 7
    }

    private var giorni: Int {
        let d = cal.date(from: DateComponents(year: anno, month: mese, day: 1)) ?? Date()
        return cal.range(of: .day, in: .month, for: d)?.count ?? 30
    }

    var body: some View {
        GeometryReader { g in
            let W = g.size.width, H = g.size.height
            let righe = (vuote + giorni + 6) / 7
            let cw = (W - W * 0.06) / 7
            let hTesta = H * 0.115, hSett = H * 0.06, hLeg = H * 0.12
            let rh = (H - H * 0.06 - hTesta - hSett - hLeg) / CGFloat(righe)
            let oggi = Carica.oggi()
            let live = !t.liveRg.isEmpty || !t.liveVr.isEmpty
            VStack(spacing: 0) {
                HStack {
                    prec.font(.system(size: min(hTesta * 0.5, W * 0.06), weight: .heavy)).foregroundColor(TemaCal.box).frame(width: W * 0.14)
                    Spacer(minLength: 0)
                    Text(titolo).font(.bric(min(hTesta * 0.5, W * 0.062))).foregroundColor(TemaCal.testo)
                        .lineLimit(1).minimumScaleFactor(0.6)
                    Spacer(minLength: 0)
                    succ.font(.system(size: min(hTesta * 0.5, W * 0.06), weight: .heavy)).foregroundColor(TemaCal.box).frame(width: W * 0.14)
                }
                .frame(height: hTesta)

                HStack(spacing: 0) {
                    ForEach(0..<7, id: \.self) { i in
                        Text(iniziali[i]).font(.bric(min(hSett * 0.62, cw * 0.38))).foregroundColor(TemaCal.tenue)
                            .frame(width: cw)
                    }
                }
                .frame(height: hSett)

                VStack(spacing: 0) {
                    ForEach(0..<righe, id: \.self) { r in
                        HStack(spacing: 0) {
                            ForEach(0..<7, id: \.self) { c in
                                let n = r * 7 + c - vuote + 1
                                if n < 1 || n > giorni {
                                    Color.clear.frame(width: cw, height: rh)
                                } else {
                                    let d = data(n)
                                    let link = (live && d == oggi)
                                        ? Collegamento.evento(nil, live: t.liveRg.isEmpty ? t.liveVr : t.liveRg, vr: t.liveRg.isEmpty)
                                        : Collegamento.apri("cal-" + d)
                                    Link(destination: link) {
                                        Giorno(n: n, tipi: t.cal[d] ?? "", oggi: d == oggi, passato: d < oggi,
                                               live: live && d == oggi, cw: cw, rh: rh)
                                    }
                                }
                            }
                        }
                    }
                }

                Legenda(W: W * 0.94, h: hLeg)
            }
            .padding(.horizontal, W * 0.03)
            .padding(.vertical, H * 0.03)
        }
    }
}

struct Giorno: View {
    let n: Int
    let tipi: String
    let oggi: Bool
    let passato: Bool
    let live: Bool
    let cw: CGFloat
    let rh: CGFloat

    var body: some View {
        let q = TipiCal.ordine.filter { tipi.contains($0) }
        let gap = min(cw * 0.8 / CGFloat(max(q.count, 1)), rh * 0.17)
        let r = min(gap * 0.36, rh * 0.065)
        ZStack(alignment: .top) {
            if oggi {
                RoundedRectangle(cornerRadius: min(cw, rh) * 0.2, style: .continuous)
                    .fill(TemaCal.box.opacity(0.18))
                    .overlay(RoundedRectangle(cornerRadius: min(cw, rh) * 0.2, style: .continuous).stroke(TemaCal.box, lineWidth: 1.6))
                    .padding(.horizontal, cw * 0.07).padding(.vertical, rh * 0.06)
            }
            VStack(spacing: rh * 0.08) {
                Text("\(n)").font(.bric(min(rh * 0.34, cw * 0.36)))
                    .foregroundColor(TemaCal.testo.opacity(passato ? 0.45 : 1))
                HStack(spacing: gap - 2 * r) {
                    ForEach(Array(q.enumerated()), id: \.offset) { _, x in Pallino(x: x, r: r, tenue: passato) }
                }
                .frame(height: 2 * r)
            }
            .frame(maxHeight: .infinity)
            if live {
                Live(lato: rh * 2.4).offset(y: -rh * 0.08)
            }
        }
        .frame(width: cw, height: rh)
    }
}

struct Legenda: View {
    let W: CGFloat
    let h: CGFloat
    var body: some View {
        let colw = W / 4, fs = min(h / 2 * 0.56, colw * 0.16), r = fs * 0.36
        VStack(alignment: .leading, spacing: 0) {
            ForEach(0..<2, id: \.self) { riga in
                HStack(spacing: 0) {
                    ForEach(0..<4, id: \.self) { c in
                        let x = TipiCal.ordine[riga * 4 + c]
                        HStack(spacing: fs * 0.4) {
                            Pallino(x: x, r: r)
                            Text(TipiCal.nome(x)).font(.bric(fs)).foregroundColor(TemaCal.tenue)
                                .lineLimit(1).minimumScaleFactor(0.5)
                        }
                        .padding(.trailing, fs * 0.6)                      // spazio prima del pallino della colonna dopo
                        .frame(width: colw, alignment: .leading)
                    }
                }
                .frame(height: h / 2)
            }
        }
        .frame(height: h)
    }
}
