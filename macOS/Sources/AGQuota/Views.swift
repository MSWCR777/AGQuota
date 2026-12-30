import SwiftUI

final class IslandState: ObservableObject {
    @Published var expanded = false
    var onToggle: ((Bool) -> Void)?
    var onDragChanged: (() -> Void)?
    var onDragEnded: (() -> Void)?
    func toggle() { onToggle?(!expanded) }
}

// MARK: - Helpers

enum Fmt {
    static func pct(_ v: Double) -> String { "\(Int((v * 100).rounded()))%" }

    static func reset(_ date: Date?, now: Date) -> String {
        guard let d = date else { return "尚未开始计时" }
        let s = Int(d.timeIntervalSince(now))
        if s <= 0 { return "即将恢复" }
        let days = s / 86400, h = (s % 86400) / 3600, m = (s % 3600) / 60, sec = s % 60
        if days > 0 { return "\(days)天 \(h)小时后恢复" }
        if h > 0 { return "\(h)小时 \(m)分 \(sec)秒后恢复" }
        return "\(m)分 \(sec)秒后恢复"
    }

    static func time(_ d: Date?) -> String {
        guard let d else { return "--" }
        let f = DateFormatter()
        f.locale = Locale(identifier: "zh_CN")
        f.dateFormat = "ah:mm"
        return f.string(from: d)
    }
}

// MARK: - Theme  (Aurora: 深海军蓝 + 蓝紫粉渐变)

enum Theme {
    static let bg = Color(red: 0.05, green: 0.06, blue: 0.12)
    static let blue = Color(red: 0.31, green: 0.55, blue: 1.00)
    static let violet = Color(red: 0.63, green: 0.42, blue: 1.00)
    static let pink = Color(red: 1.00, green: 0.45, blue: 0.72)
    static let text2 = Color.white.opacity(0.55)

    static var aurora: [Color] { [blue, violet, pink] }

    static func bar(_ v: Double) -> [Color] {
        if v > 0.3 { return [blue, violet, pink] }
        if v > 0.1 { return [Color(red: 1.0, green: 0.62, blue: 0.25), Color(red: 1.0, green: 0.80, blue: 0.35)] }
        return [Color(red: 0.95, green: 0.25, blue: 0.35), Color(red: 1.0, green: 0.50, blue: 0.45)]
    }

    static var stroke: LinearGradient {
        LinearGradient(colors: [blue.opacity(0.7), violet.opacity(0.35), pink.opacity(0.6)],
                       startPoint: .topLeading, endPoint: .bottomTrailing)
    }
}

// MARK: - Progress bar

struct QuotaBar: View {
    var value: Double
    var height: CGFloat = 8
    var glow = true

    var body: some View {
        GeometryReader { geo in
            let w = max(height, geo.size.width * CGFloat(max(0, min(1, value))))
            let colors = Theme.bar(value)
            ZStack(alignment: .leading) {
                Capsule().fill(Color.white.opacity(0.08))
                Capsule()
                    .fill(LinearGradient(colors: colors, startPoint: .leading, endPoint: .trailing))
                    .frame(width: value <= 0 ? 0 : w)
                    .shadow(color: glow ? (colors.last ?? .clear).opacity(0.6) : .clear, radius: 6)
                    .animation(.easeInOut(duration: 0.6), value: value)
            }
        }
        .frame(height: height)
    }
}

struct Logo: View {
    var size: CGFloat
    var body: some View {
        Text("A")
            .font(.system(size: size, weight: .black, design: .rounded))
            .foregroundStyle(LinearGradient(colors: Theme.aurora, startPoint: .topLeading, endPoint: .bottomTrailing))
    }
}

// MARK: - Compact pill

struct CompactView: View {
    @ObservedObject var store: QuotaStore
    @ObservedObject var island: IslandState
    @State private var dragging = false

