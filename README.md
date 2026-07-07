# Foosrank

An Elo-based ranking webapp for office/hostel foosball. Log matches (singles
or doubles), and every player's rating updates automatically using the same
math chess ratings use.

- **Backend:** Flask + SQLAlchemy
- **Database:** SQLite locally, Postgres in production (works with any
  Postgres URL — this repo is set up for [Neon](https://neon.tech)'s free tier)
- **Frontend:** Server-rendered Jinja templates + vanilla JS (no build step),
  Chart.js via CDN for the rating-history graph
- **Tests:** pytest, 15 tests covering the Elo math and the request flows

## How the ranking works

Every player starts at **1500**. After each match:

1. Each side's "team rating" is the average of its players' ratings (a
   singles match is just a team of one).
2. The expected win probability for each side comes from the standard Elo
   logistic curve: `E = 1 / (1 + 10^((R_opponent - R_self) / 400))`.
3. Each player's rating moves by `K × (actual_score - expected_score)`,
   where `actual_score` is 1 for a win and 0 for a loss.
4. **K starts high (40) for a player's first 30 games** so new players find
   their real rating quickly, then drops to 24 and eventually 16 as they
   rack up games — the same provisional-rating idea FIDE/USCF chess ratings
   use.
5. In doubles, both partners on a team receive the identical delta for that
   match (foosball doesn't track who scored what, so there's no fair way to
   split credit within a team).

All of this lives in `app/elo.py`, which has zero dependencies on Flask or
the database — it's pure math, which is why it's the most heavily tested
part of the app (`tests/test_elo.py`).

## Run it locally

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python seed.py                   # optional: adds 6 demo players + 24 matches
python run.py
```

Visit `http://127.0.0.1:5000`. Data is stored in `foosrank.db` (SQLite) by
default — delete that file any time to start fresh.

### Run the tests

```bash
pip install pytest
python -m pytest -v
```

## Deploying it for free (Render + Neon)

Render hosts the app; Neon hosts a real Postgres database that won't get
wiped every time the app restarts (Render's own free-tier disks are
ephemeral, so SQLite doesn't survive a redeploy there — Postgres on Neon
solves that and it's free, no credit card, no expiry).

**1. Create the database (Neon)**
1. Go to [neon.tech](https://neon.tech) → sign up free → **New project**.
2. Once it's created, copy the **connection string** shown on the project
   dashboard (starts with `postgresql://`). Keep it handy.

**2. Deploy the app (Render)**
1. Push this repo to GitHub first (see the main setup walkthrough).
2. Go to [render.com](https://render.com) → sign up free → **New** →
   **Web Service** → connect your GitHub account → pick the `foosrank` repo.
3. Render will detect `render.yaml` in this repo and pre-fill the settings
   (Python, `pip install -r requirements.txt`, `gunicorn run:app`). If it
   doesn't auto-detect, set:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn run:app`
4. Under **Environment**, add a variable `DATABASE_URL` and paste your Neon
   connection string as the value.
5. Click **Create Web Service**. First deploy takes a couple of minutes.

Your app is now live at `https://foosrank-xxxx.onrender.com`.

**Free-tier gotcha:** Render's free web services spin down after 15 minutes
of no traffic, so the first request after a quiet period takes ~30-60
seconds to wake back up. That's normal — it's not broken, it's just cold.

## Project structure

```
foosrank/
  app/
    __init__.py      # app factory
    models.py         # Player, Match, RatingHistory
    elo.py             # rating math (framework-independent)
    routes.py          # all views
    templates/
    static/
  tests/
  seed.py              # demo data generator
  run.py               # dev server entrypoint
  render.yaml           # Render deploy config
  requirements.txt
```
