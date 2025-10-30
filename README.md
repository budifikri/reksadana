# Mutual Fund App (Flask + SQLite)

This repository is a small Flask app to browse mutual fund data and manage a simple portfolio stored in SQLite. It includes a scraper that fetches mutual fund tables from Infovesta and saves them to `mutualfund_data.json`.

## Contents

- `reksadana.py` - Flask application + scraper
- `models.py` - SQLite model layer for `portfolio` table and helper functions
- `templates/` - Jinja2 templates (`show_data.html`, `portfolio.html`)
- `mutualfund_data.json` - scraped data file (created by the scraper)

## Requirements

- Python 3.8+ (tested with 3.12)
- Virtual environment recommended
- Packages (install via pip):
  - Flask
  - requests
  - beautifulsoup4

## Quick install (PowerShell)

```powershell
# create + activate virtualenv (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# install dependencies
pip install -r requirements.txt
# if there is no requirements.txt, run:
# pip install flask requests beautifulsoup4
```

## Configuration (.env)

You can provide these optional environment variables via a `.env` file at the project root or via your shell environment.

- `SCRAPE_API_TOKEN` - secret token required to call the `/generate_data_lastday` endpoint.
- `DO_SCRAPE` - set to `1` to run the scraper automatically on app start. Default is `0` (recommended during development).

Example `.env`:

```
SCRAPE_API_TOKEN=replace-with-your-secret
DO_SCRAPE=0
```

## Database initialization

`models.init_db()` is called automatically when running `reksadana.py`. If you need to initialize manually:

```powershell
# run a one-time db init
.\.venv\Scripts\python.exe -c "from models import init_db; init_db()"
```

## Run the app (development)

Use the included entrypoint (this will NOT run the scraper, unless `DO_SCRAPE=1`):

```powershell
# start the app
.\.venv\Scripts\python.exe reksadana.py

# or using flask run (recommended for import-mode development)
$env:FLASK_APP = 'reksadana.py'
.\.venv\Scripts\python.exe -m flask run
```

## Endpoints / UI

- `/` - All Funds page, shows the scraped `mutualfund_data.json` dataset. Buttons: "Last Day" and "Yesterday" to trigger scraping for those datasets.
- `/portfolio` - Portfolio page (add/edit/delete portfolio entries). Includes a "Refresh" button to update NABUP and return values for portfolio rows from `mutualfund_data.json` (matched by fund name).

## Server-side routes (API style)

- `GET /scrape/<day>`

  - Triggers a synchronous scrape for `day` = `last` or `yesterday` and redirects back to `/`.
  - Example: `/scrape/last` or `/scrape/yesterday`.

- `GET|POST /generate_data_lastday`

  - Secure API endpoint to trigger scraping for "last day" with the current unix timestamp appended to the request URL.
  - Requires `SCRAPE_API_TOKEN`:
    - Header `Authorization: Bearer <token>`
    - or header `X-API-TOKEN: <token>`
    - or query param `?token=<token>`
  - Returns JSON: `{ status: 'success', scraped: <n>, timestamp: <ms> }` on success.

  Example (PowerShell):
  curl -i -H "X-API-TOKEN: 123" http://127.0.0.1:5000/generate_data_lastday

  ```powershell
  Invoke-RestMethod -Uri http://127.0.0.1:5000/generate_data_lastday -Headers @{ 'X-API-TOKEN' = '<token>' } -Method GET
  ```

- `GET /portfolio/refresh` - Reads `mutualfund_data.json` and updates portfolio rows by matching fund `name` (case-insensitive). Recomputes totals server-side.

- `GET /portfolio/add` - Reads `mutualfund_data.json` and adds portfolio rows for funds is already in model master_data, matching by fund `name` (case-insensitive) and add `total_unit` from model master_data to model portfolio. Sets `date=now`. Recomputes totals server-side.

  - Requires `SCRAPE_API_TOKEN`:
    - Header `Authorization: Bearer <token>`
    - or header `X-API-TOKEN: <token>`
    - or query param `?token=<token>`

  Example (PowerShell):
  curl -i -H "X-API-TOKEN: 123" http://127.0.0.1:5000/portfolio/add

- `POST /add_to_portfolio` - Adds a portfolio entry. Expects JSON:
  ```json
  {
    "name": "Fund Name",
    "nabup": 100.0,
    "oneday": 1.5,
    "onemonth": 2.0,
    "oneyear": 10.0,
    "total_unit": 10.0
  }
  ```

- `GET /sendtelegram` - Returns the total one-day return for each fund for the current date.
  - Returns JSON: `{ "result": "success", "date": "YYYY-MM-DD", "data": [["Fund Name", 123.45, 12.34]], "total": 123.45, "telegram_response": { ... } }`

## Notes on timestamp

`/generate_data_lastday` appends a `?_={unix_ms}` query parameter to the Infovesta URL (milliseconds since epoch); the scraper uses the current time if none is provided.

## Security

- Keep `SCRAPE_API_TOKEN` secret. The `generate_data_lastday` endpoint will return 403 if token mismatches.
- This project is a small dev tool; do not expose the Flask debug server publicly.

## Troubleshooting

- If the footer totals or per-row totals look incorrect, ensure the portfolio rows were refreshed with the latest `mutualfund_data.json` using the "Refresh" button.
- If scraping appears slow, run the scraper via the API and let it complete; network conditions and the remote site response time affect duration.

## Future improvements (ideas)

- Make scraping asynchronous (background job + status endpoint).
- Add fuzzy matching for fund names on refresh so slight name differences can still be matched.
- Add unit/integration tests for model calculations and template rendering.

## Contact / Maintenance

If you want me to extend the API (async scraping, job status, better auth, or tests), tell me which feature to implement next and I will add it.
