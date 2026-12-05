import WidgetKit
import SwiftUI

struct Voce: TimelineEntry {
    let date: Date
    let t: Tornei
}

/// Dati scaricati dal sito: ogni 30 minuti, ogni 10 durante un torneo in diretta.
struct Fornitore: TimelineProvider {
    func placeholder(in context: Context) -> Voce { Voce(date: Date(), t: .esempio) }

    func getSnapshot(in context: Context, completion: @escaping (Voce) -> Void) {
        if context.isPreview { return completion(placeholder(in: context)) }
        Task { completion(Voce(date: Date(), t: await Carica.tornei())) }
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<Voce>) -> Void) {
        Task {
            let t = await Carica.tornei()
            let minuti: Double = (t.liveVr.isEmpty && t.liveRg.isEmpty) ? 30 : 10
            completion(Timeline(entries: [Voce(date: Date(), t: t)], policy: .after(Date().addingTimeInterval(minuti * 60))))
        }
    }
}

struct VistaWidgetTornei: View {
    @Environment(\.widgetFamily) private var famiglia
    let voce: Voce

    var body: some View {
        Group {
            if famiglia == .systemSmall {
                let q = QuadratoTornei(t: voce.t)
                q.widgetURL(q.link)
            } else {
                MedioTornei(t: voce.t)
            }
        }
        .containerBackground(for: .widget) {
            if famiglia == .systemSmall { Colori.nero } else { Colori.sfondo }
        }
    }
}

struct WidgetTornei: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "tornei", provider: Fornitore()) { VistaWidgetTornei(voce: $0) }
            .configurationDisplayName(Testi.wTornei)
            .description(Testi.dTornei)
            .supportedFamilies([.systemSmall, .systemMedium])
            .contentMarginsDisabled()
    }
}

@main
struct PacchettoWidget: WidgetBundle {
    var body: some Widget {
        WidgetTornei()
        WidgetCalendario()
        WidgetCP()
        WidgetBacheca()
        WidgetLocali()
        WidgetUsage()
    }
}
