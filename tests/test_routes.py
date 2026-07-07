from app.models import Player


def add_player(client, name):
    return client.post("/players/new", data={"name": name}, follow_redirects=True)


def test_leaderboard_empty_state(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"No players on the board yet" in resp.data


def test_add_player(client, app):
    resp = add_player(client, "Mayank")
    assert resp.status_code == 200
    with app.app_context():
        assert Player.query.filter_by(name="Mayank").first() is not None


def test_cannot_add_duplicate_player(client):
    add_player(client, "Mayank")
    resp = add_player(client, "Mayank")
    assert b"already on the board" in resp.data


def test_log_singles_match_updates_ratings(client, app):
    add_player(client, "Mayank")
    add_player(client, "Ashvary")
    with app.app_context():
        p1 = Player.query.filter_by(name="Mayank").first()
        p2 = Player.query.filter_by(name="Ashvary").first()
        p1_id, p2_id = p1.id, p2.id

    resp = client.post(
        "/matches/new",
        data={
            "match_type": "singles",
            "team1_player1": p1_id,
            "team2_player1": p2_id,
            "team1_score": "10",
            "team2_score": "6",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Match recorded" in resp.data

    with app.app_context():
        winner = Player.query.get(p1_id)
        loser = Player.query.get(p2_id)
        assert winner.rating > 1500
        assert loser.rating < 1500
        assert winner.wins == 1
        assert loser.losses == 1


def test_match_rejects_tied_score(client, app):
    add_player(client, "Mayank")
    add_player(client, "Ashvary")
    with app.app_context():
        p1 = Player.query.filter_by(name="Mayank").first().id
        p2 = Player.query.filter_by(name="Ashvary").first().id

    resp = client.post(
        "/matches/new",
        data={
            "match_type": "singles",
            "team1_player1": p1,
            "team2_player1": p2,
            "team1_score": "5",
            "team2_score": "5",
        },
        follow_redirects=True,
    )
    assert b"no ties" in resp.data


def test_doubles_match(client, app):
    for name in ["A", "B", "C", "D"]:
        add_player(client, name)
    with app.app_context():
        ids = {p.name: p.id for p in Player.query.all()}

    resp = client.post(
        "/matches/new",
        data={
            "match_type": "doubles",
            "team1_player1": ids["A"],
            "team1_player2": ids["B"],
            "team2_player1": ids["C"],
            "team2_player2": ids["D"],
            "team1_score": "10",
            "team2_score": "3",
        },
        follow_redirects=True,
    )
    assert b"Match recorded" in resp.data
    with app.app_context():
        a = Player.query.get(ids["A"])
        b = Player.query.get(ids["B"])
        assert a.rating == b.rating  # partners get identical deltas
