# GEMINI.md

## Project Overview

This project is a Flask application for tracking mutual fund data. It includes a web scraper to fetch data from Infovesta, a web interface to view the data, and a portfolio management feature. The application uses a SQLite database to store portfolio data and scrapes data into a JSON file.

**Key Technologies:**

*   **Backend:** Flask
*   **Database:** SQLite
*   **Web Scraping:** BeautifulSoup, Requests
*   **Frontend:** Jinja2 templates, HTML

## Building and Running

1.  **Setup Virtual Environment:**
    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    ```

2.  **Install Dependencies:**
    ```powershell
    pip install -r requirements.txt
    ```
    If `requirements.txt` does not exist, install the packages manually:
    ```powershell
    pip install flask requests beautifulsoup4
    ```

3.  **Configure Environment Variables:**
    Create a `.env` file in the project root with the following content:
    ```
    SCRAPE_API_TOKEN=your-secret-token
    DO_SCRAPE=0
    ```
    *   `SCRAPE_API_TOKEN`: A secret token to protect the `/generate_data_lastday` endpoint.
    *   `DO_SCRAPE`: Set to `1` to automatically run the scraper on application start.

4.  **Initialize the Database:**
    The database is initialized automatically when running `reksadana.py`. To initialize it manually:
    ```powershell
    .\.venv\Scripts\python.exe -c "from models import init_db; init_db()"
    ```

5.  **Run the Application:**
    ```powershell
    .\.venv\Scripts\python.exe reksadana.py
    ```
    Or using `flask run`:
    ```powershell
    $env:FLASK_APP = 'reksadana.py'
    .\.venv\Scripts\python.exe -m flask run
    ```

## Development Conventions

*   **Configuration:** Application configuration is managed through a `.env` file.
*   **Database:** The database schema is defined in `models.py` and includes two tables:
    *   `portfolio`: Stores portfolio entries.
    *   `master_data`: Stores master data for mutual funds.
*   **Scraping:** The web scraper is implemented in `reksadana.py` and uses BeautifulSoup to parse HTML. Scraped data is stored in `mutualfund_data.json`.
*   **API:** The application exposes several API endpoints for scraping data and managing the portfolio. The `/generate_data_lastday` endpoint is protected by an API token.
*   **Testing:** The project includes several test files (`test_add_entry.py`, `test_portfolio.py`, `test_post_add.py`), but the `README.md` does not specify how to run them.
