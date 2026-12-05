# CrazyTeez

CP317A Group G1 online clothing store. Flask (Python) + Postgres on Supabase, with Stripe in test mode for checkout.

## What you need

- Python 3.10 or newer, and Git
- The `.env` file from our code submission (it has the database and Stripe test keys)

## Run it on your computer

```
git clone https://github.com/heshamibr/CrazyTeez.git
cd CrazyTeez
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Put the `.env` file in the `CrazyTeez` folder, then start the site:

```
python app.py
```

Then open http://127.0.0.1:5001

On a Mac, use `python3` instead of `python`, and `source .venv/bin/activate` instead of `.venv\Scripts\activate`.
Next time you only need the activate line and `python app.py`.

## The .env file

To make your own, copy `.env.example`, name the copy `.env`, and fill in these 5 values. Never commit `.env`. Restart the app after changing it.

| Value | What it is |
|---|---|
| `SUPABASE_URL` | Connection link to the shared Postgres database |
| `SUPABASE_PROJECT_URL` | Supabase project address, used for product photos |
| `SUPABASE_SECRET_KEY` | Supabase key that lets staff upload photos |
| `SECRET_KEY` | Any long random text; signs the login cookie |
| `STRIPE_SECRET_KEY` | Stripe test key (starts with `sk_test_`) |

## Test accounts

- Customer (has past orders): `alex.demo1330@example.com` / `Hoodies4Ever!`
- Staff (admin): `staff1@crazyteez.ca` / `staff123`
- Stripe test card: `4242 4242 4242 4242`, any future expiry date, any 3-digit CVC, any name. Shipping must be a Canadian address. No real money is charged.

## Database

The shared Supabase database is already set up with the products, stock and test accounts.
Every table change is an Alembic migration in `migrations/`. After pulling, or to set up a new, empty database, run: `flask --app app db upgrade`

## Logging in (ADM-06)

Admin pages: put `@auth.staff_required` under the `@app.route`, and call
`auth.log_change("what changed")` whenever an admin changes something.

## Customer log in / log out (UI-07)

- Customers and staff share the `/login` page. A wrong email or password shows one general error.
- 5 wrong passwords in a row lock that account for 15 minutes (`users.try_login`).
- You're logged out after 30 minutes without opening a page.
- Staff logins, logouts and every admin change show under **Recent Admin Changes** on `/admin` (ADM-06).

## Tests

`pip install -r requirements.txt`, then `python -m pytest -v`.
Tests use a throwaway SQLite file, so they never touch the Supabase data.

## Where things go

- `app.py`: routes (which Python function runs for which page)
- `templates/`: HTML pages. Every page starts with `{% extends "base.html" %}`
- `static/`: CSS and images
- `db.py`: the shared database connection
- `products.py`: gets products for the customer pages
- `filters.py` + `templates/filters.html`: UI-06 filters (Taha)

## Branches

Work on your own branch (for example `ui-06-filters`), then merge into `main`.
