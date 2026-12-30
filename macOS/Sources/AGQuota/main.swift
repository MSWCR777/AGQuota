import AppKit
import SwiftUI

final class IslandPanel: NSPanel {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { false }
}

final class FirstMouseHostingView<Content: View>: NSHostingView<Content> {
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    let store = QuotaStore()
    let island = IslandState()
    var panel: IslandPanel!

    static let compactSize = NSSize(width: 330, height: 70)
    static let expandedSize = NSSize(width: 400, height: 480)
    static let antigravityBundleID = "com.google.antigravity"

    private var dragStart: (mouse: NSPoint, origin: NSPoint)?
    private var visibilityTimer: Timer?
    private var shown = false

    /// Anchor = top-centre point of the island, in screen coordinates. Persisted.
    private var anchor: NSPoint? {
        get {
            let d = UserDefaults.standard
            guard d.object(forKey: "anchorX") != nil else { return nil }
            return NSPoint(x: d.double(forKey: "anchorX"), y: d.double(forKey: "anchorY"))
        }
        set {
            guard let p = newValue else { return }
            UserDefaults.standard.set(p.x, forKey: "anchorX")
            UserDefaults.standard.set(p.y, forKey: "anchorY")
        }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        panel = IslandPanel(contentRect: NSRect(origin: .zero, size: Self.compactSize),
                            styleMask: [.borderless, .nonactivatingPanel],
                            backing: .buffered, defer: false)
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = false
        panel.level = .floating
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .ignoresCycle]
        panel.hidesOnDeactivate = false
        panel.alphaValue = 0

        let host = FirstMouseHostingView(rootView: IslandRootView(store: store, island: island))
        host.wantsLayer = true
        host.layer?.backgroundColor = .clear
        panel.contentView = host

        island.onToggle = { [weak self] expand in self?.setExpanded(expand) }
        island.onDragChanged = { [weak self] in self?.dragChanged() }
        island.onDragEnded = { [weak self] in self?.dragEnded() }
        place(size: Self.compactSize)

        NotificationCenter.default.addObserver(self, selector: #selector(screensChanged),
                                               name: NSApplication.didChangeScreenParametersNotification, object: nil)
        store.start()

        updateVisibility()
        visibilityTimer = Timer.scheduledTimer(withTimeInterval: 0.8, repeats: true) { [weak self] _ in
            self?.updateVisibility()
        }
    }

    // MARK: Visibility — only while an Antigravity window is on screen (not minimised / hidden)

    private func antigravityWindowVisible() -> Bool {
        let apps = NSWorkspace.shared.runningApplications.filter { $0.bundleIdentifier == Self.antigravityBundleID }
        let pids = Set(apps.filter { !$0.isHidden }.map { $0.processIdentifier })
        guard !pids.isEmpty,
              let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID)
                as? [[String: Any]] else { return false }
        return list.contains { w in
            guard let pid = w[kCGWindowOwnerPID as String] as? Int32, pids.contains(pid),
                  (w[kCGWindowLayer as String] as? Int) == 0,
                  (w[kCGWindowAlpha as String] as? Double ?? 1) > 0.01,
                  let b = w[kCGWindowBounds as String] as? [String: Any],
                  let width = b["Width"] as? Double, let height = b["Height"] as? Double
            else { return false }
            return width > 200 && height > 150
        }
    }

    private func updateVisibility() {
        let visible = antigravityWindowVisible()
        store.active = visible
        guard visible != shown, dragStart == nil else { return }
        shown = visible
        if visible {
            panel.orderFrontRegardless()
            NSAnimationContext.runAnimationGroup { $0.duration = 0.2; panel.animator().alphaValue = 1 }
            store.refreshIfStale()
        } else {
            NSAnimationContext.runAnimationGroup({ $0.duration = 0.15; panel.animator().alphaValue = 0 },
                                                 completionHandler: { [weak self] in
                guard let self, !self.shown else { return }
                self.panel.orderOut(nil)
                if self.island.expanded { self.setExpanded(false) }
            })
        }
    }

    // MARK: Dragging

    private func dragChanged() {
        let m = NSEvent.mouseLocation
        if dragStart == nil { dragStart = (m, panel.frame.origin) }
        guard let s = dragStart else { return }
        panel.setFrameOrigin(NSPoint(x: s.origin.x + m.x - s.mouse.x, y: s.origin.y + m.y - s.mouse.y))
    }

    private func dragEnded() {
        dragStart = nil
        anchor = NSPoint(x: panel.frame.midX, y: panel.frame.maxY)
        place(size: panel.frame.size)   // clamp onto screen
    }

    // MARK: Layout

    @objc private func screensChanged() {
        place(size: island.expanded ? Self.expandedSize : Self.compactSize)
    }

    private func place(size: NSSize) {
        let screens = NSScreen.screens
        guard let primary = screens.first else { return }
        var a = anchor ?? NSPoint(x: primary.frame.midX, y: primary.visibleFrame.maxY)
        let screen = screens.first { NSPointInRect(NSPoint(x: a.x, y: a.y - 1), $0.frame) } ?? primary
        let vf = screen.visibleFrame
        a.x = min(max(a.x, vf.minX + size.width / 2), vf.maxX - size.width / 2)
        a.y = min(max(a.y, vf.minY + size.height), vf.maxY)
        panel.setFrame(NSRect(x: a.x - size.width / 2, y: a.y - size.height,
                              width: size.width, height: size.height), display: true)
    }

    private func setExpanded(_ expand: Bool) {
        if expand {
            place(size: Self.expandedSize)
            withAnimation(.spring(response: 0.38, dampingFraction: 0.8)) { island.expanded = true }
            store.refresh()
        } else {
            withAnimation(.spring(response: 0.3, dampingFraction: 0.9)) { island.expanded = false }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) { [weak self] in
                guard let self, !self.island.expanded else { return }
                self.place(size: Self.compactSize)
            }
        }
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
