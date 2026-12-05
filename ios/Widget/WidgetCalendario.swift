import WidgetKit
import SwiftUI
import AppIntents

/// Frecce ‹ › del widget Calendario (iOS 17: pulsanti dentro il widget). Dopo 5 minuti torna al mese corrente, come su Android.
enum MeseScelto {
    static let chiave = "cal_spostamento", quando = "cal_quando"
    static func spostamento() -> Int {
        let d = UserDefaults.standard
        if Date().timeIntervalSince1970 - d.double(forKey: quando) > 300 { return 0 }
        return d.integer(forKey: chiave)
    }
}

struct CambiaMese: AppIntent {
    static var title: LocalizedStringResource = "Cambia mese"
    static var isDiscoverable = false

    @Parameter(title: "Passo") var passo: Int

    init() {}
    init(passo: Int) { self.passo = passo }

    func perform() async throws -> some IntentResult {
        let d = UserDefaults.standard
        d.set(MeseScelto.spostamento() + passo, forKey: MeseScelto.chiave)
        d.set(Date().timeIntervalSince1970, forKey: MeseScelto.quando)
        return .result()
    }
}

struct VoceCal: TimelineEntry {
    let date: Date
    let t: Tornei
    let anno: Int
    let mese: Int
}

struct FornitoreCal: TimelineProvider {
    private func voce(_ t: Tornei, spostamento: Int) -> VoceCal {
        let c = Calendar.current
        let d = c.date(byAdding: .month, value: spostamento, to: Date()) ?? Date()
        return VoceCal(date: Date(), t: t, anno: c.component(.year, from: d), mese: c.component(.month, from: d))
    }

    func placeholder(in context: Context) -> VoceCal { voce(.esempio, spostamento: 0) }

    func getSnapshot(in context: Context, completion: @escaping (VoceCal) -> Void) {
        if context.isPreview { return completion(placeholder(in: context)) }
        Task { completion(voce(await Carica.tornei(fresco: 600), spostamento: MeseScelto.spostamento())) }
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<VoceCal>) -> Void) {
        Task {
            let sp = MeseScelto.spostamento()
            let t = await Carica.tornei(fresco: 600)      // le frecce non riscaricano i dati ogni volta
            // su un altro mese: tra 5 minuti torna al mese corrente; altrimenti ogni 30 minuti (10 durante un torneo live)
            let minuti: Double = sp != 0 ? 5 : ((t.liveVr.isEmpty && t.liveRg.isEmpty) ? 30 : 10)
            completion(Timeline(entries: [voce(t, spostamento: sp)], policy: .after(Date().addingTimeInterval(minuti * 60))))
        }
    }
}

struct VistaWidgetCal: View {
    let voce: VoceCal
    var body: some View {
        Calendario(t: voce.t, anno: voce.anno, mese: voce.mese,
                   prec: Button(intent: CambiaMese(passo: -1)) { Image(systemName: "chevron.left") }.buttonStyle(.plain),
                   succ: Button(intent: CambiaMese(passo: 1)) { Image(systemName: "chevron.right") }.buttonStyle(.plain))
            .containerBackground(for: .widget) { Colori.sfondo }
    }
}

struct WidgetCalendario: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "calendario", provider: FornitoreCal()) { VistaWidgetCal(voce: $0) }
            .configurationDisplayName(Testi.it ? "Calendario" : "Calendar")
            .description(Testi.it ? "Il mese con tutti i tornei, LIVE durante Regionali e VR" : "Month calendar with all the tournaments, LIVE during Regionals and VRs")
            .supportedFamilies([.systemLarge])
            .contentMarginsDisabled()
    }
}
