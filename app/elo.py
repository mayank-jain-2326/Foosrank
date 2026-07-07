"""
Elo rating engine for Foosrank.

Supports both singles (1v1) and doubles (2v2) foosball matches.
For doubles, a team's effective rating is the average of its two
players' ratings; both players on a team receive the same rating
delta for that match (the standard approach used by most amateur
team-Elo systems, since foosball doesn't track individual
contribution within a match).

K-factor scales down as a player gains experience, mirroring the
approach used by USCF/FIDE chess ratings: newer players' ratings
move faster so they find their "true" rating quickly, while
established players' ratings stay comparatively stable.
"""

STARTING_RATING = 1500.0

# Games played thresholds -> K-factor. Checked in order.
K_FACTOR_BANDS = (
    (30, 40),   # fewer than 30 games played: K = 40 (provisional, moves fast)
    (100, 24),  # 30-99 games played: K = 24
)
K_FACTOR_DEFAULT = 16  # 100+ games played: rating is well established


def k_factor(games_played: int) -> int:
    """Return the K-factor for a player based on games played *before* this match."""
    for threshold, k in K_FACTOR_BANDS:
        if games_played < threshold:
            return k
    return K_FACTOR_DEFAULT


def expected_score(rating_a: float, rating_b: float) -> float:
    """Probability that side A beats side B, per the standard Elo logistic curve."""
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400.0))


def team_rating(player_ratings: list[float]) -> float:
    """A team's effective rating is the mean of its members' ratings."""
    return sum(player_ratings) / len(player_ratings)


def compute_match_deltas(
    team1_ratings: list[float],
    team1_games_played: list[int],
    team2_ratings: list[float],
    team2_games_played: list[int],
    team1_won: bool,
) -> tuple[list[float], list[float]]:
    """
    Compute the rating delta for every player in a match.

    Returns (team1_deltas, team2_deltas), each a list of floats aligned
    positionally with the ratings/games_played lists passed in. Deltas are
    NOT yet rounded or applied - the caller decides how to persist them.
    """
    r1 = team_rating(team1_ratings)
    r2 = team_rating(team2_ratings)

    e1 = expected_score(r1, r2)
    e2 = 1.0 - e1

    s1 = 1.0 if team1_won else 0.0
    s2 = 1.0 - s1

    team1_deltas = [k_factor(g) * (s1 - e1) for g in team1_games_played]
    team2_deltas = [k_factor(g) * (s2 - e2) for g in team2_games_played]

    return team1_deltas, team2_deltas
