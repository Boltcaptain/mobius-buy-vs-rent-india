from dataclasses import dataclass, field

@dataclass
class EconomicParams:
    """Global economic parameters."""
    inflation_rate: float = 0.06
    investment_return_rate: float = 0.12  # Nifty/Equity average

@dataclass
class BuyParams:
    """Parameters for the Buy scenario."""
    purchase_price: float = 7500000.0  # 75 Lakhs
    down_payment_percent: float = 0.20
    mortgage_rate: float = 0.085  # ~8.5% Home Loan
    mortgage_term_years: int = 20  # Std is 20 in India often
    property_tax_rate: float = 0.005 # Lower in India generally approx 0.5% or less depending on city
    maintenance_rate: float = 0.01 # 1% building maintenance
    home_appreciation_rate: float = 0.05
    buying_closing_costs_percent: float = 0.06 # Stamp duty + Registration (~5-7%)
    selling_closing_costs_percent: float = 0.02 # Brokerage
    hoa_monthly: float = 3000.0
    home_insurance_monthly: float = 500.0

@dataclass
class RentParams:
    """Parameters for the Rent scenario."""
    monthly_rent: float = 20000.0 # Low yield
    rent_inflation_rate: float = 0.05
    renters_insurance_monthly: float = 0.0 # Rare in India, but keeping logic
