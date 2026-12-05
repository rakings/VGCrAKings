import SwiftUI

/// Solo per le prove: aprendo l'app con l'argomento -anteprimaWidget (pagina 1), -anteprimaWidget2 o -anteprimaWidget3
/// mostra i widget con i dati veri, cosi' il flusso di GitHub puo' fotografarli nel simulatore
/// (i widget sulla Home non si fotografano da soli). Grandezze: piccolo 170, medio 364x170, grande 364x382.
struct AnteprimaWidget: View {
    let pagina: Int
    @State private var t: Tornei?
    @State private var cp: DatiCP?
    @State private var bk: [Annuncio] = []
    @State private var lc: [TopLocale] = []
    @State private var us = DatiUsage()

    private func scheda<V: View>(_ v: V, _ w: CGFloat, _ h: CGFloat) -> some View {
        v.frame(width: w, height: h)
            .background(Colori.sfondo)
            .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
    }

    private func titolo(_ s: String) -> some View { Text(s).font(.headline).foregroundColor(.white) }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                if pagina == 1, let t {
                    titolo("Widget Tornei")
                    QuadratoTornei(t: t).frame(width: 170, height: 170)
                        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                    scheda(MedioTornei(t: t), 364, 170)
                    titolo("Widget Calendario")
                    let oggi = Calendar.current.dateComponents([.year, .month], from: Date())
                    scheda(Calendario(t: t, anno: oggi.year ?? 2026, mese: oggi.month ?? 1,
                                      prec: Image(systemName: "chevron.left"), succ: Image(systemName: "chevron.right")), 364, 382)
                } else if pagina == 2, let cp {
                    titolo("CP bar (con «Francesco Pio P» scelto)")
                    HStack(spacing: 12) {
                        scheda(VistaCP(d: cp, famiglia: 0, classifica: true), 170, 170)
                        scheda(VistaCP(d: DatiCP(righe: cp.righe, soglia: cp.soglia, sogliaPos: cp.sogliaPos), famiglia: 0, classifica: true), 170, 170)
                    }
                    scheda(VistaCP(d: cp, famiglia: 1, classifica: true), 364, 170)
                    titolo("Bacheca")
                    scheda(VistaBacheca(annunci: bk, famiglia: 1), 364, 170)
                    scheda(VistaBacheca(annunci: bk, famiglia: 2), 364, 382)
                } else if pagina == 3 {
                    titolo("Top 8 dei locali")
                    scheda(VistaLocali(lista: lc, famiglia: 1), 364, 170)
                    scheda(VistaLocali(lista: lc, famiglia: 2), 364, 382)
                    titolo("Top usage")
                    scheda(VistaUsage(u: us, famiglia: 1), 364, 170)
                } else {
                    ProgressView().tint(.white)
                }
            }
            .padding(.horizontal, 14)
            .padding(.top, 8)
            .frame(maxWidth: .infinity, alignment: .leading)
        }
        .background(Color(red: 0.15, green: 0.15, blue: 0.2).ignoresSafeArea())
        .task {
            switch pagina {
            case 2:
                cp = await Carica.cp(giocatore: "francesco pio p")
                bk = await Carica.bacheca(quanti: 3)
            case 3:
                lc = await Carica.locali()
                us = await Carica.usage()
            default:
                t = await Carica.tornei()
            }
        }
    }
}
