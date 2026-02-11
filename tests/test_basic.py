import sys
import os
sys.path.append('j:/Mobius')

from engine.models import BuyParams, RentParams, EconomicParams
from engine.core import FinancialEngine

def test_breakeven_logic():
    # Setup a scenario where buying should definitely win eventually
    buy = BuyParams(
        purchase_price=300000,
        mortgage_rate=0.04,
        property_tax_rate=0.01,
        home_appreciation_rate=0.03
    )
    rent = RentParams(
        monthly_rent=2000, # High rent relative to price
        rent_inflation_rate=0.03
    )
    econ = EconomicParams(
        investment_return_rate=0.06
    )
    
    engine = FinancialEngine(buy, rent, econ)
    df = engine.run_simulation()
    summary = engine.get_summary(df)
    
    print("Scenario 1 Summary:")
    print(f"Initial Investment: ${summary['initial_investment']:,.2f}")
    print(f"Final NW Buy: ${summary['final_net_worth_buy']:,.2f}")
    print(f"Final NW Rent: ${summary['final_net_worth_rent']:,.2f}")
    print(f"Breakeven Year: {summary['breakeven_year']}")
    
    assert summary['breakeven_year'] is not None
    assert 0 < summary['breakeven_year'] < 30

def test_rent_wins():
    # Setup a scenario where rent should win (low appreciation, high opportunity cost)
    buy = BuyParams(
        purchase_price=500000,
        home_appreciation_rate=0.01
    )
    rent = RentParams(
        monthly_rent=1000 
    )
    econ = EconomicParams(
        investment_return_rate=0.10
    )
    
    engine = FinancialEngine(buy, rent, econ)
    df = engine.run_simulation()
    
    final_buy = df.iloc[-1]['Net_Worth_Buy']
    final_rent = df.iloc[-1]['Net_Worth_Rent']
    
    print("\nScenario 2 (Rent Wins):")
    print(f"Buy: {final_buy:,.2f} vs Rent: {final_rent:,.2f}")
    
    assert final_rent > final_buy

if __name__ == "__main__":
    try:
        test_breakeven_logic()
        test_rent_wins()
        print("\nAll sanity tests passed!")
    except AssertionError as e:
        print(f"\nTest failed: {e}")
    except Exception as e:
        print(f"\nAn error occurred: {e}")