    var body: some View {
        HStack(spacing: 12) {
            Logo(size: 17)
                .overlay(alignment: .bottomTrailing) {
                    if store.refreshing {
                        Circle().fill(Theme.pink).frame(width: 5, height: 5).offset(x: 3, y: 1)
                    }
                }
            MiniStat(label: "5H", value: store.current?.fiveHour?.remaining)
            Rectangle().fill(Color.white.opacity(0.1)).frame(width: 1, height: 18)
            MiniStat(label: "7D", value: store.current?.weekly?.remaining)
        }
        .padding(.horizontal, 14)
        .frame(height: 40)
        .background(
            RoundedRectangle(cornerRadius: 14, style: .continuous)
                .fill(Theme.bg.opacity(0.96))
                .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous).stroke(Theme.stroke, lineWidth: 1))
        )
        .contentShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
        .gesture(
            DragGesture(minimumDistance: 0)
                .onChanged { v in
                    if dragging || hypot(v.translation.width, v.translation.height) > 3 {
                        dragging = true
                        island.onDragChanged?()
                    }
                }
                .onEnded { _ in
                    if dragging { island.onDragEnded?() } else { island.toggle() }
                    dragging = false
                }
        )
        .help("点击展开 · 拖动移动位置")
    }
}

struct MiniStat: View {
    var label: String
    var value: Double?
    var body: some View {
        VStack(spacing: 5) {
            HStack(alignment: .firstTextBaseline) {
                Text(label).font(.system(size: 9, weight: .bold, design: .monospaced)).foregroundColor(Theme.text2)
                Spacer(minLength: 4)
                Text(value.map(Fmt.pct) ?? "--")
                    .font(.system(size: 13, weight: .bold, design: .rounded))
                    .foregroundColor(.white)
            }
            QuotaBar(value: value ?? 0, height: 4, glow: false)
        }
        .frame(width: 92)
    }
}

// MARK: - Expanded panel

struct ExpandedView: View {
    @ObservedObject var store: QuotaStore
    @ObservedObject var island: IslandState

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            header
            if store.groups.count > 1 { groupPicker }
            TimelineView(.periodic(from: .now, by: 1)) { ctx in
                VStack(spacing: 10) {
                    QuotaCard(title: "5 小时", bucket: store.current?.fiveHour, now: ctx.date)
                    QuotaCard(title: "7 天", bucket: store.current?.weekly, now: ctx.date)
                }
            }
            modelsRow
            footer
        }
        .padding(18)
        .frame(width: 360)
        .fixedSize(horizontal: false, vertical: true)
        .background(PanelBackground())
        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(Theme.stroke, lineWidth: 1))
    }

    private var header: some View {
        HStack(alignment: .center) {
            Logo(size: 22)
            VStack(alignment: .leading, spacing: 2) {
                Text("Antigravity Quota").font(.system(size: 15, weight: .bold)).foregroundColor(.white)
                Text("每 \(Int(QuotaStore.refreshInterval)) 秒自动刷新 · 拖动标题栏移动")
                    .font(.system(size: 10)).foregroundColor(Theme.text2)
            }
            Spacer()
            IconButton(system: "arrow.clockwise", spinning: store.refreshing) { store.refresh() }
            IconButton(system: "chevron.up") { island.toggle() }
        }
        .contentShape(Rectangle())
        .gesture(
            DragGesture(minimumDistance: 3)
                .onChanged { _ in island.onDragChanged?() }
                .onEnded { _ in island.onDragEnded?() }
        )
    }

    private var groupPicker: some View {
        HStack(spacing: 4) {
            ForEach(Array(store.groups.enumerated()), id: \.offset) { i, g in
                let on = i == store.selected
                Text(g.shortName)
                    .font(.system(size: 11, weight: .semibold))
                    .foregroundColor(on ? .white : .white.opacity(0.6))
                    .padding(.vertical, 6)
                    .frame(maxWidth: .infinity)
                    .background(
                        Group {
                            if on {
                                RoundedRectangle(cornerRadius: 8, style: .continuous)
                                    .fill(LinearGradient(colors: [Theme.blue, Theme.violet], startPoint: .leading, endPoint: .trailing))
                            }
                        }
                    )
                    .contentShape(Rectangle())
                    .onTapGesture { withAnimation(.easeInOut(duration: 0.2)) { store.selected = i } }
            }
        }
        .padding(3)
        .background(RoundedRectangle(cornerRadius: 10, style: .continuous).fill(Color.white.opacity(0.06)))
    }

    private var modelsRow: some View {
        HStack(alignment: .top, spacing: 6) {
            Image(systemName: "cpu").font(.system(size: 10)).foregroundColor(Theme.violet)
            Text(store.current?.models.isEmpty == false ? store.current!.models : "--")
                .font(.system(size: 10))
                .foregroundColor(Theme.text2)
                .lineLimit(2)
                .fixedSize(horizontal: false, vertical: true)
        }
    }

    private var footer: some View {
        HStack(spacing: 6) {
            let (color, text) = statusInfo
            Circle().fill(color).frame(width: 6, height: 6).shadow(color: color, radius: 3)
            Text(text).font(.system(size: 10)).foregroundColor(Theme.text2).lineLimit(1)
            Spacer()
            Button("退出") { NSApp.terminate(nil) }
                .buttonStyle(.plain)
                .font(.system(size: 11))
                .foregroundColor(.white.opacity(0.6))
        }
    }

    private var statusInfo: (Color, String) {
        let upd = "更新于 \(Fmt.time(store.lastUpdated))"
        switch store.state {
        case .loading: return (.gray, "正在连接…")
        case .live: return (Theme.blue, "实时连接 · \(upd)")
        case .demo(let m): return (.orange, m)
        case .error(let m): return (.red, m)
        }
    }
}

