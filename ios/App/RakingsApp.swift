import SwiftUI

/// App rAKings VGC per iPhone: apre il sito a tutto schermo (come l'app Android) con ?app=ios.
/// Il sito riconosce l'app e usa le stesse regole della versione Play Store: pallini al posto
/// delle immagini, «Pagina del torneo» al posto di «Iscriviti» per i tornei con premi.
@main
struct RakingsApp: App {
    @UIApplicationDelegateAdaptor(Notifiche.self) private var notifiche
    @StateObject private var sito = Sito()

    var body: some Scene {
        WindowGroup {
            let a = ProcessInfo.processInfo.arguments
            if a.contains("-anteprimaWidget") {
                AnteprimaWidget(pagina: 1)
            } else if a.contains("-anteprimaWidget2") {
                AnteprimaWidget(pagina: 2)
            } else if a.contains("-anteprimaWidget3") {
                AnteprimaWidget(pagina: 3)
            } else {
                principale
            }
        }
    }

    private var principale: some View {
            ZStack {
                Color("Sfondo").ignoresSafeArea()
                VistaSito(sito: sito).ignoresSafeArea()
                if sito.offline {
                    Offline { sito.ricarica() }
                }
            }
            // link dai widget (prossimo step): rakingsvgc://apri?h=cal-2026-12-02 apre il sito su #cal-2026-12-02
            .onOpenURL { sito.apri(link: $0) }
            .task {
                // solo per le prove nel simulatore: -provaNotifica <link> fa come il tocco su una notifica con quel link
                let a = ProcessInfo.processInfo.arguments
                if let i = a.firstIndex(of: "-provaNotifica"), i + 1 < a.count, let u = URL(string: a[i + 1]) {
                    try? await Task.sleep(nanoseconds: 8_000_000_000)
                    NotificationCenter.default.post(name: Notifiche.aperturaLink, object: u)
                }
            }
    }
}

/// Schermata mostrata quando manca la connessione al primo avvio.
struct Offline: View {
    let riprova: () -> Void
    var body: some View {
        VStack(spacing: 14) {
            Text("Nessuna connessione").font(.headline)
            Text("rAKings VGC ha bisogno di internet per mostrare tornei e risultati.")
                .font(.subheadline).multilineTextAlignment(.center).opacity(0.8)
            Button("Riprova", action: riprova)
                .buttonStyle(.borderedProminent).tint(Color(red: 0.88, green: 0.11, blue: 0.18))
        }
        .padding(28)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color("Sfondo"))
    }
}
