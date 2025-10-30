from datetime import datetime
import sqlite3

def init_db():
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    # Create portfolio table with nabup column (if not exists)
    c.execute('''
        CREATE TABLE IF NOT EXISTS portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            nabup REAL,
            total_unit REAL NOT NULL,
            oneday REAL,
            onemonth REAL,
            oneyear REAL,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_oneday REAL,
            total_onemonth REAL,
            total_oneyear REAL
        )
    ''')

    # If the table pre-existed without nabup, try adding the column (safe-guard)
    try:
        c.execute("PRAGMA table_info(portfolio)")
        cols = [row[1] for row in c.fetchall()]
        if 'nabup' not in cols:
            c.execute('ALTER TABLE portfolio ADD COLUMN nabup REAL')
    except Exception:
        # If anything fails, ignore; table may be fresh or SQLite may restrict alter
        pass

    # Create master_data table (if not exists)
    c.execute('''
        CREATE TABLE IF NOT EXISTS master_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            total_unit REAL NOT NULL
        )
    ''')

    conn.commit()
    conn.close()

def add_portfolio(name, total_unit, oneday, onemonth, oneyear, nabup=None):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    # helper to safely parse numeric strings (remove commas, percent signs)
    def safe_float(v):
        try:
            if v is None:
                return 0.0
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).strip()
            # remove percent sign and commas
            s = s.replace('%', '').replace(',', '')
            return float(s) if s != '' else 0.0
        except Exception:
            return 0.0

    t_unit = safe_float(total_unit)
    o_day = safe_float(oneday)
    o_month = safe_float(onemonth)
    o_year = safe_float(oneyear)
    n_abup = safe_float(nabup)

    # Compute totals as total_unit * return * nabup (per new formula)
    total_oneday = t_unit * o_day * n_abup*0.01 if o_day else 0
    total_onemonth = t_unit * o_month * n_abup*0.01 if o_month else 0
    total_oneyear = t_unit * o_year * n_abup*0.01 if o_year else 0

    c.execute('''
        INSERT INTO portfolio (name, nabup, total_unit, oneday, onemonth, oneyear, 
                              total_oneday, total_onemonth, total_oneyear)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (name, n_abup, t_unit, o_day, o_month, o_year, 
          total_oneday, total_onemonth, total_oneyear))

    portfolio_id = c.lastrowid
    conn.commit()
    conn.close()
    return portfolio_id

def get_all_portfolios():
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()
    
    c.execute('''
        SELECT * FROM portfolio
    ''')
    
    columns = [col[0] for col in c.description]
    portfolios = [dict(zip(columns, row)) for row in c.fetchall()]
    
    conn.close()
    return portfolios

def update_portfolio(id, total_unit):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()
    
    # Get current portfolio data
    c.execute('SELECT oneday, onemonth, oneyear, nabup FROM portfolio WHERE id = ?', (id,))
    data = c.fetchone()

    if data:
        oneday, onemonth, oneyear, nabup = data
        try:
            t_unit = float(total_unit)
        except Exception:
            t_unit = 0.0

        try:
            o_day = float(oneday) if oneday is not None else 0.0
        except Exception:
            o_day = 0.0
        try:
            o_month = float(onemonth) if onemonth is not None else 0.0
        except Exception:
            o_month = 0.0
        try:
            o_year = float(oneyear) if oneyear is not None else 0.0
        except Exception:
            o_year = 0.0
        try:
            n_abup = float(nabup) if nabup is not None else 0.0
        except Exception:
            n_abup = 0.0

        # Use same scaling as add_portfolio: include nabup multiplier
        total_oneday = t_unit * o_day * n_abup * 0.01 if o_day else 0
        total_onemonth = t_unit * o_month * n_abup * 0.01 if o_month else 0
        total_oneyear = t_unit * o_year * n_abup * 0.01 if o_year else 0

        c.execute('''
            UPDATE portfolio 
            SET total_unit = ?,
                total_oneday = ?,
                total_onemonth = ?,
                total_oneyear = ?,
                date = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (t_unit, total_oneday, total_onemonth, total_oneyear, id))

        conn.commit()
    
    conn.close()

def delete_portfolio(id):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()
    
    c.execute('DELETE FROM portfolio WHERE id = ?', (id,))
    
    conn.commit()
    conn.close()


def update_portfolio_values(id, nabup=None, oneday=None, onemonth=None, oneyear=None):
    """Update stored NABUP and return values for a portfolio row and
    recompute the monetary totals using the same formula as add_portfolio().
    """
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    def safe_float(v):
        try:
            if v is None:
                return 0.0
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).strip()
            s = s.replace('%', '').replace(',', '')
            return float(s) if s != '' else 0.0
        except Exception:
            return 0.0

    # Get current total_unit from DB
    c.execute('SELECT total_unit FROM portfolio WHERE id = ?', (id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return

    t_unit = safe_float(row[0])
    n_abup = safe_float(nabup)
    o_day = safe_float(oneday)
    o_month = safe_float(onemonth)
    o_year = safe_float(oneyear)

    total_oneday = t_unit * o_day * n_abup * 0.01 if o_day else 0
    total_onemonth = t_unit * o_month * n_abup * 0.01 if o_month else 0
    total_oneyear = t_unit * o_year * n_abup * 0.01 if o_year else 0

    c.execute('''
        UPDATE portfolio
        SET nabup = ?, oneday = ?, onemonth = ?, oneyear = ?,
            total_oneday = ?, total_onemonth = ?, total_oneyear = ?
        WHERE id = ?
    ''', (n_abup, o_day, o_month, o_year, total_oneday, total_onemonth, total_oneyear, id))

    conn.commit()
    conn.close()

def add_master_data(name, total_unit):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    def safe_float(v):
        try:
            if v is None:
                return 0.0
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).strip()
            return float(s) if s != '' else 0.0
        except Exception:
            return 0.0

    t_unit = safe_float(total_unit)

    c.execute('''
        INSERT OR REPLACE INTO master_data (name, total_unit)
        VALUES (?, ?)
    ''', (name, t_unit))

    conn.commit()
    conn.close()

def get_all_master_data():
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    c.execute('''
        SELECT * FROM master_data
    ''')

    columns = [col[0] for col in c.description]
    master_data = [dict(zip(columns, row)) for row in c.fetchall()]

    conn.close()
    return master_data

def update_master_data(id, name, total_unit):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    def safe_float(v):
        try:
            if v is None:
                return 0.0
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).strip()
            return float(s) if s != '' else 0.0
        except Exception:
            return 0.0

    t_unit = safe_float(total_unit)

    c.execute('''
        UPDATE master_data
        SET name = ?, total_unit = ?
        WHERE id = ?
    ''', (name, t_unit, id))

    conn.commit()
    conn.close()

def delete_master_data(id):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    c.execute('DELETE FROM master_data WHERE id = ?', (id,))

    conn.commit()
    conn.close()

def get_total_oneday_return_by_fund(date):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    c.execute('''
        SELECT name, SUM(total_oneday), oneyear
        FROM portfolio
        WHERE DATE(date) = ?
        GROUP BY name
        ORDER BY SUM(total_oneday) DESC, oneyear DESC
    ''', (date,))

    data = c.fetchall()
    conn.close()
    return data

def get_total_saldo(date):
    conn = sqlite3.connect('mutual_fund.db')
    c = conn.cursor()

    c.execute('''
        SELECT SUM(nabup * total_unit)
        FROM portfolio
        WHERE DATE(date) = ?
    ''', (date,))

    total_saldo = c.fetchone()[0]
    conn.close()
    return total_saldo