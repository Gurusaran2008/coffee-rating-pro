# Coffee Rating Pro

A Flask and SQLite application for discovering coffees, voting, leaving reviews, and tracking ratings with a live leaderboard.

## Features

- Coffee catalog with search, category filters, sorting, and live voting
- Account registration, sign-in, and personal favorites
- Five-star reviews and comments
- Admin dashboard with coffee management, image uploads, and usage analytics
- Responsive interface with a saved light/dark theme

## Run locally

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The SQLite database is created and seeded automatically in `instance/coffee.db`.

The development admin account defaults to `admin` / `admin123`. Set `BEAN_BALLOT_ADMIN` and `BEAN_BALLOT_ADMIN_PASSWORD` before first launch to choose different credentials. Set `FLASK_SECRET_KEY` to a secure random value before deployment.

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/coffees` | List coffees, ratings, favorites, and vote totals |
| GET | `/api/leaderboard` | Return the top three coffees |
| POST | `/vote/<coffee_id>` | Cast a vote |
| POST | `/api/auth/register` | Create an account |
| POST | `/api/auth/login` | Sign in |
| POST | `/api/auth/logout` | Sign out |
| POST | `/api/coffees/<coffee_id>/favorite` | Toggle a favorite |
| GET/POST | `/api/coffees/<coffee_id>/reviews` | List or save a review |
| GET | `/api/admin/analytics` | Read dashboard analytics (admin only) |
| POST/PUT | `/api/admin/coffees` | Add or update a coffee (admin only) |
| DELETE | `/api/admin/coffees/<coffee_id>` | Delete a coffee (admin only) |

## Project structure

```text
app.py
generate_images.py
requirements.txt
templates/
static/css/
static/js/
static/images/
instance/          # created at runtime; database is not tracked
static/uploads/    # created at runtime; uploaded images are not tracked
```

Bootstrap, Font Awesome, and Google Fonts are loaded from CDNs, so the interface uses an internet connection for those assets.
