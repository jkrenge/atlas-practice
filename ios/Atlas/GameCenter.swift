import BoringKit
import GameKit
import SwiftUI
import UIKit

/// Beat the clock scores on Game Center: one leaderboard per map, highest score wins.
/// Players who aren't signed in to Game Center see nothing of it; their scores stay on the device as before.
@MainActor
@Observable
final class GameCenter: NSObject, GKGameCenterControllerDelegate {
    static let shared = GameCenter()
    private(set) var isSignedIn = false

    /// The leaderboard for a map's Beat the clock, as created in App Store Connect (`challenge.us_states`).
    nonisolated static func leaderboardID(map: String) -> String {
        "challenge." + map.replacingOccurrences(of: "-", with: "_")
    }

    /// Signs in quietly: Game Center shows its own banner for a signed-in player. Someone who isn't
    /// signed in isn't asked, because a sign-in sheet at launch would get in the way of practice.
    func start() {
        GKLocalPlayer.local.authenticateHandler = { _, _ in
            Task { @MainActor in GameCenter.shared.isSignedIn = GKLocalPlayer.local.isAuthenticated }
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
