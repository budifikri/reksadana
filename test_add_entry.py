from models import init_db, add_portfolio, get_all_portfolios

init_db()
# try adding an entry with typical scraped values
add_portfolio(name='UnitTest Fund', total_unit='100', oneday='1.5', onemonth='3.2', oneyear='15.7', nabup='123.45')
print('Added entry. Current portfolios:')
for p in get_all_portfolios():
    if p['name'] == 'UnitTest Fund':
        print(p)
        break
else:
    print('Entry not found')
