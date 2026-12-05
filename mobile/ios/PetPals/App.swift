// Pet Pals for iPhone and iPad. Shows the game (the bundled www folder) in a WKWebView and
// connects it to iOS: VoiceOver announcements, the iPhone's speech voice, and saving progress.
// Copyright (C) 2026 carol. GNU AGPL v3 or later.

import AVFoundation
import SwiftUI
import UniformTypeIdentifiers
import WebKit

// The game's name and colors; the rest of this file is the same for every game.
private let backgroundColor = UIColor(red: 1.0, green: 0.973, blue: 0.925, alpha: 1)  // #fff8ec

@main
struct GameApp: App {
    init() {
        // Sounds mix with other audio (and with VoiceOver) instead of stopping it.
        try? AVAudioSession.sharedInstance().setCategory(.ambient, options: [.mixWithOthers])
    }

    var body: some Scene {
        WindowGroup {
            GameView()
                .background(Color(backgroundColor))
        }
    }
}

struct GameView: UIViewControllerRepresentable {
    func makeUIViewController(context: Context) -> GameViewController { GameViewController() }
    func updateUIViewController(_ controller: GameViewController, context: Context) {}
}

/// Serves the bundled www folder at app://localhost/ so the game has a stable home
/// address and can save progress with localStorage. Nothing is loaded from the internet.
final class AssetHandler: NSObject, WKURLSchemeHandler {
    private let root = Bundle.main.resourceURL!.appendingPathComponent("www").standardizedFileURL

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { return }
        var path = url.path
        if path.isEmpty || path == "/" { path = "/index.html" }
        let file = root.appendingPathComponent(String(path.dropFirst())).standardizedFileURL
        guard file.path.hasPrefix(root.path), let data = try? Data(contentsOf: file) else {
            task.didFailWithError(URLError(.fileDoesNotExist))
            return
        }
        let mime = UTType(filenameExtension: file.pathExtension)?.preferredMIMEType ?? "application/octet-stream"
        let response = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1",
                                       headerFields: ["Content-Type": mime, "Content-Length": "\(data.count)"])!
        task.didReceive(response)
        task.didReceive(data)
        task.didFinish()
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}
}

final class GameViewController: UIViewController, WKScriptMessageHandler, WKNavigationDelegate {
    private var web: WKWebView!
    private let speech = AVSpeechSynthesizer()

    override func loadView() {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(AssetHandler(), forURLScheme: "app")
        config.mediaTypesRequiringUserActionForPlayback = []
        config.allowsInlineMediaPlayback = true

        // window.AppNative is the same set of functions the Android app gives the game.
        let bridge = """
        window.__voiceOverOn = \(UIAccessibility.isVoiceOverRunning);
        window.AppNative = {
          speak: function (t, r) { window.webkit.messageHandlers.app.postMessage({cmd: "speak", text: String(t), rate: Number(r) || 1}); },
          stop: function () { window.webkit.messageHandlers.app.postMessage({cmd: "stop"}); },
          announce: function (t) { window.webkit.messageHandlers.app.postMessage({cmd: "announce", text: String(t)}); },
          isScreenReaderOn: function () { return !!window.__voiceOverOn; }
        };
        """
        config.userContentController.addUserScript(
            WKUserScript(source: bridge, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        config.userContentController.add(self, name: "app")

        web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.isOpaque = false
        web.backgroundColor = backgroundColor
        web.scrollView.backgroundColor = backgroundColor
        web.allowsBackForwardNavigationGestures = false
        view = web
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        NotificationCenter.default.addObserver(
            self, selector: #selector(voiceOverChanged),
            name: UIAccessibility.voiceOverStatusDidChangeNotification, object: nil)
        web.load(URLRequest(url: URL(string: "app://localhost/index.html")!))
    }

    @objc private func voiceOverChanged() {
        web.evaluateJavaScript("window.__voiceOverOn = \(UIAccessibility.isVoiceOverRunning);")
    }

    // Messages from the game.
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let body = message.body as? [String: Any], let cmd = body["cmd"] as? String else { return }
        switch cmd {
        case "speak":
            let utterance = AVSpeechUtterance(string: body["text"] as? String ?? "")
            let rate = Float((body["rate"] as? Double) ?? 1)
            utterance.rate = min(max(AVSpeechUtteranceDefaultSpeechRate * rate, AVSpeechUtteranceMinimumSpeechRate),
                                 AVSpeechUtteranceMaximumSpeechRate)
            speech.stopSpeaking(at: .immediate)
            speech.speak(utterance)
        case "stop":
            speech.stopSpeaking(at: .immediate)
        case "announce":
            UIAccessibility.post(notification: .announcement, argument: body["text"] as? String ?? "")
        default:
            break
        }
    }

    // The game never leaves its own pages.
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(action.request.url?.scheme == "app" ? .allow : .cancel)
    }
}
