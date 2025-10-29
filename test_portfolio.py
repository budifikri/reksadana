from models import init_db, add_portfolio, get_all_portfolios

def test_portfolio():
    # Initialize database
    init_db()
    
    # Add a test portfolio entry
    add_portfolio(
        name="Test Fund",
        total_unit=100,
        oneday=1.5,
        onemonth=3.2,
        oneyear=15.7
    )
    
    # Get and print all portfolios
    portfolios = get_all_portfolios()
    print("\nPortfolio entries:")
    for p in portfolios:
        print(f"\nName: {p['name']}")
        print(f"Total Unit: {p['total_unit']}")
        print(f"One Day Return: {p['oneday']}%")
        print(f"One Month Return: {p['onemonth']}%")
        print(f"One Year Return: {p['oneyear']}%")
        print(f"Total One Day: {p['total_oneday']}")
        print(f"Total One Month: {p['total_onemonth']}")
        print(f"Total One Year: {p['total_oneyear']}")
        print(f"Date: {p['date']}")

if __name__ == '__main__':
    test_portfolio()