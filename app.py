from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
import json
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mutualfund.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class MutualFund(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255))
    nabup = db.Column(db.String(100))
    scoringthreeyear = db.Column(db.String(100))
    oneday = db.Column(db.String(100))
    onemonth = db.Column(db.String(100))
    oneyear = db.Column(db.String(100))
    threeyear = db.Column(db.String(100))
    last_update = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'nabup': self.nabup,
            'scoringthreeyear': self.scoringthreeyear,
            'oneday': self.oneday,
            'onemonth': self.onemonth,
            'oneyear': self.oneyear,
            'threeyear': self.threeyear
        }

def init_db():
    with app.app_context():
        # Drop all tables and create them again
        db.drop_all()
        db.create_all()
        # Import data
        try:
            with open('mutualfund_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                for fund in data['mutual_funds']:
                    mf = MutualFund(
                        name=fund.get('name', ''),
                        nabup=fund.get('nabup', ''),
                        scoringthreeyear=fund.get('scoringthreeyear', ''),
                        oneday=fund.get('oneday', ''),
                        onemonth=fund.get('onemonth', ''),
                        oneyear=fund.get('oneyear', ''),
                        threeyear=fund.get('threeyear', '')
                    )
                    db.session.add(mf)
            db.session.commit()
            print("Data imported successfully!")
        except Exception as e:
            print(f"Error importing data: {e}")
            db.session.rollback()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/funds')
def get_funds():
    # Get query parameters
    search = request.args.get('search', '')
    sort_by = request.args.get('sort', 'name')
    order = request.args.get('order', 'asc')
    
    # Build query
    query = MutualFund.query
    
    # Apply search filter
    if search:
        query = query.filter(MutualFund.name.ilike(f'%{search}%'))
    
    # Apply sorting
    if order == 'asc':
        query = query.order_by(getattr(MutualFund, sort_by))
    else:
        query = query.order_by(getattr(MutualFund, sort_by).desc())
    
    # Execute query and convert to dict
    funds = [fund.to_dict() for fund in query.all()]
    if funds:
        # Add last_update to response
        funds.append({'last_update': datetime.now().isoformat()})
    
    return jsonify(funds)

@app.route('/api/funds/save', methods=['POST'])
def save_funds():
    try:
        # Clear existing data
        MutualFund.query.delete()
        
        # Load new data from JSON file
        with open('mutualfund_data.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            for fund in data['mutual_funds']:
                mf = MutualFund(
                    name=fund.get('name', ''),
                    nabup=fund.get('nabup', ''),
                    scoringthreeyear=fund.get('scoringthreeyear', ''),
                    oneday=fund.get('oneday', ''),
                    onemonth=fund.get('onemonth', ''),
                    oneyear=fund.get('oneyear', ''),
                    threeyear=fund.get('threeyear', '')
                )
                db.session.add(mf)
        
        db.session.commit()
        return jsonify({'message': 'Data successfully saved to database'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    init_db()
    app.run(debug=True)