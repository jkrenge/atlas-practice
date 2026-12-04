import BoringKit
import GameKit
import SwiftUI
import UIKit

/// Game Center achievements, as created in App Store Connect (`achievement.first_steps`).
/// Worked out from saved progress and the round just finished, so the app stores nothing extra for them.
enum Achievement: String, CaseIterable {
    case firstSteps = "first_steps", flawless, onARoll = "on_a_roll", comeback, regular, cartographer,
         globetrotter, coastToCoast = "coast_to_coast", everyAngle = "every_angle", allFifty = "all_50",
         againstTheClock = "against_the_clock", bullseye, tenThousandClub = "10000_club", clockwork
    var id: String { "achievement." + rawValue }

    /// Earned from what the device has saved, so play from before an update counts too.
    @MainActor static func earned(from progress: ProgressStore) -> Set<Self> {
        let sessions = progress.records.values.reduce(0) { $0 + $1.sessions }
        let played = { (map: String) in progress.summary(for: map).sessions > 0 }
        let best = progress.records.values.compactMap(\.highScore).max()
        var earned: Set<Self> = []
        if sessions >= 1 { earned.insert(.firstSteps) }
        if sessions >= 25 { earned.insert(.regular) }
        if sessions >= 100 { earned.insert(.cartographer) }
        if MapLibrary.starterIDs.allSatisfy(played) { earned.insert(.globetrotter) }
        if AtlasCity.all.allSatisfy({ city in city.maps.contains { played($0.key) } }) { earned.insert(.coastToCoast) }
        if PracticeMode.allCases.allSatisfy({ progress.summary(for: "us-states", mode: $0).sessions > 0 }) { earned.insert(.everyAngle) }
        if let best {
            earned.insert(.againstTheClock)
            if best >= 10_000 { earned.insert(.tenThousandClub) }
            if best >= 13_000 { earned.insert(.clockwork) }
        }
        return earned
    }

    /// Earned within one finished round.
    static func earned(by session: PracticeSession, map: String) -> Set<Self> {
        guard session.isComplete else { return [] }
        let perfect = session.firstAttemptCorrect == session.primaryCount
        let reviews = session.questions.count - session.primaryCount
        var earned: Set<Self> = []
        if perfect && session.primaryCount >= 6 { earned.insert(.flawless) }
        if session.bestStreak >= 10 { earned.insert(.onARoll) }
        if session.missed.count >= 3 && reviews == session.missed.count && session.reviewedCorrect == reviews { earned.insert(.comeback) }
        if map == "us-states" && [.find, .name].contains(session.mode) && session.primaryCount == 50 && perfect { earned.insert(.allFifty) }
        if session.mode == .challenge && session.bestPoints >= 950 { earned.insert(.bullseye) }
        return earned
    }
}

/// Beat the clock scores and achievements on Game Center: one leaderboard per map, highest score wins.
/// Players who aren't signed in to Game Center see nothing of it; their scores stay on the device as before.
@MainActor
@Observable
final class GameCenter: NSObject, GKGameCenterControllerDelegate {
    static let shared = GameCenter()
    private(set) var isSignedIn = false
    /// Achievements already complete on Game Center, loaded at sign-in so each banner shows once.
    private var completed: Set<String> = []

    /// The leaderboard for a map's Beat the clock, as created in App Store Connect (`challenge.us_states`).
    nonisolated static func leaderboardID(map: String) -> String {
        "challenge." + map.replacingOccurrences(of: "-", with: "_")
    }

    /// Signs in quietly: Game Center shows its own banner for a signed-in player. Someone who isn't
    /// signed in isn't asked, because a sign-in sheet at launch would get in the way of practice.
    func start() {
        GKLocalPlayer.local.authenticateHandler = { _, _ in
            Task { @MainActor in
                let signedIn = GKLocalPlayer.local.isAuthenticated
                if signedIn, let done = try? await GKAchievement.loadAchievements() {
                    GameCenter.shared.completed = Set(done.filter(\.isCompleted).map(\.identifier))
                }
                GameCenter.shared.isSignedIn = signedIn
            }
        }
    }

    func report(_ achievements: Set<Achievement>) {
        let new = achievements.map(\.id).filter { !completed.contains($0) }
        guard isSignedIn, !new.isEmpty else { return }
        completed.formUnion(new)
        Task {
            do {
                try await GKAchievement.report(new.map { id in
                    let achievement = GKAchievement(identifier: id)
                    achievement.percentComplete = 100
                    achievement.showsCompletionBanner = true
                    return achievement
                })
            } catch {
                completed.subtract(new)
                Aptabase.shared.trackError(error)
            }
        }
    }

    func submit(_ score: Int, map: String) {
        guard isSignedIn, score > 0 else { return }
        Task {
            do {
                try await GKLeaderboard.submitScore(score, context: 0, player: GKLocalPlayer.local,
                                                    leaderboardIDs: [Self.leaderboardID(map: map)])
            } catch {
                Aptabase.shared.trackError(error)
            }
        }
    }

    func showLeaderboard(map: String) {
        let controller = GKGameCenterViewController(leaderboardID: Self.leaderboardID(map: map),
                                                    playerScope: .global, timeScope: .allTime)
        controller.gameCenterDelegate = self
        let root = UIApplication.shared.connectedScenes.compactMap { ($0 as? UIWindowScene)?.keyWindow }.first?.rootViewController
        var top = root
        while let presented = top?.presentedViewController { top = presented }
        top?.present(controller, animated: true)
    }

    nonisolated func gameCenterViewControllerDidFinish(_ controller: GKGameCenterViewController) {
        MainActor.assumeIsolated { controller.dismiss(animated: true) }
    }
}

/// Opens this map's Beat the clock leaderboard; shown only to players signed in to Game Center.
struct LeaderboardButton: View {
    let map: String
    var body: some View {
        if GameCenter.shared.isSignedIn {
            Button { GameCenter.shared.showLeaderboard(map: map) } label: {
                Label("Leaderboard", systemImage: "trophy").frame(maxWidth: .infinity)
            }
            .buttonStyle(SecondaryButtonStyle())
            .accessibilityIdentifier("leaderboard")
        }
    }
}
