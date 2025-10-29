import json
from reksadana import app

client = app.test_client()

payload = {
    'name': 'TestFromPOST',
    'nabup': 123.45,
    'total_unit': 10,
    'oneday': 1.5,
    'onemonth': 2.5,
    'oneyear': 5
}

resp = client.post('/add_to_portfolio', data=json.dumps(payload), content_type='application/json')
print('status', resp.status_code)
print('data', resp.get_json())

# print last added
from models import get_all_portfolios
print([p for p in get_all_portfolios() if p['name']=='TestFromPOST'])
