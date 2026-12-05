import SwiftUI

/// Grafica dei widget CP bar, Bacheca, Top 8 dei locali e Top usage (stile dei widget Android, tema nero-rosso).
/// famiglia: 0 = piccolo, 1 = medio, 2 = grande
enum TestiAltri {
    static var it: Bool { Testi.it }
    static var europa: String { it ? "Europa · VG Masters" : "Europe · VG Masters" }
    static var soglia: String { it ? "soglia stimata" : "estimated cutoff" }
    static var nessunGiocatore: String { it ? "Scegli un giocatore: tieni premuto › Modifica widget" : "Pick a player: long press › Edit widget" }
    static var nonTrovato: String { it ? "Giocatore non trovato in classifica" : "Player not found in the ranking" }
    static func sopra(_ d: Int) -> String { it ? "+\(d) sulla soglia" : "+\(d) above cutoff" }
    static func sotto(_ d: Int) -> String { it ? "−\(d) dalla soglia" : "−\(d) to cutoff" }
    static var bacheca: String { it ? "Bacheca" : "Board" }
    static var evidenza: String { it ? "IN EVIDENZA" : "PINNED" }
    static var nessunAnnuncio: String { it ? "Nessun annuncio" : "No announcements" }
    static var locali: String { it ? "Top 8 dei locali" : "Top 8 locals" }
    static var nessunLocale: String { it ? "Ancora nessuna Top 8 dei locali" : "No local Top 8 yet" }
    static func giocatori(_ n: Int) -> String { it ? "\(n) giocatori" : "\(n) players" }
    static var usage: String { "Top usage" }
    static var nessunUsage: String { it ? "Usage non ancora disponibile" : "Usage not available yet" }
    static func tornei(_ n: Int) -> String { it ? "\(n) tornei" : "\(n) events" }

    static func posto(_ n: Int) -> String {
        if it { return "\(n)º posto" }
        let s: String
        switch (n % 100, n % 10) {
        case (11...13, _): s = "th"
        case (_, 1): s = "st"
        case (_, 2): s = "nd"
        case (_, 3): s = "rd"
        default: s = "th"
        }
        return "\(n)\(s) place"
    }
}

struct Testata: View {
    let titolo: String
    var destra = ""
    let h: CGFloat
    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(titolo).font(.bric(h)).foregroundColor(Colori.giallo).lineLimit(1)
            Spacer(minLength: 4)
            Text(destra).font(.system(size: h * 0.8, weight: .semibold)).foregroundColor(TemaCal.tenue).lineLimit(1)
        }
    }
}

// MARK: - CP bar

struct VistaCP: View {
    let d: DatiCP
    let famiglia: Int
    let classifica: Bool

