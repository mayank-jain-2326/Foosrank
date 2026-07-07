from app.elo import compute_match_deltas, expected_score, k_factor, team_rating


def test_expected_score_equal_ratings_is_half():
    assert expected_score(1500, 1500) == 0.5


def test_expected_score_favors_higher_rating():
    assert expected_score(1600, 1400) > 0.5
    assert expected_score(1400, 1600) < 0.5


def test_expected_scores_sum_to_one():
    e1 = expected_score(1550, 1480)
    e2 = expected_score(1480, 1550)
    assert round(e1 + e2, 9) == 1.0


def test_k_factor_bands():
    assert k_factor(0) == 40
    assert k_factor(29) == 40
    assert k_factor(30) == 24
    assert k_factor(99) == 24
    assert k_factor(100) == 16
    assert k_factor(500) == 16


def test_team_rating_is_mean():
    assert team_rating([1500, 1600]) == 1550
    assert team_rating([1500]) == 1500


def test_upset_win_gains_more_than_expected_win():
    # Lower-rated team1 beats higher-rated team2: should gain a lot.
    upset_deltas, _ = compute_match_deltas([1400], [10], [1600], [10], team1_won=True)
    # Higher-rated team1 beats lower-rated team2: should gain little.
    expected_deltas, _ = compute_match_deltas([1600], [10], [1400], [10], team1_won=True)
    assert upset_deltas[0] > expected_deltas[0]


def test_winner_gains_loser_loses_zero_sum_within_a_team():
    d1, d2 = compute_match_deltas([1500], [10], [1500], [10], team1_won=True)
    assert d1[0] > 0
    assert d2[0] < 0
    assert round(d1[0] + d2[0], 9) == 0.0


def test_doubles_team_deltas_are_equal_for_both_partners():
    d1, d2 = compute_match_deltas(
        team1_ratings=[1500, 1550],
        team1_games_played=[10, 10],
        team2_ratings=[1480, 1600],
        team2_games_played=[10, 10],
        team1_won=True,
    )
    assert d1[0] == d1[1]
    assert d2[0] == d2[1]


def test_provisional_player_moves_faster_than_veteran():
    # Same matchup, but team1's player is new (0 games) vs experienced (200 games).
    new_player_delta, _ = compute_match_deltas([1500], [0], [1500], [200], team1_won=True)
    veteran_delta, _ = compute_match_deltas([1500], [200], [1500], [200], team1_won=True)
    assert new_player_delta[0] > veteran_delta[0]
