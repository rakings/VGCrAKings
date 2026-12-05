import SwiftUI

/// Solo per le prove: aprendo l'app con l'argomento -anteprimaWidget mostra i widget con i dati veri,
/// cosi' il flusso di GitHub puo' fotografarli nel simulatore (i widget sulla Home non si fotografano da soli).
struct AnteprimaWidget: View {
    @State private var t: Tornei?

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                Text("Widget Tornei").font(.title2.bold()).foregroundColor(.white)
                if let t {
                    QuadratoTornei(t: t)
                        .frame(width: 170, height: 170)
                        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                    MedioTornei(t: t)
                        .frame(width: 364, height: 170)
                        .background(Colori.sfondo)
                        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                    Text("Widget Calendario").font(.title2.bold()).foregroundColor(.white)
                    let oggi = Calendar.current.dateComponents([.year, .month], from: Date())
                    Calendario(t: t, anno: oggi.year ?? 2026, mese: oggi.month ?? 1, prec: Image(systemName: "chevron.left"), succ: Image(systemName: "chevron.right"))
                        .frame(width: 364, height: 382)
                        .background(Colori.sfondo)
                        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                    Text("Esempio con un solo torneo e LIVE").font(.headline).foregroundColor(.white)
                    QuadratoTornei(t: Tornei(vr: nil, rg: Tornei.esempio.rg, liveRg: "1"))
                        .frame(width: 170, height: 170)
                        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
                } else {
                    ProgressView().tint(.white)
                }
            }
            .padding(24)
            .frame(maxWidth: .infinity, alignment: .leading)
        }
        .background(Color(red: 0.15, green: 0.15, blue: 0.2).ignoresSafeArea())
        .task { t = await Carica.tornei() }
    }
}
