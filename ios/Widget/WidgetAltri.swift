import WidgetKit
import SwiftUI
import AppIntents

private func famiglia(_ f: WidgetFamily) -> Int { f == .systemSmall ? 0 : (f == .systemLarge ? 2 : 1) }
private func traUnOra() -> Date { Date().addingTimeInterval(3600) }

// MARK: - CP bar (impostazioni: giocatore da seguire e classifica sì/no, con «Modifica widget»)

struct ImpostazioniCP: WidgetConfigurationIntent {
    static var title: LocalizedStringResource = "CP bar"
    static var description = IntentDescription("Il giocatore da seguire e la classifica CP")

    @Parameter(title: "Giocatore (nome come nella CP bar)")
    var giocatore: String?

    @Parameter(title: "Mostra la classifica", default: true)
    var classifica: Bool
}

struct VoceCP: TimelineEntry {
    let date: Date
    let d: DatiCP
    let classifica: Bool
}

struct FornitoreCP: AppIntentTimelineProvider {
    func placeholder(in context: Context) -> VoceCP { VoceCP(date: Date(), d: .esempio, classifica: true) }

    func snapshot(for c: ImpostazioniCP, in context: Context) async -> VoceCP {
        if context.isPreview { return placeholder(in: context) }
        return VoceCP(date: Date(), d: await Carica.cp(giocatore: c.giocatore), classifica: c.classifica)
    }

    func timeline(for c: ImpostazioniCP, in context: Context) async -> Timeline<VoceCP> {
        let v = VoceCP(date: Date(), d: await Carica.cp(giocatore: c.giocatore), classifica: c.classifica)
        return Timeline(entries: [v], policy: .after(traUnOra()))
    }
}

struct VistaWidgetCP: View {
    @Environment(\.widgetFamily) private var f
    let voce: VoceCP
    var body: some View {
        VistaCP(d: voce.d, famiglia: famiglia(f), classifica: voce.classifica)
            .widgetURL(Collegamento.apri("cpbar"))
            .containerBackground(for: .widget) { Colori.sfondo }
    }
}

struct WidgetCP: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "cp", intent: ImpostazioniCP.self, provider: FornitoreCP()) { VistaWidgetCP(voce: $0) }
            .configurationDisplayName("CP bar")
            .description(Testi.it ? "Il tuo giocatore e la classifica CP" : "Your player and the CP ranking")
            .supportedFamilies([.systemSmall, .systemMedium, .systemLarge])
            .contentMarginsDisabled()
    }
}

// MARK: - Bacheca

struct VoceBacheca: TimelineEntry {
    let date: Date
    let annunci: [Annuncio]
}

struct FornitoreBacheca: TimelineProvider {
    func placeholder(in context: Context) -> VoceBacheca {
        VoceBacheca(date: Date(), annunci: [Annuncio(titolo: "rAKings VGC", testo: Testi.it ? "Ultimi annunci" : "Latest announcements",
                                                     autore: "rAKings VGC", fissato: true, link: Collegamento.apri(""), foto: nil)])
    }
    func getSnapshot(in context: Context, completion: @escaping (VoceBacheca) -> Void) {
        if context.isPreview { return completion(placeholder(in: context)) }
        Task { completion(VoceBacheca(date: Date(), annunci: await Carica.bacheca(quanti: 3))) }
    }
    func getTimeline(in context: Context, completion: @escaping (Timeline<VoceBacheca>) -> Void) {
        Task {
            let v = VoceBacheca(date: Date(), annunci: await Carica.bacheca(quanti: context.family == .systemLarge ? 3 : 1))
            completion(Timeline(entries: [v], policy: .after(traUnOra())))
        }
    }
}

struct VistaWidgetBacheca: View {
    @Environment(\.widgetFamily) private var f
    let voce: VoceBacheca
    var body: some View {
        VistaBacheca(annunci: voce.annunci, famiglia: famiglia(f))
            .widgetURL(Collegamento.apri(""))
            .containerBackground(for: .widget) { Colori.sfondo }
    }
}

