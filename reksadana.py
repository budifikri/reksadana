import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime, timedelta, time as dt_time
from flask import Flask, render_template, jsonify, request, redirect, url_for
from models import init_db, add_portfolio, get_all_portfolios, update_portfolio, delete_portfolio, update_portfolio_values, add_master_data, get_all_master_data, update_master_data, delete_master_data, get_total_oneday_return_by_fund
import os
import time


# lightweight .env loader (only if python-dotenv isn't available)
def _load_dotenv(path='.env'):
    try:
        if not os.path.exists(path):
            return
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' not in line:
                    continue
                key, val = line.split('=', 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val
    except Exception:
        pass


# load .env at startup so SCRAPE_API_TOKEN can be set there
_load_dotenv()

app = Flask(__name__)


@app.template_filter('idr')
def format_idr(value):
    """Format number as Indonesian Rupiah, e.g. Rp 1.000,00"""
    try:
        v = float(value)
    except Exception:
        return value
    # Use Python formatting then swap separators: thousands -> dot, decimal -> comma
    s = "{:,.2f}".format(v)  # e.g. 1,234.56
    # swap: temporary placeholder
    s = s.replace(',', 'X').replace('.', ',').replace('X', '.')
    return f"Rp {s}"

def scrape_mutual_fund_data(day='last', timestamp=None):
    # URL of the mutual fund data
    # choose url based on requested day
    # PT/2 -> last day, PT/1 -> yesterday
    if str(day).lower() in ('yesterday', '1'):
        base = "https://www.infovesta.com/index/mutualfund/PT/1"
    else:
        base = "https://www.infovesta.com/index/mutualfund/PT/2"

    # append unix timestamp parameter (milliseconds) if provided, else use current time
    try:
        if timestamp is None:
            # milliseconds
            ts = int(time.time() * 1000)
        else:
            ts = int(timestamp)
    except Exception:
        ts = int(time.time() * 1000)

    url = f"{base}?_={ts}"
    
    # Headers to mimic a browser request
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }

    try:
        # Make the request with headers
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raise an exception for bad status codes
        
        # Parse the HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find the table with mutual fund data
        table = soup.find('table', {'id': 'gridPT'})
        
        if table is None:
            print("Could not find the mutual fund table")
            print("\nPage content for debugging:")
            print(response.text[:1000])
            return None
        
        # Get table headers
        headers = []
        for th in table.find('thead').find_all('th'):
            header = th.get('data-field', th.text.strip())
            if header and header != "no":  # Skip the number column
                headers.append(header)
        
        # Get table rows
        mutual_funds = []
        for tr in table.find('tbody').find_all('tr'):
            cells = tr.find_all('td')[1:]  # Skip the number column
            if len(cells) >= len(headers):
                fund_data = {}
                for header, cell in zip(headers, cells):
                    fund_data[header] = cell.text.strip()
                mutual_funds.append(fund_data)
        
        # Prepare the final data structure
        output_data = {
            "scrape_date": datetime.now().isoformat(),
            "source_url": url,
            "mutual_funds": mutual_funds
        }
        
        # Save to file
        with open('mutualfund_data.json', 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=4, ensure_ascii=False)
            
        print(f"Successfully scraped {len(mutual_funds)} mutual funds")
        print("Data saved to mutualfund_data.json")
        return output_data
        
    except requests.exceptions.RequestException as e:
        print(f"Error making the request: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        print(f"Error details: {str(e)}")
    
    return None

def load_mutual_fund_data():
    try:
        with open('mutualfund_data.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            mutual_funds = data.get('mutual_funds', [])
            scrape_date = data.get('scrape_date')
            source_url = data.get('source_url', '')
            # determine active day from saved source_url
            if '/PT/1' in source_url:
                active_day = 'yesterday'
            else:
                active_day = 'last'
            return mutual_funds, scrape_date, active_day
    except FileNotFoundError:
        return [], None, 'last'

@app.route('/')
def index():
    mutual_funds, last_update, active_day = load_mutual_fund_data()
    return render_template('show_data.html',
                          mutual_funds=mutual_funds,
                          last_update=last_update,
                          active_tab='all',
                          active_day=active_day)

@app.route('/portfolio')
def portfolio():
    mutual_funds, last_update, active_day = load_mutual_fund_data()
    portfolios = get_all_portfolios()

    # Filter by date: default to today, or show all if clear
    print(f"DEBUG: request.args: {dict(request.args)}")
    if request.args.get('clear'):
        print("DEBUG: Clear filter, showing all")
        pass  # show all
    else:
        date_param = request.args.get('date', datetime.now().date().isoformat())
        print(f"DEBUG: date_param: {date_param}")
        try:
            local_date = datetime.fromisoformat(date_param).date()
            start_utc = datetime.combine(local_date, dt_time.min) - timedelta(hours=7)
            end_utc = datetime.combine(local_date, dt_time.max) - timedelta(hours=7)
            start_date = start_utc.date()
            end_date = end_utc.date()
            print(f"DEBUG: start_utc: {start_utc}, end_utc: {end_utc}")
            print(f"DEBUG: portfolios before filter: {len(portfolios)}")
            portfolios = [p for p in portfolios if start_utc <= datetime.fromisoformat(p['date'].split('.')[0]) <= end_utc]
            print(f"DEBUG: portfolios after filter: {len(portfolios)}")
            for p in portfolios[:3]:  # first 3
                print(f"DEBUG: entry date: {p['date']}")
        except ValueError as e:
            print(f"DEBUG: ValueError: {e}")
            pass  # Invalid date, show all

    # Compute sums server-side to ensure accurate numeric aggregation
    def safe_num(v):
        try:
            return float(v) if v is not None else 0.0
        except Exception:
            return 0.0

    sum_oneday = sum(safe_num(p.get('total_oneday')) for p in portfolios)
    sum_onemonth = sum(safe_num(p.get('total_onemonth')) for p in portfolios)
    sum_oneyear = sum(safe_num(p.get('total_oneyear')) for p in portfolios)
    # Grand total should reflect the per-row displayed total (NABUP * Total Units)
    def per_row_total(p):
        return safe_num(p.get('nabup')) * safe_num(p.get('total_unit'))

    grand_total = sum(per_row_total(p) for p in portfolios)

    current_date = datetime.now().date().isoformat()

    return render_template('portfolio.html', 
                          portfolios=portfolios,
                          mutual_funds=mutual_funds,
                          last_update=last_update,
                          active_tab='portfolio',
                          active_day=active_day,
                          sum_oneday=sum_oneday,
                          sum_onemonth=sum_onemonth,
                          sum_oneyear=sum_oneyear,
                          grand_total=grand_total,
                          current_date=current_date)


@app.route('/portfolio/refresh')
def refresh_portfolio():
    # Reload mutual fund data from the saved JSON and update portfolio rows where date in [start_date, end_date]
    date_param = request.args.get('date')
    if date_param:
        try:
            local_date = datetime.fromisoformat(date_param).date()
            start_utc = datetime.combine(local_date, dt_time.min) - timedelta(hours=7)
            end_utc = datetime.combine(local_date, dt_time.max) - timedelta(hours=7)
            start_date = start_utc.date()
            end_date = end_utc.date()
        except ValueError:
            start_date = end_date = datetime.now().date()
    else:
        start_date = end_date = datetime.now().date()

    mutual_funds, last_update, active_day = load_mutual_fund_data()
    # build lookup by name (lowercased trimmed)
    lookup = { (f.get('name') or '').strip().lower(): f for f in mutual_funds }

    portfolios = get_all_portfolios()
    for p in portfolios:
        # Check if portfolio datetime is within the range
        try:
            p_datetime = datetime.fromisoformat(p['date'].split('.')[0])
        except:
            continue
        if not (start_utc <= p_datetime <= end_utc):
            continue
        name = (p.get('name') or '').strip().lower()
        fund = lookup.get(name)
        if not fund:
            continue
        nabup = fund.get('nabup')
        oneday = fund.get('oneday')
        onemonth = fund.get('onemonth')
        oneyear = fund.get('oneyear')
        # update the portfolio row with the new values
        update_portfolio_values(p.get('id'), nabup=nabup, oneday=oneday, onemonth=onemonth, oneyear=oneyear)

    return redirect(url_for('portfolio') + ('?date=' + date_param if date_param else ''))

@app.route('/portfolio/add')
def add_portfolio_from_data():
    # Check for SCRAPE_API_TOKEN
    expected = os.getenv('SCRAPE_API_TOKEN')
    if not expected:
        return jsonify({'status': 'error', 'message': 'SCRAPE_API_TOKEN not configured on server'}), 500

    # get token from header or query
    token = None
    auth = request.headers.get('Authorization')
    if auth and auth.lower().startswith('bearer '):
        token = auth.split(None, 1)[1].strip()
    if not token:
        token = request.headers.get('X-API-TOKEN')
    if not token:
        token = request.args.get('token')

    if token != expected:
        return jsonify({'status': 'error', 'message': 'Invalid API token'}), 403

    # For each entry in master_data, add to portfolio (name, total_unit, date=tanggal)
    tanggal = datetime.now()
    mutual_funds, _, _ = load_mutual_fund_data()
    fund_lookup = {f['name'].strip().lower(): f for f in mutual_funds}

    added = []
    for master in get_all_master_data():
        name = master['name'].strip()
        total_unit = master['total_unit']
        # Add to portfolio with null returns
        portfolio_id = add_portfolio(
            name=name,
            nabup=None,
            total_unit=total_unit,
            oneday=None,
            onemonth=None,
            oneyear=None
        )
        added.append({
            'id': portfolio_id,
            'name': name,
            'total_unit': total_unit,
            'date': tanggal.isoformat()
        })

    # Update with mutual_funds if exist
    for item in added:
        fund = fund_lookup.get(item['name'].strip().lower())
        if fund:
            update_portfolio_values(item['id'], nabup=fund.get('nabup'), oneday=fund.get('oneday'), onemonth=fund.get('onemonth'), oneyear=fund.get('oneyear'))

    message = f'Tambah data portofolio tanggal {datetime.now().isoformat()}'
    return jsonify({'Message': message, 'Data': added, 'status': 'sukses'})

@app.route('/add_to_portfolio', methods=['POST'])
def add_to_portfolio():
    data = request.json
    add_portfolio(
        name=data['name'],
        nabup=data.get('nabup'),
        total_unit=data.get('total_unit', 0),
        oneday=data.get('oneday', 0),
        onemonth=data.get('onemonth', 0),
        oneyear=data.get('oneyear', 0)
    )
    return jsonify({'status': 'success'})


@app.route('/scrape/<day>')
def scrape_route(day='last'):
    # trigger a scrape for 'last' or 'yesterday' and redirect back to index
    scrape_mutual_fund_data(day)
    return redirect(url_for('index'))


@app.route('/generate_data_lastday', methods=['POST', 'GET'])
def generate_data_lastday():
    """API endpoint to trigger scraping of Last Day data using a current unix timestamp
    The endpoint requires an API token (from .env SCRAPE_API_TOKEN). Token can be
    provided via header 'X-API-TOKEN', 'Authorization: Bearer <token>' or query param 'token'.
    Returns JSON with success/failure and number of funds scraped.
    """
    # Ensure .env is reloaded (useful if .env was added after server start)
    try:
        _load_dotenv()
    except Exception:
        pass

    # load expected token from environment
    expected = os.getenv('SCRAPE_API_TOKEN')
    if not expected:
        return jsonify({'status': 'error', 'message': 'SCRAPE_API_TOKEN not configured on server'}), 500

    # get token from header or query
    token = None
    auth = request.headers.get('Authorization')
    if auth and auth.lower().startswith('bearer '):
        token = auth.split(None, 1)[1].strip()
    if not token:
        token = request.headers.get('X-API-TOKEN')
    if not token:
        token = request.args.get('token')

    if token != expected:
        return jsonify({'status': 'error', 'message': 'Invalid API token'}), 403

    # compute current unix timestamp in milliseconds
    ts = int(time.time() * 1000)
    result = scrape_mutual_fund_data(day='last', timestamp=ts)
    if result is None:
        return jsonify({'status': 'error', 'message': 'Scrape failed'}), 500

    return jsonify({'status': 'success', 'scraped': len(result.get('mutual_funds', [])), 'timestamp': ts})

@app.route('/update_portfolio/<int:id>', methods=['POST'])
def update_portfolio_route(id):
    total_unit = request.form.get('total_unit', 0)
    update_portfolio(id, total_unit)
    return redirect(url_for('portfolio'))

@app.route('/delete_portfolio/<int:id>')
def delete_portfolio_route(id):
    delete_portfolio(id)
    return redirect(url_for('portfolio'))

@app.route('/master_data')
def master_data():
    master_data_list = get_all_master_data()
    mutual_funds, _, _ = load_mutual_fund_data()
    return render_template('master_data.html', master_data=master_data_list, mutual_funds=mutual_funds, active_tab='master')

@app.route('/add_master_data', methods=['POST'])
def add_master_data_route():
    name = request.form.get('name')
    total_unit = request.form.get('total_unit')
    if name and total_unit:
        add_master_data(name, total_unit)
    return redirect(url_for('master_data'))

@app.route('/update_master_data/<int:id>', methods=['POST'])
def update_master_data_route(id):
    name = request.form.get('name')
    total_unit = request.form.get('total_unit')
    if name and total_unit:
        update_master_data(id, name, total_unit)
    return redirect(url_for('master_data'))

@app.route('/delete_master_data/<int:id>')
def delete_master_data_route(id):
    delete_master_data(id)
    return redirect(url_for('master_data'))

@app.route('/sendtelegram')
def send_telegram():
    now = datetime.now()
    today = now.strftime("%d %b %Y %H:%M")
    data = get_total_oneday_return_by_fund(now.date().isoformat())
    total = sum(item[1] for item in data)

    # Calculate total saldo for today's portfolio
    portfolios = get_all_portfolios()
    local_date = now.date()
    start_utc = datetime.combine(local_date, dt_time.min) - timedelta(hours=7)
    end_utc = datetime.combine(local_date, dt_time.max) - timedelta(hours=7)
    
    daily_portfolios = []
    for p in portfolios:
        try:
            p_datetime = datetime.fromisoformat(p['date'].split('.')[0])
            if start_utc <= p_datetime <= end_utc:
                daily_portfolios.append(p)
        except (ValueError, KeyError):
            continue

    def safe_num(v):
        try:
            return float(v) if v is not None else 0.0
        except (ValueError, TypeError):
            return 0.0

    saldo = sum(safe_num(p.get('nabup')) * safe_num(p.get('total_unit')) for p in daily_portfolios)

    # Header
    message = f"<b>📊 Laporan Harian Reksa Dana</b>\n"
    message += f"<b>Tanggal:</b> {today}\n\n"

    # Setiap item tampil di 2 baris agar rapi di HP
    for i, (name, total_oneday, oneyear) in enumerate(data, 1):
        message += (
            f"<b>{i}. {name}</b>\n"
            f"💰 Rp {total_oneday:,.0f} | 📈 {oneyear:.2f}%\n\n"
        )

    message += f"<b>Total:</b> Rp {total:,.0f}\n"
    message += f"<b>Total Saldo:</b> Rp {saldo:,.0f}"

    telegram_url = (
        "https://api.telegram.org/"
        "bot8231432835:AAE2PpLbqn8VF-mr5jWGf5QbDC9donfJy7M/sendMessage"
    )

    response = requests.post(telegram_url, json={
        "chat_id": 765778288,
        "text": message,
        "parse_mode": "HTML"
    })

    return jsonify({
        'result': 'success',
        'date': today,
        'data': data,
        'total': total,
        'saldo': saldo,
        'telegram_response': response.json()
    })

if __name__ == "__main__":
    init_db()
    # By default do NOT run the scraper on app start to avoid long network calls
    # during development. To enable scraping on start set environment variable
    # DO_SCRAPE=1 (e.g. in PowerShell: $env:DO_SCRAPE = '1').
    if os.getenv('DO_SCRAPE', '0') == '1':
        scrape_mutual_fund_data()
    app.run(debug=True)
