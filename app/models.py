from datetime import datetime, timezone

from app import db
from app.elo import STARTING_RATING


def utcnow():
    return datetime.now(timezone.utc)


class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    rating = db.Column(db.Float, nullable=False, default=STARTING_RATING)
    games_played = db.Column(db.Integer, nullable=False, default=0)
    wins = db.Column(db.Integer, nullable=False, default=0)
    losses = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=utcnow)

    @property
    def win_pct(self) -> float:
        if self.games_played == 0:
            return 0.0
        return round(100 * self.wins / self.games_played, 1)

    @property
    def rating_rounded(self) -> int:
        return round(self.rating)

    def __repr__(self):
        return f"<Player {self.name} ({self.rating_rounded})>"


class Match(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    match_type = db.Column(db.String(10), nullable=False)  # "singles" | "doubles"
    played_at = db.Column(db.DateTime, default=utcnow)
    team1_score = db.Column(db.Integer, nullable=False)
    team2_score = db.Column(db.Integer, nullable=False)

    team1_player1_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    team1_player2_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=True)
    team2_player1_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    team2_player2_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=True)

    team1_player1 = db.relationship("Player", foreign_keys=[team1_player1_id])
    team1_player2 = db.relationship("Player", foreign_keys=[team1_player2_id])
    team2_player1 = db.relationship("Player", foreign_keys=[team2_player1_id])
    team2_player2 = db.relationship("Player", foreign_keys=[team2_player2_id])

    @property
    def winning_team(self) -> int:
        return 1 if self.team1_score > self.team2_score else 2

    @property
    def team1_players(self):
        return [p for p in (self.team1_player1, self.team1_player2) if p is not None]

    @property
    def team2_players(self):
        return [p for p in (self.team2_player1, self.team2_player2) if p is not None]


class RatingHistory(db.Model):
    """One row per player per match, so we can chart rating over time."""

    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    match_id = db.Column(db.Integer, db.ForeignKey("match.id"), nullable=True)
    rating = db.Column(db.Float, nullable=False)
    rating_change = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=utcnow)

    player = db.relationship("Player")
