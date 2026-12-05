import SwiftUI
import UserNotifications
import FirebaseCore
import FirebaseMessaging

/// Notifiche native dell'app iPhone (Firebase Cloud Messaging, lo stesso servizio del sito e dell'app Android).
/// I nostri script mandano gia' «notification» (titolo e testo) + «data.link»: Firebase le consegna anche agli iPhone.
/// Senza il file GoogleService-Info.plist (si aggiunge dalla console Firebase) l'app funziona lo stesso, solo senza notifiche.
final class Notifiche: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate, MessagingDelegate {
    static let attive: Bool = Bundle.main.path(forResource: "GoogleService-Info", ofType: "plist") != nil
    static let chiaveStato = "notifiche_stato"
    /// link toccato in una notifica: lo apre il sito (vedi Sito)
    static let aperturaLink = Notification.Name("rakingsApriLink")

    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        if Notifiche.attive {
            FirebaseApp.configure()
            Messaging.messaging().delegate = self
        }
        Notifiche.aggiornaStato()
        // se il permesso c'e' gia', si chiede subito ad Apple il codice del telefono (serve a Firebase)
        UNUserNotificationCenter.current().getNotificationSettings { s in
            if s.authorizationStatus == .authorized || s.authorizationStatus == .provisional {
                DispatchQueue.main.async { application.registerForRemoteNotifications() }
            }
        }
        return true
    }

    func application(_ application: UIApplication, didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        if Notifiche.attive { Messaging.messaging().apnsToken = deviceToken }
    }

    func application(_ application: UIApplication, didFailToRegisterForRemoteNotificationsWithError error: Error) {
        print("Notifiche: registrazione con Apple non riuscita: \(error.localizedDescription)")
    }

    /// stato del permesso nella forma del sito: "granted", "denied" o "default" (salvato per la pagina che si apre)
    static func aggiornaStato(_ fatto: ((String) -> Void)? = nil) {
        UNUserNotificationCenter.current().getNotificationSettings { s in
            let st: String
            switch s.authorizationStatus {
            case .authorized, .provisional, .ephemeral: st = "granted"
            case .denied: st = "denied"
            default: st = "default"
            }
            UserDefaults.standard.set(st, forKey: Notifiche.chiaveStato)
            fatto?(st)
        }
    }

    static func chiediPermesso(_ fatto: @escaping (Bool) -> Void) {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { ok, _ in
            Notifiche.aggiornaStato()
            if ok { DispatchQueue.main.async { UIApplication.shared.registerForRemoteNotifications() } }
            fatto(ok)
        }
    }

    /// codice Firebase del telefono: il sito lo manda al Worker come quello del browser
    static func token(_ fatto: @escaping (String) -> Void) {
        guard attive else { return fatto("") }
        Messaging.messaging().token { t, errore in
            if let errore { print("Notifiche: token non disponibile: \(errore.localizedDescription)") }
            fatto(t ?? "")
        }
    }

    static func cancellaToken(_ fatto: @escaping () -> Void) {
        guard attive else { return fatto() }
        Messaging.messaging().deleteToken { _ in fatto() }
    }

    // notifica arrivata con l'app aperta: si mostra lo stesso, come banner
    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        completionHandler([.banner, .list, .sound])
    }

    // tocco sulla notifica: si apre il link del torneo / della sezione
    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void) {
        let info = response.notification.request.content.userInfo
        if let link = (info["link"] as? String) ?? (info["url"] as? String), let url = URL(string: link) {
            DispatchQueue.main.async { NotificationCenter.default.post(name: Notifiche.aperturaLink, object: url) }
        }
        completionHandler()
    }

    func messaging(_ messaging: Messaging, didReceiveRegistrationToken fcmToken: String?) {
        // il sito rilegge il token all'apertura e lo riallinea con il Worker (come succede gia' nel browser)
    }
}
