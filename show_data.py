from flask import Flask, render_template
import json

app = Flask(__name__)

@app.route('/')
def index():
    # Read the JSON file
    with open('mutualfund_data.json', 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    # Get the scrape date for display
    scrape_date = data.get('scrape_date', '')
    
    # Get the mutual funds data
    mutual_funds = data.get('mutual_funds', [])
    
    return render_template('show_data.html', 
                         mutual_funds=mutual_funds,
                         last_update=scrape_date)

if __name__ == '__main__':
    app.run(debug=True)