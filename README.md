# CrazyTeez

CP317A Group G1 online clothing store. Flask (Python) + Postgres.

## Run it on your computer (Mac)

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Then open http://127.0.0.1:5001

Next time you only need `source .venv/bin/activate` and `python3 app.py`.
On Windows, the activate line is `.venv\Scripts\activate` and you use `python` instead of `python3`.

## Database

Copy `.env.example`, name the copy `.env`, and paste in the real `DATABASE_URL`.
Never commit `.env`. Restart the app after changing `.env`.

Check the connection with: `python3 -c "import db; print(db.status())"`

Until the products table is ready, the customer pages use the sample products in `sample_products.py`.

Use `db.query_all`, `db.query_one` and `db.execute` from `db.py`, and always pass values with `%s`:

```python
db.query_all("SELECT * FROM products WHERE category = %s", ("Hoodies",))
```

## Logging in (ADM-06)

Sample accounts until the users table is in the database:

- Staff: `staff1@crazyteez.ca` / `staff123`
- Customer: `customer@crazyteez.ca` / `customer123`

Admin pages: put `@auth.staff_required` under the `@app.route`, and call
`auth.log_change("what changed")` whenever an admin changes something.

## Customer log in / log out (UI-07)

- Customers and staff share the `/login` page. A wrong email or password shows one general error.
- 5 wrong passwords in a row lock that account for 15 minutes (`users.try_login`).
- You're logged out after 30 minutes without opening a page.
- Staff logins, logouts and every admin change show under **Recent Admin Changes** on `/admin` (ADM-06).

After pulling, update the database once: `flask --app app db upgrade`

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