struct QuotaCard: View {
    var title: String
    var bucket: QuotaBucket?
    var now: Date

    var body: some View {
        let remain = bucket?.remaining ?? 0
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .lastTextBaseline, spacing: 4) {
                VStack(alignment: .leading, spacing: 3) {
                    Text(title).font(.system(size: 13, weight: .semibold)).foregroundColor(.white.opacity(0.9))
                    Text(bucket == nil ? "暂无数据" : Fmt.reset(bucket?.resetAt, now: now))
                        .font(.system(size: 10)).foregroundColor(Theme.text2)
                }
                Spacer()
                Text(bucket.map { Fmt.pct($0.remaining) } ?? "--")
                    .font(.system(size: 30, weight: .heavy, design: .rounded))
                    .foregroundColor(.white)
                Text("剩余").font(.system(size: 10)).foregroundColor(Theme.text2)
            }
            QuotaBar(value: remain, height: 8)
            HStack {
                Text("已用 \(bucket.map { Fmt.pct(1 - $0.remaining) } ?? "--")")
                Spacer()
                Text("总量 100%")
            }
            .font(.system(size: 10))
            .foregroundColor(Theme.text2)
        }
        .padding(14)
        .background(
            RoundedRectangle(cornerRadius: 14, style: .continuous)
                .fill(Color.white.opacity(0.045))
                .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous).stroke(Color.white.opacity(0.06), lineWidth: 1))
        )
    }
}

struct IconButton: View {
    var system: String
    var spinning = false
    var action: () -> Void
    @State private var angle: Double = 0

    var body: some View {
        Button(action: action) {
            Image(systemName: system)
                .font(.system(size: 12, weight: .semibold))
                .foregroundColor(.white.opacity(0.85))
                .rotationEffect(.degrees(angle))
                .frame(width: 28, height: 28)
                .background(RoundedRectangle(cornerRadius: 8, style: .continuous).fill(Color.white.opacity(0.08)))
        }
        .buttonStyle(.plain)
        .padding(.leading, 4)
        .onChange(of: spinning) { s in
            if s {
                withAnimation(.linear(duration: 0.9).repeatForever(autoreverses: false)) { angle = 360 }
            } else {
                withAnimation(.default) { angle = 0 }
            }
        }
    }
}

struct PanelBackground: View {
    var body: some View {
        ZStack {
            Theme.bg
            Circle().fill(Theme.blue.opacity(0.35)).frame(width: 260).blur(radius: 70)
                .offset(x: -130, y: -200)
            Circle().fill(Theme.pink.opacity(0.22)).frame(width: 240).blur(radius: 80)
                .offset(x: 150, y: 220)
            Circle().fill(Theme.violet.opacity(0.18)).frame(width: 200).blur(radius: 70)
                .offset(x: 120, y: -60)
        }
    }
}

// MARK: - Root

struct IslandRootView: View {
    @ObservedObject var store: QuotaStore
    @ObservedObject var island: IslandState

    var body: some View {
        ZStack(alignment: .top) {
            if island.expanded {
                ExpandedView(store: store, island: island)
                    .transition(.scale(scale: 0.5, anchor: .top).combined(with: .opacity))
            } else {
                CompactView(store: store, island: island)
                    .transition(.opacity)
            }
        }
        .shadow(color: .black.opacity(0.5), radius: 14, y: 6)
        .padding(.top, 4)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
    }
}
