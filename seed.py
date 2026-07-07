"""
Populate the database with a handful of demo players and matches so the
ladder isn't empty on first run. Safe to re-run: it skips seeding if any
players already exist.

Usage:
    python seed.py
"""

import random

from app import create_app, db
from app.elo import compute_match_deltas
from app.models import Match, Player, RatingHistory

DEMO_PLAYERS = ["Mayank", "Ashvary", "Mansi", "Riya", "Kabir", "Devansh"]


def apply_result(player, delta, won, match_id):
    player.rating += delta
    player.games_played += 1
    if won:
        player.wins += 1
    else:
        player.losses += 1
    db.session.add(
        RatingHistory(player_id=player.id, match_id=match_id, rating=player.rating, rating_change=delta)
    )


def run():
    app = create_app()
    with app.app_context():
        if Player.query.first():
            print("Database already has players - skipping seed.")
            return

        players = []
        for name in DEMO_PLAYERS:
            p = Player(name=name)
            db.session.add(p)
            db.session.flush()
            db.session.add(RatingHistory(player_id=p.id, rating=p.rating, rating_change=0))
            players.append(p)
        db.session.commit()

        random.seed(42)
        for _ in range(24):
            t1, t2 = random.sample(players, 2)
            s1, s2 = random.choice([(10, 7), (10, 4), (10, 9), (7, 10), (4, 10)])
            match = Match(
                match_type="singles",
                team1_score=s1,
                team2_score=s2,
                team1_player1_id=t1.id,
                team2_player1_id=t2.id,
            )
            db.session.add(match)
            db.session.flush()

            team1_won = s1 > s2
            d1, d2 = compute_match_deltas([t1.rating], [t1.games_played], [t2.rating], [t2.games_played], team1_won)
            apply_result(t1, d1[0], team1_won, match.id)
            apply_result(t2, d2[0], not team1_won, match.id)
            db.session.commit()

        print(f"Seeded {len(players)} players and 24 matches.")


if __name__ == "__main__":
    run()
