// Ply Viewer: a small Mac app that opens .ply files in viewer.html. Everything stays on this Mac.
import AppKit
import WebKit
import UniformTypeIdentifiers

/// Serves viewer.html and the opened file to the page, in pieces so big files don't fill memory.
final class Files: NSObject, WKURLSchemeHandler {
    var file: URL?
    private var stopped = Set<ObjectIdentifier>()
    func webView(_ w: WKWebView, start task: WKURLSchemeTask) {
        let url = task.request.url!, page = url.path == "/index.html"
        let target = page ? Bundle.main.url(forResource: "viewer", withExtension: "html") : url.path == "/file" ? file : nil
        guard let target, let h = try? FileHandle(forReadingFrom: target) else {
            task.didReceive(HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1", headerFields: nil)!); task.didFinish(); return
        }
        task.didReceive(HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1",
            headerFields: ["Content-Type": page ? "text/html; charset=utf-8" : "application/octet-stream", "Cache-Control": "no-store"])!)
        send(h, task)
    }
    private func send(_ h: FileHandle, _ task: WKURLSchemeTask) {
        if stopped.remove(ObjectIdentifier(task)) != nil { return }
        do {
            guard let d = try h.read(upToCount: 4 << 20), !d.isEmpty else { task.didFinish(); return }
            task.didReceive(d); DispatchQueue.main.async { self.send(h, task) }
        } catch { task.didFailWithError(error) }
    }
    func webView(_ w: WKWebView, stop task: WKURLSchemeTask) { stopped.insert(ObjectIdentifier(task)) }
}

final class Viewer: NSObject, NSWindowDelegate, WKNavigationDelegate, WKScriptMessageHandler {
    let window: NSWindow, web: WKWebView, files = Files()
    var ready = false
    init(_ file: URL?) {
        let c = WKWebViewConfiguration(); c.setURLSchemeHandler(files, forURLScheme: "plyviewer")
        web = WKWebView(frame: NSRect(x: 0, y: 0, width: 1280, height: 820), configuration: c)
        window = NSWindow(contentRect: web.frame, styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        super.init()
        c.userContentController.add(self, name: "app")
        files.file = file
        window.titlebarAppearsTransparent = true; window.titleVisibility = .hidden; window.isReleasedWhenClosed = false
        window.appearance = NSAppearance(named: .darkAqua); window.backgroundColor = NSColor(red: 0.098, green: 0.106, blue: 0.102, alpha: 1)
        window.minSize = NSSize(width: 560, height: 420); window.contentView = web; window.delegate = self; window.center()
        web.navigationDelegate = self; web.underPageBackgroundColor = window.backgroundColor
        web.load(URLRequest(url: URL(string: "plyviewer://app/index.html")!))
        window.makeKeyAndOrderFront(nil)
    }
    func show(_ f: URL) { files.file = f; if ready { push() } }
    private func push() {
        guard let f = files.file else { return }
        window.title = f.lastPathComponent; window.representedURL = f
        NSDocumentController.shared.noteNewRecentDocumentURL(f)
        let size = (try? FileManager.default.attributesOfItem(atPath: f.path)[.size] as? Int) ?? 0
        web.callAsyncJavaScript("openURL(name,size,'plyviewer://app/file')", arguments: ["name": f.lastPathComponent, "size": size], in: nil, in: .page)
    }
    func webView(_ w: WKWebView, didFinish n: WKNavigation!) { ready = true; push(); snapshotIfAsked() }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { ready = false; w.reload() }
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { (NSApp.delegate as? App)?.openPanel(nil) }
    func windowWillClose(_ n: Notification) {
        web.configuration.userContentController.removeScriptMessageHandler(forName: "app"); (NSApp.delegate as? App)?.viewers.removeAll { $0 === self }
    }
    /// For testing: `--snapshot out.png` saves what the window shows, prints the state, then quits.
    private func snapshotIfAsked() {
        let a = CommandLine.arguments
        guard let i = a.firstIndex(of: "--snapshot"), i + 1 < a.count else { return }
        let start = Date()
        func poll() {
            web.evaluateJavaScript("window.__state") { s, _ in
                let s = s as? String ?? "?"
                if (s == "loading" || s == "empty") && Date().timeIntervalSince(start) < 60 { DispatchQueue.main.asyncAfter(deadline: .now() + 0.1, execute: poll); return }
                print(s, String(format: "%.1f s", Date().timeIntervalSince(start)))
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
                    self.web.takeSnapshot(with: nil) { img, _ in
                        if let t = img?.tiffRepresentation, let p = NSBitmapImageRep(data: t)?.representation(using: .png, properties: [:]) { try? p.write(to: URL(fileURLWithPath: a[i + 1])) }
                        exit(0)
                    }
                }
            }
        }
        poll()
    }
}

final class App: NSObject, NSApplicationDelegate {
    var viewers: [Viewer] = []
    func application(_ a: NSApplication, open urls: [URL]) { urls.forEach(open) }
    func open(_ u: URL) {
        if let v = viewers.first(where: { $0.files.file == nil }) { v.show(u); v.window.makeKeyAndOrderFront(nil); return }
        let last = viewers.last?.window; let v = Viewer(u); viewers.append(v)
        if let last { v.window.setFrameTopLeftPoint(NSPoint(x: last.frame.minX + 28, y: last.frame.maxY - 28)) }
    }
    func applicationDidFinishLaunching(_ n: Notification) {
        NSApp.activate(ignoringOtherApps: true)
        if let f = CommandLine.arguments.dropFirst().first(where: { $0.lowercased().hasSuffix(".ply") }) { open(URL(fileURLWithPath: f)) }
        DispatchQueue.main.async { if self.viewers.isEmpty { self.viewers.append(Viewer(nil)) } }
    }
    func applicationShouldHandleReopen(_ a: NSApplication, hasVisibleWindows v: Bool) -> Bool { if !v { viewers.append(Viewer(nil)) }; return true }
    func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { true }
    @objc func openPanel(_ s: Any?) {
        let p = NSOpenPanel(); p.allowsMultipleSelection = true
        p.allowedContentTypes = [UTType("public.polygon-file-format") ?? .data]
        if p.runModal() == .OK { p.urls.forEach(open) }
    }
}

// `--make-default` asks macOS to open every .ply with this app.
if CommandLine.arguments.contains("--make-default") {
    NSWorkspace.shared.setDefaultApplication(at: Bundle.main.bundleURL, toOpen: UTType("public.polygon-file-format")!) { e in
        print(e.map { "failed: \($0)" } ?? "ok"); exit(e == nil ? 0 : 1)
    }
    RunLoop.main.run()
}

let app = NSApplication.shared, delegate = App(); app.delegate = delegate; app.setActivationPolicy(.regular)
func menu(_ t: String, _ items: [NSMenuItem]) -> NSMenuItem { let m = NSMenu(title: t); items.forEach(m.addItem); let i = NSMenuItem(); i.submenu = m; return i }
let full = NSMenuItem(title: "Enter Full Screen", action: #selector(NSWindow.toggleFullScreen(_:)), keyEquivalent: "f"); full.keyEquivalentModifierMask = [.command, .control]
let bar = NSMenu()
bar.addItem(menu("Ply Viewer", [NSMenuItem(title: "Hide Ply Viewer", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h"), NSMenuItem(title: "Quit Ply Viewer", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")]))
bar.addItem(menu("File", [NSMenuItem(title: "Open…", action: #selector(App.openPanel(_:)), keyEquivalent: "o"), NSMenuItem(title: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")]))
bar.addItem(menu("View", [full]))
app.mainMenu = bar
app.run()