struct WidgetBacheca: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "bacheca", provider: FornitoreBacheca()) { VistaWidgetBacheca(voce: $0) }
            .configurationDisplayName(TestiAltri.bacheca)
            .description(Testi.it ? "Ultimi annunci" : "Latest announcements")
            .supportedFamilies([.systemMedium, .systemLarge])
            .contentMarginsDisabled()
    }
}

// MARK: - Top 8 dei locali

struct VoceLocali: TimelineEntry {
    let date: Date
    let lista: [TopLocale]
}

struct FornitoreLocali: TimelineProvider {
    func placeholder(in context: Context) -> VoceLocali {
        VoceLocali(date: Date(), lista: [TopLocale(titolo: "Coppa di Lega", negozio: "PlayTime", citta: "Merate", data: "8 novembre",
                                                   giocatori: 19, top: ["Giocatore 1", "Giocatore 2", "Giocatore 3", "Giocatore 4"],
                                                   squadra: [], link: Collegamento.apri(""))])
    }
    func getSnapshot(in context: Context, completion: @escaping (VoceLocali) -> Void) {
        if context.isPreview { return completion(placeholder(in: context)) }
        Task { completion(VoceLocali(date: Date(), lista: await Carica.locali())) }
    }
    func getTimeline(in context: Context, completion: @escaping (Timeline<VoceLocali>) -> Void) {
        Task { completion(Timeline(entries: [VoceLocali(date: Date(), lista: await Carica.locali())], policy: .after(traUnOra()))) }
    }
}

struct VistaWidgetLocali: View {
    @Environment(\.widgetFamily) private var f
    let voce: VoceLocali
    var body: some View {
        VistaLocali(lista: voce.lista, famiglia: famiglia(f))
            .containerBackground(for: .widget) { Colori.sfondo }
    }
}

struct WidgetLocali: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "locali", provider: FornitoreLocali()) { VistaWidgetLocali(voce: $0) }
            .configurationDisplayName(TestiAltri.locali)
            .description(Testi.it ? "Ultime Top 8 dei tornei locali" : "Latest Top 8s of local tournaments")
            .supportedFamilies([.systemMedium, .systemLarge])
            .contentMarginsDisabled()
    }
}

// MARK: - Top usage

struct VoceUsage: TimelineEntry {
    let date: Date
    let u: DatiUsage
}

struct FornitoreUsage: TimelineProvider {
    func placeholder(in context: Context) -> VoceUsage {
        VoceUsage(date: Date(), u: DatiUsage(reg: "M-C", tornei: 10, righe: [UsoPokemon(nome: "Rillaboom", perc: 45.2, strumento: "Miracle Seed"),
                                                                             UsoPokemon(nome: "Incineroar", perc: 32.5, strumento: "Sitrus Berry")]))
    }
    func getSnapshot(in context: Context, completion: @escaping (VoceUsage) -> Void) {
        if context.isPreview { return completion(placeholder(in: context)) }
        Task { completion(VoceUsage(date: Date(), u: await Carica.usage())) }
    }
    func getTimeline(in context: Context, completion: @escaping (Timeline<VoceUsage>) -> Void) {
        Task { completion(Timeline(entries: [VoceUsage(date: Date(), u: await Carica.usage())], policy: .after(Date().addingTimeInterval(3 * 3600)))) }
    }
}

struct VistaWidgetUsage: View {
    @Environment(\.widgetFamily) private var f
    let voce: VoceUsage
    var body: some View {
        VistaUsage(u: voce.u, famiglia: famiglia(f))
            .widgetURL(Collegamento.apri(""))
            .containerBackground(for: .widget) { Colori.sfondo }
    }
}

struct WidgetUsage: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "usage", provider: FornitoreUsage()) { VistaWidgetUsage(voce: $0) }
            .configurationDisplayName(TestiAltri.usage)
            .description(Testi.it ? "Pokémon più usati del regolamento in corso" : "Most used Pokémon of the current regulation")
            .supportedFamilies([.systemMedium, .systemLarge])
            .contentMarginsDisabled()
    }
}
