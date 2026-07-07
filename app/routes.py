from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from app import db
from app.elo import compute_match_deltas
from app.models import Match, Player, RatingHistory

main = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _last_rating_change(player_id: int) -> float | None:
    row = (
        RatingHistory.query.filter_by(player_id=player_id)
        .order_by(RatingHistory.created_at.desc())
        .first()
    )
    return row.rating_change if row else None


def _all_players_sorted():
    return Player.query.order_by(Player.rating.desc()).all()


# ---------------------------------------------------------------------------
# Leaderboard
# ---------------------------------------------------------------------------

@main.route("/")
def leaderboard():
    players = _all_players_sorted()
    rows = []
    for rank, player in enumerate(players, start=1):
        rows.append(
            {
                "rank": rank,
                "player": player,
                "trend": _last_rating_change(player.id),
            }
        )
    return render_template("index.html", rows=rows)


@main.route("/api/leaderboard")
def api_leaderboard():
    players = _all_players_sorted()
    return jsonify(
        [
            {
                "rank": i + 1,
                "name": p.name,
                "rating": p.rating_rounded,
                "games_played": p.games_played,
                "wins": p.wins,
                "losses": p.losses,
                "win_pct": p.win_pct,
            }
            for i, p in enumerate(players)
        ]
    )


# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------

@main.route("/players/new", methods=["GET", "POST"])
def new_player():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Enter a name.", "error")
        elif Player.query.filter_by(name=name).first():
            flash(f'"{name}" is already on the board.', "error")
        else:
            player = Player(name=name)
            db.session.add(player)
            db.session.commit()
            # Seed a rating-history point of origin so the profile chart
            # has a starting dot even before the player's first match.
            db.session.add(RatingHistory(player_id=player.id, rating=player.rating, rating_change=0))
            db.session.commit()
            flash(f'Added "{name}" at 1500.', "success")
            return redirect(url_for("main.leaderboard"))
    return render_template("add_player.html")


@main.route("/players/<int:player_id>")
def player_detail(player_id):
    player = Player.query.get_or_404(player_id)

    history = (
        RatingHistory.query.filter_by(player_id=player_id)
        .order_by(RatingHistory.created_at.asc())
        .all()
    )
    chart_points = [
        {"t": h.created_at.isoformat(), "rating": round(h.rating, 1)} for h in history
    ]

    rank = _all_players_sorted().index(player) + 1

    matches = (
        Match.query.filter(
            db.or_(
                Match.team1_player1_id == player_id,
                Match.team1_player2_id == player_id,
                Match.team2_player1_id == player_id,
                Match.team2_player2_id == player_id,
            )
        )
        .order_by(Match.played_at.desc())
        .limit(20)
        .all()
    )

    return render_template(
        "player_detail.html",
        player=player,
        rank=rank,
        chart_points=chart_points,
        matches=matches,
    )


# ---------------------------------------------------------------------------
# Matches
# ---------------------------------------------------------------------------

@main.route("/matches")
def matches():
    all_matches = Match.query.order_by(Match.played_at.desc()).limit(100).all()
    return render_template("matches.html", matches=all_matches)


@main.route("/matches/new", methods=["GET", "POST"])
def new_match():
    players = _all_players_sorted()

    if request.method == "POST":
        match_type = request.form.get("match_type", "singles")

        def pid(field):
            raw = request.form.get(field, "")
            return int(raw) if raw else None

        t1p1 = pid("team1_player1")
        t1p2 = pid("team1_player2") if match_type == "doubles" else None
        t2p1 = pid("team2_player1")
        t2p2 = pid("team2_player2") if match_type == "doubles" else None

        try:
            team1_score = int(request.form.get("team1_score", ""))
            team2_score = int(request.form.get("team2_score", ""))
        except ValueError:
            flash("Scores must be whole numbers.", "error")
            return render_template("add_match.html", players=players)

        ids = [t1p1, t1p2, t2p1, t2p2]
        required_ids = [t1p1, t2p1] if match_type == "singles" else ids
        errors = []

        if any(i is None for i in required_ids):
            errors.append("Pick every player slot for this match type.")
        elif len(set(i for i in ids if i is not None)) != len([i for i in ids if i is not None]):
            errors.append("The same player can't appear twice in one match.")

        if team1_score < 0 or team2_score < 0:
            errors.append("Scores can't be negative.")
        elif team1_score == team2_score:
            errors.append("Foosball has no ties - scores must differ.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("add_match.html", players=players)

        team1_ids = [i for i in (t1p1, t1p2) if i is not None]
        team2_ids = [i for i in (t2p1, t2p2) if i is not None]

        team1_players = [db.session.get(Player, i) for i in team1_ids]
        team2_players = [db.session.get(Player, i) for i in team2_ids]

        match = Match(
            match_type=match_type,
            team1_score=team1_score,
            team2_score=team2_score,
            team1_player1_id=t1p1,
            team1_player2_id=t1p2,
            team2_player1_id=t2p1,
            team2_player2_id=t2p2,
        )
        db.session.add(match)
        db.session.flush()  # get match.id without committing yet

        team1_won = team1_score > team2_score
        team1_deltas, team2_deltas = compute_match_deltas(
            team1_ratings=[p.rating for p in team1_players],
            team1_games_played=[p.games_played for p in team1_players],
            team2_ratings=[p.rating for p in team2_players],
            team2_games_played=[p.games_played for p in team2_players],
            team1_won=team1_won,
        )

        for player, delta in zip(team1_players, team1_deltas):
            _apply_result(player, delta, won=team1_won, match_id=match.id)
        for player, delta in zip(team2_players, team2_deltas):
            _apply_result(player, delta, won=not team1_won, match_id=match.id)

        db.session.commit()
        flash("Match recorded and ratings updated.", "success")
        return redirect(url_for("main.leaderboard"))

    return render_template("add_match.html", players=players)


def _apply_result(player: Player, delta: float, won: bool, match_id: int) -> None:
    player.rating += delta
    player.games_played += 1
    if won:
        player.wins += 1
    else:
        player.losses += 1
    db.session.add(
        RatingHistory(
            player_id=player.id,
            match_id=match_id,
            rating=player.rating,
            rating_change=delta,
        )
    )