    private var riquadro: some View {
        let g = d.giocatore
        return VStack(alignment: .leading, spacing: 2) {
            if let g {
                Text("★ " + g.nome).font(.system(size: 14, weight: .bold)).foregroundColor(TemaCal.testo).lineLimit(1).minimumScaleFactor(0.7)
                HStack(alignment: .firstTextBaseline, spacing: 4) {
                    Text("\(g.cp)").font(.bric(26)).foregroundColor(Colori.giallo)
                    Text("CP").font(.bric(12)).foregroundColor(Colori.giallo)
                }
                Text(TestiAltri.posto(g.pos) + " · " + g.paese).font(.system(size: 11, weight: .semibold)).foregroundColor(TemaCal.tenue)
                if d.soglia > 0 {
                    let x = g.cp - d.soglia
                    Text(x >= 0 ? TestiAltri.sopra(x) : TestiAltri.sotto(-x)).font(.system(size: 11, weight: .bold))
                        .foregroundColor(x >= 0 ? Color(red: 0.29, green: 0.87, blue: 0.5) : Color(red: 1, green: 0.42, blue: 0.47))
                }
            } else {
                Text(TestiAltri.soglia.prefix(1).uppercased() + TestiAltri.soglia.dropFirst()).font(.system(size: 13, weight: .bold)).foregroundColor(TemaCal.testo)
                HStack(alignment: .firstTextBaseline, spacing: 4) {
                    Text(d.soglia > 0 ? "\(d.soglia)" : "—").font(.bric(26)).foregroundColor(Colori.giallo)
                    Text("CP").font(.bric(12)).foregroundColor(Colori.giallo)
                }
                if d.sogliaPos > 0 {
                    Text(TestiAltri.posto(d.sogliaPos)).font(.system(size: 11, weight: .semibold)).foregroundColor(TemaCal.tenue)
                }
                Text(d.cercato.isEmpty ? TestiAltri.nessunGiocatore : TestiAltri.nonTrovato)
                    .font(.system(size: 9.5)).foregroundColor(TemaCal.tenue).lineLimit(2)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(10)
        .background(RoundedRectangle(cornerRadius: 14, style: .continuous).fill(Color.white.opacity(0.07)))
    }

    private func riga(_ r: RigaCP) -> some View {
        let tu = d.giocatore?.nome == r.nome
        return HStack(spacing: 6) {
            Text("\(r.pos)").font(.bric(11)).foregroundColor(TemaCal.tenue).frame(width: 22, alignment: .trailing)
            Text(r.nome).font(.system(size: 12, weight: tu ? .heavy : .semibold))
                .foregroundColor(tu ? Colori.giallo : TemaCal.testo).lineLimit(1).minimumScaleFactor(0.8)
            Spacer(minLength: 2)
            Text(r.paese).font(.system(size: 10, weight: .semibold)).foregroundColor(TemaCal.tenue)
            Text("\(r.cp)").font(.bric(12)).foregroundColor(Colori.giallo).frame(width: 36, alignment: .trailing)
        }
    }

    private func lista(_ n: Int) -> some View {
        VStack(spacing: 3) {
            ForEach(Array(d.righe.prefix(n).enumerated()), id: \.offset) { _, r in riga(r) }
            if d.soglia > 0, n > 0 {
                Text(TestiAltri.soglia + ": \(d.soglia) CP" + (d.sogliaPos > 0 ? " · " + TestiAltri.posto(d.sogliaPos) : ""))
                    .font(.system(size: 9.5, weight: .semibold)).foregroundColor(TemaCal.tenue)
                    .frame(maxWidth: .infinity, alignment: .trailing)
            }
        }
    }

    var body: some View {
        Group {
            if famiglia == 0 {
                VStack(alignment: .leading, spacing: 6) {
                    Testata(titolo: "CP bar", h: 13)
                    riquadro
                }
            } else if famiglia == 1 {
                VStack(alignment: .leading, spacing: 6) {
                    Testata(titolo: "CP bar", destra: TestiAltri.europa, h: 13)
                    HStack(alignment: .top, spacing: 10) {
                        riquadro.frame(width: classifica ? 140 : nil)
                        if classifica { lista(5) }
                    }
                }
            } else {
                VStack(alignment: .leading, spacing: 8) {
                    Testata(titolo: "CP bar", destra: TestiAltri.europa, h: 14)
                    riquadro
                    if classifica { lista(13) }
                    Spacer(minLength: 0)
                }
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }
}

// MARK: - Bacheca

struct VistaBacheca: View {
    let annunci: [Annuncio]
    let famiglia: Int

    private func voce(_ a: Annuncio, foto: CGFloat, righe: Int) -> some View {
        Link(destination: a.link) {
            HStack(alignment: .top, spacing: 10) {
                if let f = a.foto, let im = UIImage(data: f) {
                    Image(uiImage: im).resizable().scaledToFill().frame(width: foto, height: foto)
                        .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
                }
                VStack(alignment: .leading, spacing: 3) {
                    let tag = a.fissato ? TestiAltri.evidenza : a.autore
                    if !tag.isEmpty {
                        Text(tag).font(.system(size: 9, weight: .heavy))
                            .foregroundColor(a.fissato ? Color(red: 0.23, green: 0.16, blue: 0) : .white)
                            .padding(.horizontal, 6).padding(.vertical, 2)
                            .background(Capsule().fill(a.fissato ? Colori.giallo : Colori.rosso))
                    }
                    Text(a.titolo).font(.system(size: 13, weight: .bold)).foregroundColor(TemaCal.testo).lineLimit(righe == 2 ? 1 : 2)
                    Text(a.testo.replacingOccurrences(of: "\n", with: " ").trimmingCharacters(in: .whitespaces)).font(.system(size: 11))
                        .foregroundColor(TemaCal.tenue).lineLimit(righe)
                }
                Spacer(minLength: 0)
            }
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: famiglia == 2 ? 8 : 6) {
            Testata(titolo: TestiAltri.bacheca, h: 13)
            if annunci.isEmpty {
                Text(TestiAltri.nessunAnnuncio).font(.system(size: 12)).foregroundColor(TemaCal.tenue)
            }
            ForEach(Array(annunci.prefix(famiglia == 2 ? 3 : 1).enumerated()), id: \.offset) { _, a in
                voce(a, foto: famiglia == 2 ? 62 : 92, righe: famiglia == 2 ? 2 : 3)
            }
            Spacer(minLength: 0)
        }
        .padding(14)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }
}

// MARK: - Top 8 dei locali

struct VistaLocali: View {
    let lista: [TopLocale]
    let famiglia: Int

    var body: some View {
        // nel grande tutto piu' grande e la squadra del vincitore in «pillole», cosi' il riquadro e' pieno
        let k: CGFloat = famiglia == 2 ? 1.22 : 1
        VStack(alignment: .leading, spacing: 6 * k) {
            if let x = lista.first {
                Link(destination: x.link) {
                    VStack(alignment: .leading, spacing: 5 * k) {
                        Testata(titolo: TestiAltri.locali, destra: x.data, h: 13 * k)
                        Text(x.titolo).font(.system(size: 14 * k, weight: .bold)).foregroundColor(TemaCal.testo).lineLimit(1)
                        Text([x.negozio, x.citta, x.giocatori > 0 ? TestiAltri.giocatori(x.giocatori) : ""].filter { !$0.isEmpty }.joined(separator: " · "))
                            .font(.system(size: 10.5 * k, weight: .semibold)).foregroundColor(TemaCal.tenue).lineLimit(1)
                        let n = famiglia == 2 ? 8 : 4
                        let col = Array(x.top.prefix(n).enumerated())
                        let meta = (col.count + 1) / 2
                        HStack(alignment: .top, spacing: 10) {
                            ForEach(0..<2, id: \.self) { c in
                                VStack(alignment: .leading, spacing: 3 * k * k) {
                                    ForEach(col.filter { c == 0 ? $0.offset < meta : $0.offset >= meta }, id: \.offset) { i, nome in
                                        HStack(spacing: 5) {
                                            Text("\(i + 1)").font(.bric(11 * k)).foregroundColor(i == 0 ? Colori.giallo : TemaCal.tenue)
                                                .frame(width: 14 * k, alignment: .trailing)
                                            Text(nome).font(.system(size: 12 * k, weight: i == 0 ? .heavy : .semibold))
                                                .foregroundColor(i == 0 ? Colori.giallo : TemaCal.testo).lineLimit(1).minimumScaleFactor(0.8)
                                        }
                                    }
                                }
                                .frame(maxWidth: .infinity, alignment: .leading)
                            }
                        }
                        .padding(.top, 2 * k)
                        if famiglia == 2, !x.squadra.isEmpty {
                            Text(Testi.it ? "SQUADRA DEL VINCITORE" : "WINNING TEAM")
                                .font(.bric(10.5)).foregroundColor(Colori.giallo).padding(.top, 8)
                            let righe = stride(from: 0, to: x.squadra.count, by: 2).map { Array(x.squadra[$0..<min($0 + 2, x.squadra.count)]) }
                            VStack(alignment: .leading, spacing: 5) {
                                ForEach(Array(righe.enumerated()), id: \.offset) { _, r in
                                    HStack(spacing: 6) {
                                        ForEach(r, id: \.self) { p in
                                            Text(p).font(.system(size: 12, weight: .semibold)).foregroundColor(TemaCal.testo)
                                                .lineLimit(1).minimumScaleFactor(0.7)
                                                .padding(.horizontal, 8).padding(.vertical, 4)
                                                .frame(maxWidth: .infinity)
                                                .background(Capsule().fill(Color.white.opacity(0.09)))
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            } else {
                Testata(titolo: TestiAltri.locali, h: 13)
                Text(TestiAltri.nessunLocale).font(.system(size: 12)).foregroundColor(TemaCal.tenue)
            }
            Spacer(minLength: 0)
        }
        .padding(14)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }
}

// MARK: - Top usage

struct VistaUsage: View {
    let u: DatiUsage
    let famiglia: Int

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Testata(titolo: TestiAltri.usage, destra: [u.reg.isEmpty ? "" : "Reg " + u.reg, u.tornei > 0 ? TestiAltri.tornei(u.tornei) : ""]
                        .filter { !$0.isEmpty }.joined(separator: " · "), h: 13)
            if u.righe.isEmpty {
                Text(TestiAltri.nessunUsage).font(.system(size: 12)).foregroundColor(TemaCal.tenue)
            }
            ForEach(Array(u.righe.prefix(famiglia == 2 ? 11 : 4).enumerated()), id: \.offset) { i, p in
                HStack(spacing: 6) {
                    Text("\(i + 1)").font(.bric(11)).foregroundColor(TemaCal.tenue).frame(width: 18, alignment: .trailing)
                    VStack(alignment: .leading, spacing: 0) {
                        Text(p.nome).font(.system(size: 12.5, weight: .bold)).foregroundColor(TemaCal.testo).lineLimit(1)
                        if !p.strumento.isEmpty {
                            Text(p.strumento).font(.system(size: 9.5, weight: .semibold)).foregroundColor(TemaCal.tenue).lineLimit(1)
                        }
                    }
                    Spacer(minLength: 2)
                    // barra della percentuale
                    ZStack(alignment: .leading) {
                        Capsule().fill(Color.white.opacity(0.1)).frame(width: 54, height: 5)
                        Capsule().fill(Colori.giallo).frame(width: max(3, 54 * min(1, p.perc / 100)), height: 5)
                    }
                    Text(String(format: "%.1f%%", p.perc)).font(.bric(11)).foregroundColor(Colori.giallo)
                        .frame(width: 42, alignment: .trailing)
                }
            }
            Spacer(minLength: 0)
        }
        .padding(14)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }
}
